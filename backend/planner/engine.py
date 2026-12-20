"""Deterministic winter-readiness planning engine.

Design rules this file follows:

* No network calls, no LLM, no randomness. Same input -> byte-identical output.
* Every recommendation carries the input facts it came from (`evidence`) and a
  plain-language `reason`.
* When an input is missing, the plan says so (`missing_information`) and marks
  the affected items instead of inventing a number.
* No claims about government schemes, relief-kit eligibility, or health
  outcomes. Prices are explicit default bands, labelled as estimates.
"""

from .prices import PRICE_BANDS, PRICE_BASIS, PRIORITY_LABELS
from .validate import validate_payload

DISCLAIMER = (
    "This is a planning aid, not a quote and not medical advice. Costs are "
    "default price bands that you should replace with local prices. The tool "
    "makes no claim about government scheme eligibility or relief-kit "
    "entitlement, and it does not forecast weather."
)

SEVERITY_RANK = {"moderate": 1, "cold": 2, "severe": 3}

ZONE_LABELS = {
    "severe": "severe cold (hill stations, long sub-10 C nights)",
    "cold": "cold plains (typical north India winter)",
    "moderate": "moderate winter (mild nights)",
}

HEATING_LABELS = {
    "none": "no heating arrangement",
    "electric_heater": "an electric room heater",
    "fuel_heater": "a fuel heater (wood, coal or gas)",
    "central": "central or built-in heating",
}


def _invalid(errors):
    return {
        "status": "invalid_input",
        "errors": errors,
        "summary": "The request could not be read. Fix the fields below and try again.",
        "plan": [],
        "missing_information": [],
        "assumptions": [],
        "safety_notes": [],
        "disclaimer": DISCLAIMER,
    }


def _band(key):
    band = PRICE_BANDS[key]
    return band["label"], band["unit"], band["low"], band["high"]


def _line(key, quantity, priority, reasons, evidence, confidence="stated_input"):
    label, unit, low, high = _band(key)
    return {
        "item_key": key,
        "item": label,
        "unit": unit,
        "quantity": quantity,
        "unit_cost_inr": {"low": low, "high": high},
        "line_cost_inr": {"low": low * quantity, "high": high * quantity},
        "priority": priority,
        "priority_label": PRIORITY_LABELS[priority],
        "reasons": reasons,
        "evidence": evidence,
        "confidence": confidence,
        "price_basis": "default_band",
        "affordable_quantity": None,
        "affordability": "unknown",
    }


def _severity(climate):
    """Return (severity, source). Temperature wins over the zone label."""
    temp = climate.get("night_temp_c")
    if temp is not None:
        if temp <= 4:
            return "severe", "night_temp_c=%s" % _fmt(temp)
        if temp <= 12:
            return "cold", "night_temp_c=%s" % _fmt(temp)
        return "moderate", "night_temp_c=%s" % _fmt(temp)
    zone = climate.get("zone")
    if zone is not None:
        return zone, "zone=%s" % zone
    return None, None


def _fmt(number):
    if float(number) == int(number):
        return str(int(number))
    return ("%.1f" % number).rstrip("0").rstrip(".")


def _people(household):
    return sum(household.get(field, 0) for field in ("adults", "children", "elderly", "infants"))


def _missing(field, why, affects, confidence="assumed"):
    return {
        "field": field,
        "why_it_matters": why,
        "affects": affects,
        "plan_confidence": confidence,
    }


