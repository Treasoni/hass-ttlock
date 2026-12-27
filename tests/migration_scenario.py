"""Run in three fresh pytest processes via script/check-migration.

Only synthetic HA fixture data is passed between these processes. No Home
Assistant configuration directory, real credentials, or lock service is used.
"""

from collections.abc import Iterator
import json
import os
from pathlib import Path
from typing import Any

import pytest
from pytest_homeassistant.common import async_mock_service, mock_storage

from custom_components.ttlock.const import DOMAIN, SIGNAL_NEW_DATA
from custom_components.ttlock.models import WebhookEvent
from homeassistant import bootstrap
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
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.setup import async_setup_component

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
    hass: HomeAssistant, mock_api_responses, component_setup
) -> None:
    """Read the previous integration's registries and execute the same automation."""
    # The normal test fixture deliberately disables registry writes.
    await hass.config_entries.async_initialize()
    dr.async_setup(hass)
    for registry in (ar, cr, dr, er, fr, ir, lr, rs):
        await registry.async_load(hass)
    hass.data[bootstrap.DATA_REGISTRIES_LOADED] = None

    mock_api_responses("default")
    original = os.environ["MIGRATION_STAGE"] == "original"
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
    assert dr.async_get(hass).async_get(lock.device_id) is not None
    assert hass.states.async_entity_ids("lock") == [RENAMED]

    expected = Path(os.environ["MIGRATION_STATE"]) / "identity.json"
    identity = {
        "entry": entry.entry_id,
        "device": lock.device_id,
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
    async_dispatcher_send(
        hass, SIGNAL_NEW_DATA, WebhookEvent.model_validate(WEBHOOK_LOCK_10AM_UTC)
    )
    await hass.async_block_till_done()
    assert hass.states.is_state(RENAMED, "locked")
    assert len(calls) == 1
