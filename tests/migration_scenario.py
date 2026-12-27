"""Run in three fresh pytest processes via script/check-migration.

Only synthetic HA fixture data is passed between these processes. No Home
Assistant configuration directory, real credentials, or lock service is used.
"""

from collections.abc import Iterator
import json
import os
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock
from urllib.parse import urlencode

import pytest
from pytest_homeassistant.common import async_mock_service, mock_storage

from custom_components import ttlock
from custom_components.ttlock.api import TTLockApi
from custom_components.ttlock.const import DOMAIN
from custom_components.ttlock.models import Gateway, GatewayLink
from homeassistant import bootstrap
from homeassistant.components import webhook
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_WEBHOOK_ID
from homeassistant.core import HomeAssistant
from homeassistant.helpers import (
    area_registry as ar,
    category_registry as cr,
    device_registry as dr,
    entity_registry as er,
    floor_registry as fr,
    issue_registry as ir,
    label_registry as lr,
    restore_state as rs,
)
from homeassistant.setup import async_setup_component
from homeassistant.util.aiohttp import MockRequest

from .const import WEBHOOK_LOCK_10AM_UTC

RENAMED = "lock.migration_test"


@pytest.fixture
def hass_storage() -> Iterator[dict[str, Any]]:
    """Persist mocked stores only after HA has flushed them on shutdown."""
    path = Path(os.environ["MIGRATION_STATE"]) / "stores.json"
    initial = os.environ["MIGRATION_STAGE"] == "original"
    stored = {} if initial else json.loads(path.read_text(encoding="utf-8"))
    with mock_storage(stored):
        yield stored
    assert {
        "core.config_entries",
        "core.device_registry",
        "core.entity_registry",
    } <= stored.keys()
    path.write_text(json.dumps(stored), encoding="utf-8")


@pytest.mark.parametrize("load_registries", [False])
async def test_preserve_registration_and_automation(
    hass: HomeAssistant, mock_api_responses, component_setup, monkeypatch
) -> None:
    """Read the previous integration's registries and execute the same automation."""
    stage = os.environ["MIGRATION_STAGE"]
    work = Path(os.environ["MIGRATION_STATE"]).resolve()
    component = work / stage / "custom_components" / "ttlock"
    assert Path(ttlock.__file__).resolve() == component / "__init__.py"
    manifest = json.loads((component / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["version"] == os.environ["MIGRATION_VERSION"]

    # The normal test fixture deliberately disables registry writes.
    await hass.config_entries.async_initialize()
    dr.async_setup(hass)
    for registry in (ar, cr, dr, er, fr, ir, lr, rs):
        await registry.async_load(hass)
    hass.data[bootstrap.DATA_REGISTRIES_LOADED] = None

    mock_api_responses("default")
    gateway_data = {
        "gatewayId": 17,
        "gatewayName": "Migration Gateway",
        "gatewayMac": "02:00:00:00:00:17",
    }
    gateway = Gateway.model_validate({**gateway_data, "isOnline": 1})
    link = GatewayLink.model_validate({**gateway_data, "rssi": -60})
    monkeypatch.setattr(TTLockApi, "get_gateways", AsyncMock(return_value=[gateway]))
    monkeypatch.setattr(
        TTLockApi, "get_gateways_for_lock", AsyncMock(return_value=[link])
    )
    monkeypatch.setattr(
        webhook,
        "async_generate_url",
        lambda _hass, hook_id: f"https://ha.invalid/api/webhook/{hook_id}",
    )
    original = stage == "original"
    entities = er.async_get(hass)
    if original:
        await component_setup()
        entities.async_update_entity("lock.front_door", new_entity_id=RENAMED)
    else:
        assert await async_setup_component(hass, "application_credentials", {})
        assert await async_setup_component(hass, DOMAIN, {})
    await hass.async_block_till_done(wait_background_tasks=True)
    (entry,) = hass.config_entries.async_entries(DOMAIN)
    assert entry.state is ConfigEntryState.LOADED
    lock = entities.async_get(RENAMED)
    assert lock is not None
    assert lock.device_id is not None
    devices = dr.async_get(hass)
    lock_device = devices.async_get(lock.device_id)
    gateway_device = devices.async_get_device_by_identifier(
        (DOMAIN, gateway.mac), entry.entry_id
    )
    assert gateway_device is not None
    assert isinstance(lock_device, dr.DeviceEntry)
    assert lock_device.via_device_id == gateway_device.id
    assert {
        d.id for d in dr.async_entries_for_config_entry(devices, entry.entry_id)
    } == {lock_device.id, gateway_device.id}
    assert hass.states.async_entity_ids("lock") == [RENAMED]

    expected = work / "identity.json"
    identity = {
        "entry": entry.entry_id,
        "device": lock.device_id,
        "gateway": gateway_device.id,
        "entity": lock.unique_id,
        "webhook": entry.data[CONF_WEBHOOK_ID],
    }
    if original:
        expected.write_text(json.dumps(identity), encoding="utf-8")
    else:
        assert identity == json.loads(expected.read_text(encoding="utf-8"))

    calls = async_mock_service(hass, "test", "notify")
    rule = {
        "alias": "Observe the existing lock",
        "triggers": [{"trigger": "state", "entity_id": RENAMED, "to": "locked"}],
        "actions": [{"action": "test.notify"}],
    }
    assert await async_setup_component(hass, "automation", {"automation": [rule]})
    await hass.async_block_till_done()
    assert hass.states.is_state(RENAMED, "unlocked")
    # An unregistered webhook also returns HTTP 200. Require the actual state
    # transition and automation call through the persisted webhook ID.
    request = MockRequest(
        content=urlencode({"records": json.dumps([WEBHOOK_LOCK_10AM_UTC])}).encode(),
        mock_source="migration",
        method="POST",
        remote="127.0.0.1",
    )
    await webhook.async_handle_webhook(hass, entry.data[CONF_WEBHOOK_ID], request)
    await hass.async_block_till_done()
    assert hass.states.is_state(RENAMED, "locked")
    assert len(calls) == 1
