"""Tests for the winter-readiness planning engine.

Run from the backend folder:

    python3 -m unittest discover -s tests -v
"""

import copy
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from planner.engine import build_plan  # noqa: E402

FULL_INPUT = {
    "household": {"adults": 2, "children": 1, "elderly": 1, "infants": 1},
    "climate": {"night_temp_c": 3, "power_reliability": "frequent_outages"},
    "heating": {"primary": "fuel_heater", "fuel_used_indoors": True, "water_heating": "none"},
    "supplies": {"bedding_units": 2, "warm_layers_per_person": 1, "hot_water_bag": False},
    "health": {"respiratory_condition": True},
    "budget_inr": 6000,
}


def keys(result):
    return [item["item_key"] for item in result["plan"]]


class FullInputTests(unittest.TestCase):
    def setUp(self):
        self.result = build_plan(copy.deepcopy(FULL_INPUT))

    def test_status_ok_and_plan_not_empty(self):
        self.assertEqual(self.result["status"], "ok")
        self.assertTrue(self.result["plan"])

    def test_expected_items(self):
        found = keys(self.result)
        self.assertIn("blanket", found)
        self.assertIn("thermal_set", found)
        self.assertIn("co_alarm", found)  # fuel heater indoors + infant/elderly/respiratory

    def test_every_item_has_reason_and_evidence(self):
        for item in self.result["plan"]:
            self.assertTrue(item["reasons"], item["item_key"])
            self.assertTrue(item["evidence"], item["item_key"])
            self.assertGreater(item["quantity"], 0)
            self.assertLessEqual(item["unit_cost_inr"]["low"], item["unit_cost_inr"]["high"])

    def test_bedding_math(self):
        # 5 people + 1 spare + 1 infant + 1 elderly = 8 needed, 2 owned -> 6
        blanket = next(i for i in self.result["plan"] if i["item_key"] == "blanket")
        self.assertEqual(blanket["quantity"], 6)

    def test_costs_add_up(self):
        low = sum(i["line_cost_inr"]["low"] for i in self.result["plan"])
        high = sum(i["line_cost_inr"]["high"] for i in self.result["plan"])
        self.assertEqual(self.result["cost"]["total_low_inr"], low)
        self.assertEqual(self.result["cost"]["total_high_inr"], high)
        self.assertLessEqual(low, high)

    def test_deterministic(self):
        again = build_plan(copy.deepcopy(FULL_INPUT))
        self.assertEqual(json.dumps(self.result, sort_keys=True), json.dumps(again, sort_keys=True))

    def test_no_scheme_eligibility_claim(self):
        text = json.dumps(self.result).lower()
        for phrase in ("you are eligible", "qualifies for the scheme", "guaranteed"):
            self.assertNotIn(phrase, text)
        self.assertTrue(self.result["disclaimer"])


class MissingInformationTests(unittest.TestCase):
    def test_no_household_is_insufficient_evidence(self):
        result = build_plan({"climate": {"night_temp_c": 5}, "budget_inr": 3000})
        self.assertEqual(result["status"], "insufficient_evidence")
        self.assertEqual(result["plan"], [])
        fields = [m["field"] for m in result["missing_information"]]
        self.assertIn("household.adults", fields)

    def test_missing_budget_keeps_plan_but_flags_affordability(self):
        payload = copy.deepcopy(FULL_INPUT)
        payload.pop("budget_inr")
        result = build_plan(payload)
        self.assertEqual(result["status"], "insufficient_evidence")
        self.assertTrue(result["plan"])
        self.assertEqual(result["budget"]["verdict"], "unknown")
        for item in result["plan"]:
            self.assertIsNone(item["affordable_quantity"])
        fields = [m["field"] for m in result["missing_information"]]
        self.assertIn("budget_inr", fields)

    def test_unknown_severity_withholds_heater(self):
        payload = copy.deepcopy(FULL_INPUT)
        payload.pop("climate")
        payload["heating"] = {"primary": "none"}
        result = build_plan(payload)
        self.assertNotIn("room_heater", keys(result))
        fields = [m["field"] for m in result["missing_information"]]
        self.assertIn("climate.night_temp_c or climate.zone", fields)
        self.assertTrue(any("cold-plains" in a for a in result["assumptions"]))

    def test_missing_supplies_assumes_none_and_says_so(self):
        payload = copy.deepcopy(FULL_INPUT)
        payload.pop("supplies")
        result = build_plan(payload)
        blanket = next(i for i in result["plan"] if i["item_key"] == "blanket")
        self.assertEqual(blanket["confidence"], "assumed")
        fields = [m["field"] for m in result["missing_information"]]
        self.assertIn("supplies.bedding_units", fields)


