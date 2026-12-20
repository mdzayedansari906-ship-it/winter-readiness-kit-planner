"""Default price bands used by the planner.

These are *bands*, not quotes and not scraped prices. They exist so the tool can
put an order of magnitude on a plan; the frontend and README both tell the user
to replace them with local prices. Nothing here is fetched at runtime, so the
engine stays deterministic and works offline.
"""

PRICE_BASIS = (
    "Editable default price bands for India (December 2026). These are rough "
    "market bands for planning, not quotes. Check your local market before "
    "buying and edit PRICE_BANDS if your prices are different."
)

# low / high are per unit, in INR.
PRICE_BANDS = {
    "blanket": {
        "label": "Warm blanket (single bed)",
        "unit": "blanket",
        "low": 400,
        "high": 900,
    },
    "thermal_set": {
        "label": "Thermal base layer set (top + bottom)",
        "unit": "set",
        "low": 350,
        "high": 700,
    },
    "room_heater": {
        "label": "Electric room heater with tip-over cut-off",
        "unit": "heater",
        "low": 1200,
        "high": 2800,
    },
    "hot_water_bag": {
        "label": "Hot water bag",
        "unit": "bag",
        "low": 250,
        "high": 500,
    },
    "co_alarm": {
        "label": "Carbon monoxide alarm",
        "unit": "alarm",
        "low": 800,
        "high": 1600,
    },
    "room_seal": {
        "label": "Draught-sealing tape for doors and windows",
        "unit": "roll",
        "low": 150,
        "high": 400,
    },
    "geyser": {
        "label": "Small electric geyser",
        "unit": "geyser",
        "low": 4500,
        "high": 8000,
    },
}

PRIORITY_LABELS = {
    1: "Essential",
    2: "Important",
    3: "Optional",
}
