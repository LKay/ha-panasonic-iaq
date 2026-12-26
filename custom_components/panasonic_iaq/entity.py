"""Shared entity setup for the Panasonic IAQ Portal integration."""

from homeassistant.const import CONF_HOST
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import PortalCoordinator


class PortalEntity(CoordinatorEntity[PortalCoordinator]):
    """An entity of one portal."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: PortalCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Panasonic IAQ Portal",
            manufacturer="Panasonic",
            model=coordinator.info["model"],
            sw_version=coordinator.info["firmware"],
            configuration_url=f"http://{entry.data[CONF_HOST]}",
        )
