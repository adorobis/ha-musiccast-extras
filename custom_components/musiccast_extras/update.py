"""Firmware update entity: shows that a device has newer firmware.

system/isNewFirmwareAvailable only tells whether there is newer firmware, not
its version, and there is no documented request to install it: that is done in
the MusicCast app or on the device, so there is no Install button.
"""

from homeassistant.components.update import UpdateDeviceClass, UpdateEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import MusicCastExtrasConfigEntry, MusicCastExtrasDevice
from .entity import MusicCastExtrasEntity, async_setup_device_entities

# Read-only: the coordinator does the requests.
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MusicCastExtrasConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the firmware entity of each device that can check for updates."""
    async_setup_device_entities(hass, entry, async_add_entities, _entities)


def _entities(device: MusicCastExtrasDevice) -> list[FirmwareUpdate]:
    """Return the firmware entity, unless the device refused the check."""
    return [FirmwareUpdate(device, "firmware")] if device.firmware_supported else []


class FirmwareUpdate(MusicCastExtrasEntity, UpdateEntity):
    """The firmware of a MusicCast device."""

    _attr_device_class = UpdateDeviceClass.FIRMWARE

    @property
    def installed_version(self) -> str | None:
        """Return the firmware version the device runs."""
        return self.data.get("firmware", {}).get("version")

    @property
    def latest_version(self) -> str | None:
        """Return the installed version, or that there is a newer one.

        It names the installed version, so an update skipped in Home Assistant
        is not skipped for good: after the next one the text is different.
        """
        available = self.data.get("firmware", {}).get("available")
        installed = self.installed_version
        if available is None or installed is None:
            return None
        return f"newer than {installed}" if available else installed

    @property
    def release_summary(self) -> str | None:
        """Tell how to install the update."""
        if not self.data.get("firmware", {}).get("available"):
            return None
        return "Install it in the MusicCast app or from the device's own menu."

    def version_is_newer(self, latest_version: str, installed_version: str) -> bool:
        """Compare as text: the newer version's number is not known."""
        return latest_version != installed_version
