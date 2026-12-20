"""Input validation for the winter-readiness planner.

Validation is deliberately separate from planning: the API must be able to say
"this input is wrong" (400) differently from "this input is too thin to plan
with" (insufficient evidence). Everything here is deterministic and stdlib-only.
"""

COUNT_FIELDS = ("adults", "children", "elderly", "infants")
MAX_PEOPLE_PER_GROUP = 20

ZONES = ("severe", "cold", "moderate")
POWER = ("regular", "frequent_outages")
HEATING = ("none", "electric_heater", "fuel_heater", "central")
WATER_HEATING = ("geyser", "none")


def _error(errors, field, message):
    errors.append({"field": field, "message": message})


def _count(errors, container, field, path):
    """Read an optional whole-number count. Returns int or None."""
    if field not in container:
        return None
    value = container[field]
    if value is None or value == "":
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        _error(errors, path, "must be a whole number")
        return None
    if float(value) != int(value):
        _error(errors, path, "must be a whole number")
        return None
    number = int(value)
    if number < 0:
        _error(errors, path, "cannot be negative")
        return None
    if number > MAX_PEOPLE_PER_GROUP:
        _error(errors, path, "must be %d or less" % MAX_PEOPLE_PER_GROUP)
        return None
    return number


def _boolean(errors, container, field, path):
    if field not in container:
        return None
    value = container[field]
    if value is None or value == "":
        return None
    if not isinstance(value, bool):
        _error(errors, path, "must be true or false")
        return None
    return value


def _enum(errors, container, field, path, allowed):
    if field not in container:
        return None
    value = container[field]
    if value is None or value == "":
        return None
    if not isinstance(value, str) or value not in allowed:
        _error(errors, path, "must be one of: %s" % ", ".join(allowed))
        return None
    return value


def _section(errors, payload, key):
    value = payload.get(key)
    if value is None:
        return {}
    if not isinstance(value, dict):
        _error(errors, key, "must be an object")
        return {}
    return value


def validate_payload(payload):
    """Return (clean_data, errors). Only keys that were supplied appear."""
    errors = []
    data = {}

    household_raw = _section(errors, payload, "household")
    household = {}
    for field in COUNT_FIELDS:
        number = _count(errors, household_raw, field, "household." + field)
        if number is not None:
            household[field] = number
    data["household"] = household

    climate_raw = _section(errors, payload, "climate")
    climate = {}
    zone = _enum(errors, climate_raw, "zone", "climate.zone", ZONES)
    if zone is not None:
        climate["zone"] = zone
    if "night_temp_c" in climate_raw and climate_raw["night_temp_c"] not in (None, ""):
        temp = climate_raw["night_temp_c"]
        if isinstance(temp, bool) or not isinstance(temp, (int, float)):
            _error(errors, "climate.night_temp_c", "must be a number in degrees Celsius")
        elif temp < -30 or temp > 50:
            _error(errors, "climate.night_temp_c", "must be between -30 and 50 degrees Celsius")
        else:
            climate["night_temp_c"] = float(temp)
    power = _enum(errors, climate_raw, "power_reliability", "climate.power_reliability", POWER)
    if power is not None:
        climate["power_reliability"] = power
    data["climate"] = climate

    heating_raw = _section(errors, payload, "heating")
    heating = {}
    primary = _enum(errors, heating_raw, "primary", "heating.primary", HEATING)
    if primary is not None:
        heating["primary"] = primary
    fuel_indoor = _boolean(errors, heating_raw, "fuel_used_indoors", "heating.fuel_used_indoors")
    if fuel_indoor is not None:
        heating["fuel_used_indoors"] = fuel_indoor
    water = _enum(errors, heating_raw, "water_heating", "heating.water_heating", WATER_HEATING)
    if water is not None:
        heating["water_heating"] = water
    data["heating"] = heating

    supplies_raw = _section(errors, payload, "supplies")
    supplies = {}
    bedding = _count(errors, supplies_raw, "bedding_units", "supplies.bedding_units")
    if bedding is not None:
        supplies["bedding_units"] = bedding
    layers = _count(
        errors, supplies_raw, "warm_layers_per_person", "supplies.warm_layers_per_person"
    )
    if layers is not None:
        supplies["warm_layers_per_person"] = layers
    bag = _boolean(errors, supplies_raw, "hot_water_bag", "supplies.hot_water_bag")
    if bag is not None:
        supplies["hot_water_bag"] = bag
    data["supplies"] = supplies

    health_raw = _section(errors, payload, "health")
    health = {}
    respiratory = _boolean(
        errors, health_raw, "respiratory_condition", "health.respiratory_condition"
    )
    if respiratory is not None:
        health["respiratory_condition"] = respiratory
    data["health"] = health

    if "budget_inr" in payload and payload["budget_inr"] not in (None, ""):
        budget = payload["budget_inr"]
        if isinstance(budget, bool) or not isinstance(budget, (int, float)):
            _error(errors, "budget_inr", "must be a number in rupees")
        elif budget < 0:
            _error(errors, "budget_inr", "cannot be negative")
        elif budget > 1000000:
            _error(errors, "budget_inr", "must be 10,00,000 or less")
        else:
            data["budget_inr"] = int(budget)

    return data, errors
