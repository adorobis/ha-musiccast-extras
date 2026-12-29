"""Constants for MusicCast Extras."""

from typing import overload

from homeassistant.exceptions import HomeAssistantError

DOMAIN = "musiccast_extras"
# Storage of the earlier, unpublished version; migrated on first setup.
LEGACY_DOMAIN = "musiccast_tidal_browse"

# Extras that aiomusiccast now offers as capabilities, which the core
# integration turns into entities: (platform, extras key, capability ID,
# per zone). When the core has the capability, the extras skip their own
# entity and hand its entity ID over to the core one. The first two came
# with aiomusiccast 0.16.0, the others with 0.17.0.
CORE_TAKEOVERS: tuple[tuple[str, str, str, bool], ...] = (
    ("switch", "surround_ai", "zone_SURROUND_AI", True),
    ("select", "speaker_pattern", "SPEAKER_PATTERN", False),
    ("switch", "hdmi_out_1", "HDMI_OUT_1", False),
    ("switch", "hdmi_out_2", "HDMI_OUT_2", False),
    ("switch", "hdmi_out_3", "HDMI_OUT_3", False),
    ("switch", "adaptive_dsp_level", "zone_ADAPTIVE_DSP_LEVEL", True),
    ("switch", "mono", "zone_MONO", True),
    ("number", "balance", "zone_BALANCE", True),
    ("number", "actual_volume", "zone_ACTUAL_VOLUME", True),
    ("select", "auro_listening_mode", "zone_AURO_3D_LISTENING_MODE", True),
    ("select", "auro_matic_preset", "zone_AURO_MATIC_PRESET", True),
    ("number", "auro_matic_strength", "zone_AURO_MATIC_STRENGTH", True),
)
# Sensors newer core versions have themselves, with the same key: (extras
# key, per zone). They are no capabilities, so the core's registry entries
# show whether it has them. They are handed over in the same way.
CORE_SENSORS: tuple[tuple[str, bool], ...] = (
    ("signal_format", True),
    ("wifi_signal", False),
)


@overload
def error(key: str, /, **placeholders: object) -> HomeAssistantError: ...
@overload
def error[E: HomeAssistantError](key: str, cls: type[E], /, **placeholders: object) -> E: ...
def error(
    key: str, cls: type[HomeAssistantError] = HomeAssistantError, /, **placeholders: object
) -> HomeAssistantError:
    """Return an error whose message is the translation ``exceptions.<key>``."""
    return cls(
        translation_domain=DOMAIN,
        translation_key=key,
        translation_placeholders={name: str(value) for name, value in placeholders.items()},
    )
