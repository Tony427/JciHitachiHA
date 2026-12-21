"""JciHitachi integration."""
import logging

from homeassistant.components.number import NumberEntity
from homeassistant.const import UnitOfTime

from . import API, COORDINATOR, DOMAIN, UPDATED_DATA, JciHitachiEntity

_LOGGER = logging.getLogger(__name__)


async def _async_setup(hass, async_add):
    api = hass.data[DOMAIN][API]
    coordinator = hass.data[DOMAIN][COORDINATOR]

    for thing in api.things.values():
        if thing.type == "AC" and \
                getattr(thing.support_code, "SleepModeRemainingTime", "unsupported") != "unsupported":
            async_add([JciHitachiACSleepDurationNumberEntity(thing, coordinator)],
                      update_before_add=True)

async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    """Set up the number platform."""
    await _async_setup(hass, async_add_entities)

async def async_setup_entry(hass, config_entry, async_add_devices):
    """Set up the number platform from a config entry."""
    await _async_setup(hass, async_add_devices)


class JciHitachiACSleepDurationNumberEntity(JciHitachiEntity, NumberEntity):
    """Sleep mode countdown duration of the air conditioner, in hours."""

    _attr_translation_key = "sleep_duration"

    def __init__(self, thing, coordinator):
        super().__init__(thing, coordinator)
        support = getattr(thing.support_code, "SleepModeRemainingTime", "unsupported")
        self._max_minutes = support if isinstance(support, int) and support > 0 else 24 * 60

    @property
    def native_value(self):
        """Return the current countdown in hours, None if sleep mode is off."""
        status = self.hass.data[DOMAIN][UPDATED_DATA].get(self._thing.name, None)
        if status and isinstance(status.sleep_timer, int) and status.sleep_timer > 0:
            return max(1, round(status.sleep_timer / 60))
        return None

    @property
    def native_unit_of_measurement(self):
        """Return the unit of measurement."""
        return UnitOfTime.HOURS

    @property
    def native_min_value(self):
        """Return the minimum duration."""
        return 1

    @property
    def native_max_value(self):
        """Return the maximum duration supported by the device, never below the minimum.

        A device whose support code reports less than an hour still gets a 1 h maximum;
        the value sent is then cut to what the device reports (see set_native_value).
        """
        return max(1, self._max_minutes // 60)

    @property
    def native_step(self):
        """Return the step."""
        return 1

    @property
    def unique_id(self):
        return f"{self._thing.gateway_mac_address}_sleep_duration_number"

    def set_native_value(self, value):
        """Start sleep mode counting down for the given hours."""
        _LOGGER.debug(f"Set {self.name} to {value} hour(s)")
        minutes = min(int(value) * 60, self._max_minutes)
        self.put_queue(status_name="sleep_timer", status_value=minutes)
        self.update()
