"""Config flow for the Panasonic IAQ Portal integration."""

import logging
from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_PASSWORD
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from . import create_client
from .api import PortalAuthError, PortalError
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

PASSWORD = {
    vol.Required(CONF_PASSWORD): TextSelector(
        TextSelectorConfig(type=TextSelectorType.PASSWORD)
    )
}


class PortalConfigFlow(ConfigFlow, domain=DOMAIN):
    """Ask for the host and password of a portal."""

    async def _validate(self, host: str, password: str) -> dict[str, str]:
        try:
            await create_client(self.hass, host, password).login()
        except PortalAuthError:
            return {"base": "invalid_auth"}
        except PortalError:
            return {"base": "cannot_connect"}
        except Exception:
            _LOGGER.exception("Unexpected error")
            return {"base": "unknown"}
        return {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Set up a new portal."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip().removeprefix("http://").rstrip("/")
            self._async_abort_entries_match({CONF_HOST: host})
            errors = await self._validate(host, user_input[CONF_PASSWORD])
            if not errors:
                return self.async_create_entry(
                    title="Panasonic IAQ Portal", data={**user_input, CONF_HOST: host}
                )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required(CONF_HOST): str, **PASSWORD}), user_input
            ),
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Handle a rejected password."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the new password."""
        errors: dict[str, str] = {}
        if user_input is not None:
            entry = self._get_reauth_entry()
            errors = await self._validate(
                entry.data[CONF_HOST], user_input[CONF_PASSWORD]
            )
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, data_updates=user_input
                )
        return self.async_show_form(
            step_id="reauth_confirm", data_schema=vol.Schema(PASSWORD), errors=errors
        )
