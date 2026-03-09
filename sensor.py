from __future__ import annotations

from typing import Callable

from homeassistant.components.sensor import (
    SensorEntity,
    SensorDeviceClass,
    SensorEntityDescription,
)
from homeassistant.const import (
    UnitOfElectricPotential,
    UnitOfElectricCurrent,
    UnitOfPower,
    UnitOfEnergy,
)
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.core import HomeAssistant

from .mercury import Mercury236
from .const import DOMAIN


# --- ОПИСАНИЯ СЕНСОРОВ (ТОЛЬКО МЕТАДАННЫЕ) ---

SENSORS: dict[str, SensorEntityDescription] = {
    "energy_active": SensorEntityDescription(
        key="energy_active",
        name="Активная энергия",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class="total_increasing",
    ),
    "energy_day": SensorEntityDescription(
        key="energy_day",
        name="Активная энергия (день)",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class="total_increasing",
    ),
    "energy_night": SensorEntityDescription(
        key="energy_night",
        name="Активная энергия (ночь)",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class="total_increasing",
    ),
    "voltage_l1": SensorEntityDescription(
        key="voltage_l1",
        name="Напряжение L1",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
    ),
    "voltage_l2": SensorEntityDescription(
        key="voltage_l2",
        name="Напряжение L2",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
    ),
    "voltage_l3": SensorEntityDescription(
        key="voltage_l3",
        name="Напряжение L3",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
    ),
    "current_l1": SensorEntityDescription(
        key="current_l1",
        name="Ток L1",
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        device_class=SensorDeviceClass.CURRENT,
    ),
    "current_l2": SensorEntityDescription(
        key="current_l2",
        name="Ток L2",
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        device_class=SensorDeviceClass.CURRENT,
    ),
    "current_l3": SensorEntityDescription(
        key="current_l3",
        name="Ток L3",
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        device_class=SensorDeviceClass.CURRENT,
    ),
    "power_active_l1": SensorEntityDescription(
        key="power_active_l1",
        name="Активная мощность L1",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class="measurement",
    ),
    "power_active_l2": SensorEntityDescription(
        key="power_active_l2",
        name="Активная мощность L2",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class="measurement",
    ),
    "power_active_l3": SensorEntityDescription(
        key="power_active_l3",
        name="Активная мощность L3",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class="measurement",
    ),
    "power_active_total": SensorEntityDescription(
        key="power_active_total",
        name="Активная мощность суммарная",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class="measurement",
    ),
    "cos_phi": SensorEntityDescription(
        key="cos_phi",
        name="Коэффициент мощности (cos φ)",
    ),
}


# --- КАК ПОЛУЧАТЬ ЗНАЧЕНИЯ ИЗ mercury.py ---

VALUE_GETTERS: dict[str, Callable[[Mercury236], float]] = {
    "energy_active": lambda m: m.energy_active,
    "energy_day": lambda m: m.energy_day,
    "energy_night": lambda m: m.energy_night,
    "voltage_l1": lambda m: m.voltage_l1,
    "voltage_l2": lambda m: m.voltage_l2,
    "voltage_l3": lambda m: m.voltage_l3,
    "current_l1": lambda m: m.current_l1,
    "current_l2": lambda m: m.current_l2,
    "current_l3": lambda m: m.current_l3,
    "power_active_l1": lambda m: m.power_active_l1,
    "power_active_l2": lambda m: m.power_active_l2,
    "power_active_l3": lambda m: m.power_active_l3,
    "power_active_total": lambda m: m.power_active_total,
    "cos_phi": lambda m: m.cos_phi,
}


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities):
    data = hass.data[DOMAIN][entry.entry_id]
    meter: Mercury236 = data["meter"]
    coordinator = data["coordinator"]

    entities = [
        MercurySensor(coordinator, meter, entry, desc, VALUE_GETTERS[key])
        for key, desc in SENSORS.items()
    ]

    async_add_entities(entities)


class MercurySensor(CoordinatorEntity, SensorEntity):
    def __init__(
        self,
        coordinator,
        meter: Mercury236,
        entry,
        description: SensorEntityDescription,
        value_fn: Callable[[Mercury236], float],
    ):
        super().__init__(coordinator)
        self.entity_description = description
        self._value_fn = value_fn
        self._meter = meter

        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Mercury 236",
            manufacturer="INCOTEX",
            model="Mercury 236",
        )

    @property
    def native_value(self):
        return self._value_fn(self._meter)
