from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PORT, CONF_SCAN_INTERVAL
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .mercury import Mercury236


DEFAULT_PORT = 8899
DEFAULT_SCAN_INTERVAL = 10


async def _validate_input(hass: HomeAssistant, data: dict) -> dict:
    """Validate the user input by trying to connect to the meter."""
    meter = Mercury236(
        host=data[CONF_HOST],
        port=data[CONF_PORT],
        timeout=1.0,
    )
    try:
        await hass.async_add_executor_job(meter.update)
    except Exception as err:
        raise CannotConnect from err
    return {"title": f"Mercury 236 ({data[CONF_HOST]})"}


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict | None = None):
        errors = {}

        if user_input is not None:
            try:
                info = await _validate_input(self.hass, user_input)
                return self.async_create_entry(
                    title=info["title"],
                    data=user_input,
                )
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except Exception:
                errors["base"] = "unknown"

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST): str,
                vol.Optional(CONF_PORT, default=DEFAULT_PORT): int,
                vol.Optional(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): int,
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
        )


class CannotConnect(Exception):
    """Error to indicate we cannot connect."""
