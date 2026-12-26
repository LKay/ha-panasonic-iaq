"""Polling of one portal."""

import logging
from collections.abc import Awaitable
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    Area,
    PortalAuthError,
    PortalBusyError,
    PortalClient,
    PortalError,
    PortalLoginRefusedError,
    State,
)
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

# The portal's own page also polls every 3 seconds. The next poll is only scheduled
# once the last one has answered or timed out.
UPDATE_INTERVAL = timedelta(seconds=3)
# Trying to log in again too soon keeps the portal's login block going.
LOGIN_RETRY_SECONDS = 600

type PortalConfigEntry = ConfigEntry[PortalCoordinator]


class PortalCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Poll the air conditioning status."""

    config_entry: PortalConfigEntry
    areas: list[Area]
    temperature_limits: dict[State, tuple[int, int]]
    info: dict[str, str]
    season: dict[str, int]

    def __init__(
        self, hass: HomeAssistant, entry: PortalConfigEntry, client: PortalClient
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self.client = client

    async def _async_setup(self) -> None:
        self.areas, self.temperature_limits = await self._fetch(self.client.get_setup())
        self.info = await self._fetch(self.client.get_info())
        self.season = await self._fetch(self.client.get_season())

    async def _async_update_data(self) -> dict[str, Any]:
        return await self._fetch(self.client.get_status())

    async def _fetch[T](self, request: Awaitable[T]) -> T:
        try:
            return await request
        except PortalAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except PortalLoginRefusedError as err:
            raise UpdateFailed(str(err), retry_after=LOGIN_RETRY_SECONDS) from err
        except PortalError as err:
            raise UpdateFailed(str(err)) from err

    async def command[T](self, request: Awaitable[T]) -> T:
        """Run a command, then refresh."""
        try:
            result = await request
        except PortalBusyError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="portal_busy"
            ) from err
        except PortalError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        await self.async_refresh()
        return result