class BudgetTests(unittest.TestCase):
    def test_tight_budget_is_short_with_fallbacks(self):
        payload = copy.deepcopy(FULL_INPUT)
        payload["budget_inr"] = 800
        result = build_plan(payload)
        self.assertEqual(result["budget"]["verdict"], "short")
        self.assertGreater(result["budget"]["shortfall_inr"], 0)
        self.assertTrue(result["budget"]["fallbacks"])
        covered = [i for i in result["plan"] if i["affordability"] == "covered"]
        self.assertTrue(covered, "at least the cheapest essential should fit")

    def test_generous_budget_covers_everything(self):
        payload = copy.deepcopy(FULL_INPUT)
        payload["budget_inr"] = 100000
        result = build_plan(payload)
        self.assertEqual(result["budget"]["verdict"], "within_budget")
        for item in result["plan"]:
            self.assertEqual(item["affordability"], "covered")

    def test_partial_quantity_never_exceeds_need(self):
        payload = copy.deepcopy(FULL_INPUT)
        payload["budget_inr"] = 1000
        result = build_plan(payload)
        for item in result["plan"]:
            self.assertLessEqual(item["affordable_quantity"], item["quantity"])


class ValidationTests(unittest.TestCase):
    def test_negative_count_rejected(self):
        payload = copy.deepcopy(FULL_INPUT)
        payload["household"]["adults"] = -1
        result = build_plan(payload)
        self.assertEqual(result["status"], "invalid_input")
        self.assertEqual(result["errors"][0]["field"], "household.adults")

    def test_bad_enum_rejected(self):
        payload = copy.deepcopy(FULL_INPUT)
        payload["heating"]["primary"] = "bonfire"
        result = build_plan(payload)
        self.assertEqual(result["status"], "invalid_input")

    def test_non_object_body_rejected(self):
        result = build_plan(["not", "an", "object"])
        self.assertEqual(result["status"], "invalid_input")

    def test_boolean_is_not_a_count(self):
        payload = copy.deepcopy(FULL_INPUT)
        payload["household"]["children"] = True
        result = build_plan(payload)
        self.assertEqual(result["status"], "invalid_input")

    def test_out_of_range_temperature_rejected(self):
        payload = copy.deepcopy(FULL_INPUT)
        payload["climate"]["night_temp_c"] = 90
        result = build_plan(payload)
        self.assertEqual(result["status"], "invalid_input")


class ScenarioTests(unittest.TestCase):
    def test_electric_heater_with_outages_adds_backup_warmth(self):
        payload = {
            "household": {"adults": 2, "children": 0, "elderly": 0, "infants": 0},
            "climate": {"night_temp_c": 8, "power_reliability": "frequent_outages"},
            "heating": {"primary": "electric_heater"},
            "supplies": {"bedding_units": 2, "warm_layers_per_person": 1},
            "budget_inr": 4000,
        }
        result = build_plan(payload)
        self.assertIn("hot_water_bag", keys(result))
        self.assertTrue(any("power cut" in n for n in result["safety_notes"]))

    def test_warm_household_needs_less(self):
        payload = {
            "household": {"adults": 2, "children": 0, "elderly": 0, "infants": 0},
            "climate": {"night_temp_c": 20},
            "heating": {"primary": "central", "water_heating": "geyser"},
            "supplies": {"bedding_units": 4, "warm_layers_per_person": 2},
            "budget_inr": 2000,
        }
        result = build_plan(payload)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["plan"], [])
        self.assertIn("Nothing needs buying", result["summary"])

    def test_severe_without_heating_recommends_heater_first(self):
        payload = {
            "household": {"adults": 2, "children": 1, "elderly": 0, "infants": 0},
            "climate": {"night_temp_c": 1},
            "heating": {"primary": "none", "water_heating": "geyser"},
            "supplies": {"bedding_units": 3, "warm_layers_per_person": 1},
            "budget_inr": 9000,
        }
        result = build_plan(payload)
        heater = next(i for i in result["plan"] if i["item_key"] == "room_heater")
        self.assertEqual(heater["priority"], 1)
        # within a priority tier the cheaper item comes first so a tight budget
        # covers more needs; the heater is still in the essential block
        essentials = [i["item_key"] for i in result["plan"] if i["priority"] == 1]
        self.assertIn("room_heater", essentials)
        self.assertIn("blanket", essentials)


if __name__ == "__main__":
    unittest.main()
