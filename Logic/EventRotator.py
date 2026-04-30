"""
Automatic event rotation.
Events rotate every day at midnight UTC.
Each slot picks a random map from its pool.
"""

import json
import random
import threading
import time


# Map pools per slot — IDs match csv_logic/locations.csv row indices
# (same values used in EventSlots.SetEventSlotsData)
SLOT_CONFIG = {
    "0": {
        "name": "Brawl Ball",
        "maps": [24, 25, 26, 50, 51, 52],
        "tokens": 10,
    },
    "1": {
        "name": "Showdown",
        "maps": [13, 14, 15, 16, 43],
        "tokens": 10,
    },
    "2": {
        "name": "Heist",
        "maps": [17, 18, 19, 49, 55],
        "tokens": 10,
    },
    "3": {
        "name": "Gem Grab",
        "maps": [7, 8, 9, 10, 11, 12],
        "tokens": 10,
    },
    "4": {
        "name": "Bounty / Big Game",
        "maps": [21, 30, 39, 57, 67, 66],
        "tokens": 20,
    },
    "5": {
        "name": "Robo Rumble",
        "maps": [110, 111],
        "tokens": 20,
    },
    "6": {
        "name": "Duo Showdown",
        "maps": [29, 35, 36, 37, 38],
        "tokens": 10,
    },
}

EVENTS_FILE = "JSON/events.json"


def _seconds_until_midnight_utc() -> float:
    """Returns seconds from now until next UTC midnight."""
    now = time.time()
    t = time.gmtime(now)
    elapsed_today = t.tm_hour * 3600 + t.tm_min * 60 + t.tm_sec
    return 86400 - elapsed_today


def rotate_events() -> None:
    """Pick new random maps for every slot and reset collected tokens."""
    try:
        with open(EVENTS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}

    for slot, cfg in SLOT_CONFIG.items():
        data[slot] = {
            "ID":       random.choice(cfg["maps"]),
            "Ended":    0,
            "Tokens":   cfg["tokens"],
            "Collected": [],
            "Modifier": 0,
        }

    with open(EVENTS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    lines = [f"  slot {s}: {SLOT_CONFIG[s]['name']} → map {data[s]['ID']}"
             for s in SLOT_CONFIG]
    print(f"[EVENTS] Rotated at {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}")
    for line in lines:
        print(line)


class EventRotator:
    _thread: threading.Thread = None

    @classmethod
    def start(cls) -> None:
        if cls._thread and cls._thread.is_alive():
            return
        cls._thread = threading.Thread(target=cls._loop, name="EventRotator", daemon=True)
        cls._thread.start()
        wait_min = int(_seconds_until_midnight_utc() // 60)
        print(f"[EVENTS] Rotator started — next rotation in {wait_min // 60}h {wait_min % 60}m (UTC midnight)")

    @classmethod
    def _loop(cls) -> None:
        while True:
            wait = _seconds_until_midnight_utc()
            time.sleep(wait)
            rotate_events()
            # sleep a little so we don't fire twice in the same second
            time.sleep(2)
