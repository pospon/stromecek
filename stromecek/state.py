import json
import os
import re

from .effects import EFFECTS, N

MANUAL = "manual"
DEFAULTS = {
    "on": True,
    "effect": "rainbow",
    "brightness": 30,
    "speed": 50,
    "colors": ["#ff0000", "#00ff00"],
    "pixels": ["#000000"] * N,
    "schedule": {"enabled": False, "on": "16:00", "off": "22:00"},
}
COLOR = re.compile(r"#[0-9a-fA-F]{6}")
TIME = re.compile(r"([01]\d|2[0-3]):[0-5]\d")


class InvalidState(ValueError):
    pass


def _percent(v):
    return type(v) is int and 1 <= v <= 100


def _colors(v, low, high):
    return (isinstance(v, list) and low <= len(v) <= high
            and all(isinstance(c, str) and COLOR.fullmatch(c) for c in v))


def _schedule(v):
    return (isinstance(v, dict) and v.keys() == {"enabled", "on", "off"} and type(v["enabled"]) is bool
            and all(isinstance(v[k], str) and TIME.fullmatch(v[k]) for k in ("on", "off"))
            and v["on"] != v["off"])


VALID = {
    "on": lambda v: type(v) is bool,
    "effect": lambda v: isinstance(v, str) and (v in EFFECTS or v == MANUAL),
    "brightness": _percent,
    "speed": _percent,
    "colors": lambda v: _colors(v, 1, 8),
    "pixels": lambda v: _colors(v, N, N),
    "schedule": _schedule,
}


def apply_patch(state, patch):
    if not isinstance(patch, dict):
        raise InvalidState("expected a JSON object")
    for key, value in patch.items():
        if key not in VALID or not VALID[key](value):
            raise InvalidState(f"invalid value for {key}")
    return {**state, **patch}


def load(path):
    try:
        return apply_patch(DEFAULTS, json.loads(path.read_text()))
    except (OSError, ValueError):
        return DEFAULTS


def save(path, state):
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w") as f:
        json.dump(state, f)
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(path)
