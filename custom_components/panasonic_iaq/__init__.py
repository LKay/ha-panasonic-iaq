"""Panasonic IAQ Portal integration."""

from aiohttp import CookieJar
from homeassistant.const import CONF_HOST, CONF_PASSWORD, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import PortalClient
from .coordinator import PortalConfigEntry, PortalCoordinator

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.CLIMATE,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]


def create_client(hass: HomeAssistant, host: str, password: str) -> PortalClient:
    """Create a client with its own cookies. unsafe allows cookies from IP addresses."""
    session = async_create_clientsession(hass, cookie_jar=CookieJar(unsafe=True))
    return PortalClient(session, host, password)


async def async_setup_entry(hass: HomeAssistant, entry: PortalConfigEntry) -> bool:
    """Set up a portal."""
    client = create_client(hass, entry.data[CONF_HOST], entry.data[CONF_PASSWORD])
    entry.runtime_data = PortalCoordinator(hass, entry, client)
    await entry.runtime_data.async_config_entry_first_refresh()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PortalConfigEntry) -> bool:
    """Unload a portal."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