def build_plan(payload):
    if not isinstance(payload, dict):
        return _invalid([{"field": "body", "message": "Request body must be a JSON object."}])

    data, errors = validate_payload(payload)
    if errors:
        return _invalid(errors)

    household = data.get("household") or {}
    climate = data.get("climate") or {}
    heating = data.get("heating") or {}
    supplies = data.get("supplies") or {}
    health = data.get("health") or {}
    budget = data.get("budget_inr")

    missing = []
    assumptions = []
    safety_notes = []

    # --- who is in the house -------------------------------------------------
    adults_known = "adults" in household
    people = _people(household)
    if not adults_known or people == 0:
        missing.append(
            _missing(
                "household.adults",
                "Without the number of people, quantities cannot be sized at all.",
                ["all quantities"],
                confidence="blocking",
            )
        )
        return _empty_plan(missing, "No plan was produced: the household size is missing.")

    if "children" not in household:
        missing.append(
            _missing(
                "household.children",
                "Children need extra layers, so a missing count can understate the plan.",
                ["thermal_set", "blanket"],
            )
        )
    if "elderly" not in household:
        missing.append(
            _missing(
                "household.elderly",
                "Elderly people get an extra bedding layer in cold nights, so this can understate the plan.",
                ["blanket", "thermal_set"],
            )
        )
    if "infants" not in household:
        missing.append(
            _missing(
                "household.infants",
                "Infants need an extra bedding layer and stricter heater safety, so this can understate the plan.",
                ["blanket", "safety"],
            )
        )

    # --- how cold ------------------------------------------------------------
    severity, severity_source = _severity(climate)
    if severity is None:
        missing.append(
            _missing(
                "climate.night_temp_c or climate.zone",
                "The heating recommendation depends on how cold the nights get; it was withheld rather than guessed.",
                ["room_heater"],
            )
        )
        assumptions.append(
            "No night temperature or region type was given, so bedding was sized for a cold-plains winter."
        )
        severity_for_bedding = "cold"
    else:
        severity_for_bedding = severity

    rank = SEVERITY_RANK[severity_for_bedding]
    children = household.get("children", 0)
    elderly = household.get("elderly", 0)
    infants = household.get("infants", 0)
    power = climate.get("power_reliability")
    primary = heating.get("primary")
    respiratory = health.get("respiratory_condition", False)

    items = []

    # --- bedding -------------------------------------------------------------
    bedding_needed = people + 1  # one spare for washing / the coldest night
    bedding_reasons = [
        "%d %s in the household, and every person needs at least one warm bedding layer."
        % (people, "person" if people == 1 else "people"),
        "One spare layer is added so a wet or washed blanket does not leave anyone without bedding.",
    ]
    if infants:
        bedding_needed += infants
        bedding_reasons.append(
            "%d %s under two: infants cannot regulate body temperature, so each gets an extra layer."
            % (infants, "infant" if infants == 1 else "infants")
        )
    if elderly and rank >= 2:
        bedding_needed += elderly
        bedding_reasons.append(
            "%d elderly %s: an extra layer each is added for cold nights."
            % (elderly, "person" if elderly == 1 else "people")
        )
    bedding_needed = min(bedding_needed, people * 2 + 2)

    if "bedding_units" in supplies:
        owned_bedding = supplies["bedding_units"]
        bedding_gap = max(0, bedding_needed - owned_bedding)
        bedding_reasons.append(
            "You reported %d blanket%s/quilt%s already, so the plan covers the gap."
            % (owned_bedding, "" if owned_bedding == 1 else "s", "" if owned_bedding == 1 else "s")
        )
        bedding_confidence = "stated_input"
    else:
        owned_bedding = 0
        bedding_gap = bedding_needed
        bedding_confidence = "assumed"
        missing.append(
            _missing(
                "supplies.bedding_units",
                "Existing blankets and quilts were not reported, so the plan assumes none. Count them before buying.",
                ["blanket"],
            )
        )
        bedding_reasons.append(
            "Existing blankets and quilts were not reported, so this assumes none are owned yet."
        )

    if bedding_gap:
        items.append(
            _line(
                "blanket",
                bedding_gap,
                1,
                bedding_reasons,
                [
                    "people=%d" % people,
                    "infants=%d" % infants,
                    "elderly=%d" % elderly,
                    "severity=%s" % severity_for_bedding,
                    "bedding_owned=%d" % owned_bedding,
                ],
                confidence=bedding_confidence,
            )
        )

    # --- warm layers ---------------------------------------------------------
    if severity_for_bedding == "severe":
        layers_needed = 2 * people
        layer_reason = (
            "Severe cold: two warm layers per person (a thermal base layer plus an outer layer)."
        )
        layer_priority = 1
    elif severity_for_bedding == "cold":
        layers_needed = people + children + elderly
        layer_reason = (
            "Cold-plains winter: one warm layer per person, plus an extra for children and elderly people."
        )
        layer_priority = 2
    else:
        layers_needed = children + elderly
        layer_reason = (
            "Moderate winter: warm layers are only added for children and elderly people."
        )
        layer_priority = 3

    if "warm_layers_per_person" in supplies:
        owned_layers = supplies["warm_layers_per_person"]
        layers_owned_total = owned_layers * people
        layers_gap = max(0, layers_needed - layers_owned_total)
        layer_reason += " You reported %d warm layer%s per person." % (
            owned_layers,
            "" if owned_layers == 1 else "s",
        )
        layer_confidence = "stated_input"
    else:
        layers_gap = layers_needed
        layer_confidence = "assumed"
        missing.append(
            _missing(
                "supplies.warm_layers_per_person",
                "Existing warm clothes were not reported, so the plan assumes one layer per person is missing.",
                ["thermal_set"],
            )
        )
        layer_reason += " Existing warm clothes were not reported, so this assumes none are counted."
    if layers_gap:
        items.append(
            _line(
                "thermal_set",
                layers_gap,
                layer_priority,
                [layer_reason],
                [
                    "people=%d" % people,
                    "children=%d" % children,
                    "elderly=%d" % elderly,
                    "severity=%s" % severity_for_bedding,
                ],
                confidence=layer_confidence,
            )
        )

    # --- heating -------------------------------------------------------------
    if severity is not None and rank >= 2 and primary == "none":
        priority = 1 if severity == "severe" else 2
        items.append(
            _line(
                "room_heater",
                1,
                priority,
                [
                    "You reported %s and %s nights, so one room can be kept warm while the rest of the house stays closed."
                    % (HEATING_LABELS["none"], ZONE_LABELS[severity].split(" (")[0]),
                    "An electric heater with a tip-over cut-off is chosen because it has no indoor fumes; a fuel heater is the cheaper option but needs ventilation.",
                ],
                ["heating.primary=none", severity_source],
            )
        )

    if (
        primary == "electric_heater"
        and power == "frequent_outages"
        and not supplies.get("hot_water_bag", False)
    ):
        bags = max(1, (people + 1) // 2)
        items.append(
            _line(
                "hot_water_bag",
                bags,
                2,
                [
                    "Your heating runs on electricity and power cuts are frequent, so the heater will not work during an outage.",
                    "Hot water bags give warmth during a cut without any fuel or fumes; one per two people.",
                ],
                ["heating.primary=electric_heater", "climate.power_reliability=frequent_outages"],
            )
        )
        safety_notes.append(
            "During a power cut the electric heater cannot run: keep the hot water bag, blankets and a torch within reach before the cut, not after it."
        )
        safety_notes.append(
            "Keep hot water bags wrapped in cloth and never place one against an infant's skin or in the bed overnight."
        )

    if primary == "fuel_heater" and heating.get("fuel_used_indoors", True) and (
        infants or elderly or respiratory
    ):
        items.append(
            _line(
                "co_alarm",
                1,
                1,
                [
                    "A fuel heater is used indoors and the household includes %s."
                    % _vulnerable_list(infants, elderly, respiratory),
                    "Burning wood, coal or gas in a closed room produces carbon monoxide, which has no smell; an alarm is the only warning.",
                ],
                [
                    "heating.primary=fuel_heater",
                    "heating.fuel_used_indoors=%s" % str(heating.get("fuel_used_indoors", True)).lower(),
                    "infants=%d" % infants,
                    "elderly=%d" % elderly,
                    "respiratory_condition=%s" % str(respiratory).lower(),
                ],
            )
        )
        safety_notes.append(
            "Run a fuel heater only with a window or vent partly open, and never leave it burning while everyone sleeps."
        )

    if severity == "severe" and primary in ("none", "electric_heater", "fuel_heater"):
        items.append(
            _line(
                "room_seal",
                1,
                3,
                [
                    "Sealing gaps under doors and around windows keeps the heat you already pay for inside the room.",
                    "This is optional: it lowers running cost but does not replace bedding or heating.",
                ],
                ["severity=severe", "heating.primary=%s" % (primary or "none")],
            )
        )

    if heating.get("water_heating") == "none" and severity == "severe":
        items.append(
            _line(
                "geyser",
                1,
                3,
                [
                    "No water heating was reported and the nights are severe.",
                    "Optional only: heating water on a stove costs nothing extra, so skip this if the budget is tight.",
                ],
                ["heating.water_heating=none", "severity=severe"],
            )
        )
        safety_notes.append(
            "If you heat water on a stove, keep the vessel stable and out of children's reach, and never carry boiling water through a dark room."
        )

    if primary is None:
        missing.append(
            _missing(
                "heating.primary",
                "The heating arrangement was not reported, so heater and outage advice may be missing from this plan.",
                ["room_heater", "hot_water_bag", "co_alarm"],
            )
        )
    if power is None and primary in ("electric_heater", None):
        missing.append(
            _missing(
                "climate.power_reliability",
                "Power reliability was not reported, so backup warmth for outages was not planned.",
                ["hot_water_bag"],
            )
        )
    if "water_heating" not in heating and severity == "severe":
        missing.append(
            _missing(
                "heating.water_heating",
                "Water heating was not reported, so the geyser option is left out.",
                ["geyser"],
            )
        )

    # --- safety notes that do not depend on purchases ------------------------
    if infants:
        safety_notes.append(
            "Do not put a loose blanket over an infant's face; use a sleep sack or layer the clothing instead."
        )
    if primary == "electric_heater":
        safety_notes.append(
            "Keep the heater at least one metre from bedding and curtains, and never run it unattended overnight."
        )
    if severity in ("cold", "severe") and not safety_notes:
        safety_notes.append(
            "Check on elderly neighbours during the coldest nights; cold rooms are the main risk, not the outdoors."
        )

    # --- budget --------------------------------------------------------------
    items.sort(key=lambda item: (item["priority"], item["line_cost_inr"]["low"], item["item_key"]))
    total_low = sum(item["line_cost_inr"]["low"] for item in items)
    total_high = sum(item["line_cost_inr"]["high"] for item in items)
    essential_low = sum(i["line_cost_inr"]["low"] for i in items if i["priority"] == 1)
    essential_high = sum(i["line_cost_inr"]["high"] for i in items if i["priority"] == 1)
    optional_low = sum(i["line_cost_inr"]["low"] for i in items if i["priority"] == 3)
    optional_high = sum(i["line_cost_inr"]["high"] for i in items if i["priority"] == 3)

    budget_block = _apply_budget(items, budget, essential_low, essential_high, optional_low, optional_high)

    if budget is None:
        missing.append(
            _missing(
                "budget_inr",
                "No budget was given, so the plan lists what is needed but cannot say what fits this month.",
                ["affordability"],
            )
        )

    status = "insufficient_evidence" if missing else "ok"
    summary = _summary(people, severity_for_bedding, items, total_low, total_high, budget_block)

    return {
        "status": status,
        "summary": summary,
        "household": {"people": people, **household},
        "severity": {
            "level": severity_for_bedding,
            "label": ZONE_LABELS[severity_for_bedding],
            "source": severity_source or "assumed_cold_baseline",
        },
        "plan": items,
        "cost": {
            "total_low_inr": total_low,
            "total_high_inr": total_high,
            "essential_low_inr": essential_low,
            "essential_high_inr": essential_high,
        },
        "budget": budget_block,
        "missing_information": missing,
        "assumptions": assumptions
        + [
            "Price bands are defaults for India and are not quotes; replace them with local prices.",
            "Quantities come from the household, heating and supplies you entered; nothing is looked up online.",
        ],
        "safety_notes": safety_notes,
        "disclaimer": DISCLAIMER,
        "price_basis": PRICE_BASIS,
    }


def _vulnerable_list(infants, elderly, respiratory):
    parts = []
    if infants:
        parts.append("%d %s" % (infants, "infant" if infants == 1 else "infants"))
    if elderly:
        parts.append("%d elderly %s" % (elderly, "person" if elderly == 1 else "people"))
    if respiratory:
        parts.append("someone with a respiratory condition")
    if not parts:
        return "no one in a higher-risk group"
    if len(parts) == 1:
        return parts[0]
    return ", ".join(parts[:-1]) + " and " + parts[-1]


def _apply_budget(items, budget, essential_low, essential_high, optional_low, optional_high):
    if budget is None:
        return {
            "budget_inr": None,
            "verdict": "unknown",
            "verdict_text": "No budget given, so affordability is not judged.",
            "covered_low_inr": 0,
            "shortfall_inr": None,
            "fallbacks": [],
        }

    remaining = budget
    covered = 0
    for item in items:  # already sorted by priority, then cost
        unit_low = item["unit_cost_inr"]["low"]
        line_low = item["line_cost_inr"]["low"]
        if remaining >= line_low:
            item["affordable_quantity"] = item["quantity"]
            item["affordability"] = "covered"
            remaining -= line_low
            covered += line_low
        elif remaining >= unit_low:
            quantity = int(remaining // unit_low)
            item["affordable_quantity"] = quantity
            item["affordability"] = "partial"
            remaining -= quantity * unit_low
            covered += quantity * unit_low
        else:
            item["affordable_quantity"] = 0
            item["affordability"] = "not_covered"

    total_low = sum(i["line_cost_inr"]["low"] for i in items)
    total_high = sum(i["line_cost_inr"]["high"] for i in items)

    if budget >= total_high:
        verdict = "within_budget"
        verdict_text = "The full plan fits even at the higher end of the price bands."
        shortfall = 0
    elif budget >= total_low:
        verdict = "within_budget_at_low_estimates"
        verdict_text = (
            "The plan fits if you buy at the lower end of the price bands; the higher end would not fit."
        )
        shortfall = 0
    else:
        verdict = "short"
        shortfall = total_low - budget
        verdict_text = (
            "The budget covers the essentials first and part of the rest; about ₹%s more is needed for the whole plan at low prices."
            % _inr(shortfall)
        )

    fallbacks = []
    if verdict == "short":
        essentials = [i["item"] for i in items if i["priority"] == 1]
        if essentials:
            fallbacks.append(
                "Buy the essentials first, one at a time: %s." % "; ".join(essentials)
            )
        if optional_low:
            fallbacks.append(
                "Optional items cost ₹%s–₹%s of the total; leaving them out this month frees that much."
                % (_inr(optional_low), _inr(optional_high))
            )
        fallbacks.append(
            "Ask your ward office, a school or a local NGO whether winter relief kits are being distributed nearby; this tool does not verify who is eligible."
        )
        fallbacks.append(
            "Second-hand blankets and quilts from a reliable shop cost less and are safe if washed and dried fully before use."
        )

    return {
        "budget_inr": budget,
        "verdict": verdict,
        "verdict_text": verdict_text,
        "covered_low_inr": covered,
        "shortfall_inr": shortfall,
        "essential_low_inr": essential_low,
        "essential_high_inr": essential_high,
        "fallbacks": fallbacks,
    }


def _inr(number):
    """Indian digit grouping for whole rupees: 1234567 -> 12,34,567."""
    text = str(int(number))
    if len(text) <= 3:
        return text
    head, tail = text[:-3], text[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts) + "," + tail


def _summary(people, severity, items, total_low, total_high, budget_block):
    if not items:
        return (
            "Nothing needs buying on the information given: %d %s, %s nights, and the supplies you reported cover the plan."
            % (people, "person" if people == 1 else "people", severity)
        )
    text = "%d %s, %s nights: %d item%s, about ₹%s–₹%s at default price bands." % (
        people,
        "person" if people == 1 else "people",
        severity,
        len(items),
        "" if len(items) == 1 else "s",
        _inr(total_low),
        _inr(total_high),
    )
    if budget_block["verdict"] == "short":
        text += " Your budget of ₹%s does not cover the full plan." % _inr(
            budget_block["budget_inr"]
        )
    elif budget_block["verdict"] in ("within_budget", "within_budget_at_low_estimates"):
        text += " Your budget of ₹%s covers it." % _inr(budget_block["budget_inr"])
    return text


def _empty_plan(missing, summary):
    return {
        "status": "insufficient_evidence",
        "summary": summary,
        "plan": [],
        "cost": {"total_low_inr": 0, "total_high_inr": 0, "essential_low_inr": 0, "essential_high_inr": 0},
        "budget": {
            "budget_inr": None,
            "verdict": "unknown",
            "verdict_text": "No plan was produced.",
            "covered_low_inr": 0,
            "shortfall_inr": None,
            "fallbacks": [],
        },
        "missing_information": missing,
        "assumptions": [],
        "safety_notes": [],
        "disclaimer": DISCLAIMER,
        "price_basis": PRICE_BASIS,
    }
