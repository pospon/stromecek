import json

import pytest

from stromecek.state import DEFAULTS, InvalidState, apply_patch, load, save


def test_patch_changes_only_given_fields():
    new = apply_patch(DEFAULTS, {"brightness": 70})
    assert new == {**DEFAULTS, "brightness": 70}


@pytest.mark.parametrize("patch", [
    {"brightness": 0}, {"brightness": 101}, {"brightness": "50"}, {"brightness": True},
    {"speed": 0}, {"effect": "nope"}, {"effect": []}, {"on": 1}, {"unknown": 1},
    {"colors": []}, {"colors": ["red"]}, {"colors": ["#ff0000"] * 9}, {"colors": "#ff0000"},
    {"pixels": ["#ff0000"] * 24}, {"schedule": {"enabled": True, "on": "25:00", "off": "22:00"}},
    {"schedule": {"enabled": True, "on": "16:00", "off": "16:00"}}, {"schedule": {}}, [], None,
])
def test_invalid_patch_is_rejected(patch):
    with pytest.raises(InvalidState):
        apply_patch(DEFAULTS, patch)


def test_saved_state_is_loaded_back(tmp_path):
    path = tmp_path / "state.json"
    state = apply_patch(DEFAULTS, {"effect": "fire", "on": False})
    save(path, state)
    assert load(path) == state


@pytest.mark.parametrize("content", ["", "{broken", json.dumps({"brightness": 900}), "[]"])
def test_damaged_file_falls_back_to_defaults(tmp_path, content):
    path = tmp_path / "state.json"
    path.write_text(content)
    assert load(path) == DEFAULTS


def test_missing_file_falls_back_to_defaults(tmp_path):
    assert load(tmp_path / "none.json") == DEFAULTS
