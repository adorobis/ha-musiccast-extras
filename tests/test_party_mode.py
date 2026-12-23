"""Tests for the state of the core integration's party mode switch."""

from collections.abc import Callable

from aiomusiccast.capabilities import BinarySetter, EntityType
from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.yamaha_musiccast.switch import SwitchCapability
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant.common import MockConfigEntry

from .conftest import Speaker, refresh

SWITCH = "switch.living_room_party_mode"
OTHER_SWITCH = "switch.living_room_speaker_a"


@pytest.fixture
def receiver(receiver: Speaker) -> Speaker:
    """A receiver with a party mode switch whose zones always report it off."""
    status = receiver.yxc.responses["system/getFuncStatus"]
    status["party_mode"] = False
    receiver.yxc.features["system"]["func_list"].append("party_mode")

    async def set_party_mode(value: bool) -> None:
        status["party_mode"] = value

    async def set_speaker_a(value: bool) -> None:
        """Do nothing."""

    receiver.musiccast.data.capabilities = [
        BinarySetter("PARTY_MODE", "Party Mode", EntityType.CONFIG, lambda: False, set_party_mode),
        BinarySetter("SPEAKER_A", "Speaker A", EntityType.CONFIG, lambda: True, set_speaker_a),
    ]
    return receiver


async def _call(hass: HomeAssistant, service: str) -> None:
    await hass.services.async_call("switch", service, {"entity_id": SWITCH}, blocking=True)


@pytest.mark.usefixtures("init_integration")
async def test_switch_on_and_off(hass: HomeAssistant, receiver: Speaker) -> None:
    """The switch follows the system status right after a command, and can turn off again."""
    status = receiver.yxc.responses["system/getFuncStatus"]
    assert hass.states.get(SWITCH).state == "off"

    await _call(hass, "turn_on")
    assert hass.states.get(SWITCH).state == "on"

    await _call(hass, "toggle")
    assert status["party_mode"] is False
    assert hass.states.get(SWITCH).state == "off"


@pytest.mark.usefixtures("init_integration")
async def test_changed_on_the_device(
    hass: HomeAssistant, receiver: Speaker, freezer: FrozenDateTimeFactory
) -> None:
    """Party mode turned on with the remote shows, also after the core's next update."""
    receiver.yxc.responses["system/getFuncStatus"]["party_mode"] = True
    await refresh(hass, freezer)
    assert hass.states.get(SWITCH).state == "on"

    receiver.entry.runtime_data.async_update_listeners()
    assert hass.states.get(SWITCH).state == "on"


@pytest.mark.usefixtures("init_integration")
async def test_other_switches_unchanged(hass: HomeAssistant) -> None:
    """Other switches keep the state the core integration gives them."""
    assert hass.states.get(OTHER_SWITCH).state == "on"


async def test_unload_restores(hass: HomeAssistant, init_integration: MockConfigEntry) -> None:
    """Unloading the extras gives the switch back to the core integration."""
    patched: Callable = SwitchCapability.async_turn_on
    assert await hass.config_entries.async_unload(init_integration.entry_id)
    assert SwitchCapability.async_turn_on is not patched
    assert SwitchCapability.async_turn_on.__module__ == SwitchCapability.__module__
    assert SwitchCapability.is_on.fget.__module__ == SwitchCapability.__module__
