"""Day, night and weather. Time only passes outdoors while the hero acts: walking, fighting, fishing.

Standing still stops the clock, and a night at Rosa's inn wakes the hero at dawn. The weather is
rolled for each new day (at midnight), when Mira's garden also grows (gameplay/garden.py). Night adds night-only fish; rain brings quicker bites and
more rare fish. Enemies and battles are not affected.
"""

import random

START_HOUR = 8.0
WAKE_HOUR = 7.0
HOURS_PER_TILE = 0.02     # 50 tiles walked per hour (~11 s at walking speed)
HOURS_PER_BATTLE = 0.3
HOURS_PER_CAST = 0.15
WEATHERS = {"clear": 65, "rain": 35}  # chance weights for a new day
RAIN_WAIT = 0.6           # rain: bites come this much sooner
RAIN_RARE_WEIGHT = 1.6    # rain: rare fish (weight < 15) bite this much more often

OUTDOORS = {"village", "field", "field_east", "field_west", "field_south", "field_north"}

# The village keeps hours: these doors are locked at night (Rosa's inn never closes),
# Logan packs up his stall and Tomi goes home.
CLOSED_AT_NIGHT = {"village_smithy", "village_library", "village_apothecary"}

PHASE_NAMES = {"day": "낮", "evening": "저녁", "night": "밤"}
WEATHER_NAMES = {"clear": "맑음", "rain": "비"}


def phase(hour):
    if 6 <= hour < 17:
        return "day"
    if 17 <= hour < 20:
        return "evening"
    return "night"


def is_night(field):
    return phase(field.hour) == "night"


def shops_open(field):
    return not is_night(field)


def is_raining(field):
    return field.weather == "rain"


def _roll(rng):
    # rng.random() decides, so tests can force the weather: below the rain share means rain.
    rain_share = WEATHERS["rain"] / sum(WEATHERS.values())
    return "rain" if rng.random() < rain_share else "clear"


def advance(field, hours, rng=random):
    """Move the clock on; each midnight passed starts a new day with fresh weather."""
    total = field.hour + hours
    while total >= 24:
        total -= 24
        from gameplay.garden import end_day
        end_day(field)  # the day's watering (or rain) is booked before the weather changes
        field.day += 1
        field.weather = _roll(rng)
    field.hour = total


def after_battle(field, rng=random):
    advance(field, HOURS_PER_BATTLE, rng)


def sleep_until_morning(field, rng=random):
    """A night at the inn: wake at dawn (the next day unless it is already past midnight)."""
    hours = (WAKE_HOUR - field.hour) % 24 or 24
    advance(field, hours, rng)
    field.hour = WAKE_HOUR


def label(field):
    hour = int(field.hour)
    shown = hour % 12 or 12
    ampm = "오전" if hour < 12 else "오후"
    return f"{field.day}일째 · {PHASE_NAMES[phase(field.hour)]} {ampm} {shown}시 · {WEATHER_NAMES[field.weather]}"
