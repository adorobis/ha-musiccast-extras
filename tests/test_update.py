"""Tests for the MusicCast Extras firmware update entity."""

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.update import ATTR_INSTALLED_VERSION, ATTR_LATEST_VERSION
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant.common import (
    MockConfigEntry,
    async_fire_time_changed,
    snapshot_platform,
)
from syrupy.assertion import SnapshotAssertion

from custom_components.musiccast_extras.coordinator import (
    FIRMWARE_INTERVAL,
    FIRMWARE_RETRY,
    TOLERATED_FAILURES,
)

from .conftest import Speaker, refresh

RECEIVER = "update.living_room_firmware"
CD = "update.kitchen_firmware"
CHECK = "system/isNewFirmwareAvailable"
INFO = "system/getDeviceInfo"


@pytest.fixture
def platforms() -> list[Platform]:
    """Set up only the update entities."""
    return [Platform.UPDATE]


async def _wait(hass: HomeAssistant, freezer: FrozenDateTimeFactory, time: timedelta) -> None:
    freezer.tick(time)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_entities(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
    init_integration: MockConfigEntry,
) -> None:
    """Every device has one, on if there is newer firmware."""
    await snapshot_platform(hass, entity_registry, snapshot, init_integration.entry_id)


@pytest.mark.usefixtures("init_integration")
async def test_checked_every_few_hours(
    hass: HomeAssistant, cd_player: Speaker, freezer: FrozenDateTimeFactory
) -> None:
    """A new version shows up with the next check, not with every refresh."""
    cd_player.yxc.responses[CHECK]["available"] = True
    await refresh(hass, freezer)
    assert hass.states.get(CD).state == STATE_OFF

    await _wait(hass, freezer, FIRMWARE_INTERVAL)
    state = hass.states.get(CD)
    assert state.state == STATE_ON
    assert state.attributes[ATTR_INSTALLED_VERSION] == "1.18"
    assert state.attributes[ATTR_LATEST_VERSION] == "newer than 1.18"


@pytest.mark.usefixtures("init_integration")
async def test_checked_after_an_update(
    hass: HomeAssistant, receiver: Speaker, freezer: FrozenDateTimeFactory
) -> None:
    """A device that was away is checked right when it is back."""
    receiver.yxc.fail = True
    for _ in range(TOLERATED_FAILURES + 1):
        await refresh(hass, freezer)
    assert hass.states.get(RECEIVER).state == STATE_UNAVAILABLE

    receiver.yxc.fail = False
    receiver.yxc.responses[INFO]["system_version"] = 2.27
    receiver.yxc.responses[CHECK]["available"] = False
    await refresh(hass, freezer)
    state = hass.states.get(RECEIVER)
    assert state.state == STATE_OFF
    assert state.attributes[ATTR_INSTALLED_VERSION] == "2.27"


@pytest.mark.usefixtures("init_integration")
async def test_failed_check_keeps_the_result(
    hass: HomeAssistant, receiver: Speaker, freezer: FrozenDateTimeFactory
) -> None:
    """A check that fails changes nothing and is repeated soon."""
    receiver.yxc.broken.add(CHECK)
    receiver.yxc.responses[CHECK]["available"] = False
    await _wait(hass, freezer, FIRMWARE_INTERVAL)
    assert hass.states.get(RECEIVER).state == STATE_ON

    receiver.yxc.broken.clear()
    await _wait(hass, freezer, FIRMWARE_RETRY)
    assert hass.states.get(RECEIVER).state == STATE_OFF


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


@pytest.mark.usefixtures("core_setup")
async def test_no_answer_at_start(
    hass: HomeAssistant,
    receiver: Speaker,
    mock_config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A device that missed the first check gets its entity, filled in later."""
    receiver.yxc.broken.add(CHECK)
    await _setup(hass, mock_config_entry)
    assert hass.states.get(RECEIVER).state == STATE_UNKNOWN

    receiver.yxc.broken.clear()
    await _wait(hass, freezer, FIRMWARE_RETRY)
    assert hass.states.get(RECEIVER).state == STATE_ON
    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)


@pytest.mark.usefixtures("core_setup")
async def test_unsupported(
    hass: HomeAssistant, receiver: Speaker, mock_config_entry: MockConfigEntry
) -> None:
    """A device that refuses the check gets no entity."""
    del receiver.yxc.responses[CHECK]
    receiver.yxc.refused.add(CHECK)
    await _setup(hass, mock_config_entry)
    assert hass.states.get(RECEIVER) is None
    assert hass.states.get(CD) is not None
    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
