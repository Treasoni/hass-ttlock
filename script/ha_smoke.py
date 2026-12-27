"""Load TTLock in an empty Home Assistant config, without a pytest plugin.

Run with the selected environment's python -I script/ha_smoke.py from the
checkout under test. No existing HA config or TTLock account is needed.
"""

import asyncio
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
from unittest.mock import patch

from homeassistant import bootstrap, config_entries, loader
from homeassistant.components.application_credentials import (
    ClientCredential,
    async_import_client_credential,
)
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.setup import async_setup_component

DOMAIN = "ttlock"


async def check_integration(config_dir: str) -> None:
    """Exercise real HA setup, service registration and the first login form."""
    hass = HomeAssistant(config_dir)
    loader.async_setup(hass)
    hass.config.skip_pip = True
    try:
        if await bootstrap.async_from_config_dict({}, hass) is None:
            raise RuntimeError("Could not bootstrap Home Assistant")
        if not await async_setup_component(hass, DOMAIN, {}):
            raise RuntimeError("Could not load TTLock")
        if not hass.services.has_service(DOMAIN, "update_state"):
            raise RuntimeError("TTLock did not register update_state")

        await async_import_client_credential(
            hass, DOMAIN, ClientCredential("smoke-id", "smoke-secret"), "smoke"
        )
        flow = hass.config_entries.flow
        result = await flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        if result.get("step_id") == "pick_implementation":
            result = await flow.async_configure(
                result["flow_id"], {"implementation": "smoke"}
            )
        if result["type"] != FlowResultType.FORM or result.get("step_id") != "auth":
            raise RuntimeError("TTLock did not open the login form")
        schema = result.get("data_schema")
        if schema is None or not {"region", CONF_USERNAME, CONF_PASSWORD}.issubset(
            schema.schema
        ):
            raise RuntimeError("Missing TTLock login fields")
        # Never submit credentials, create an entry, or start lock discovery.
        flow.async_abort(result["flow_id"])
    finally:
        await hass.async_stop(force=True)


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        copytree(
            Path("custom_components") / DOMAIN,
            Path(directory) / "custom_components" / DOMAIN,
        )
        with patch("socket.socket.connect", side_effect=AssertionError("Network I/O")):
            asyncio.run(check_integration(directory))
