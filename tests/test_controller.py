from datetime import datetime

import pytest

from stromecek.controller import Controller
from stromecek.driver import encode_frame
from stromecek.state import load

OFF = [(0.0, 0.0, 0.0)] * 25


class Clock:
    def __init__(self):
        self.mono, self.wall = 100.0, datetime(2026, 12, 24, 12, 0)


class RecordingDriver:
    def __init__(self):
        self.frames = []

    def write(self, data):
        self.frames.append(data)


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def driver():
    return RecordingDriver()


@pytest.fixture
def ctl(clock, driver, tmp_path):
    return Controller(driver, tmp_path / "s.json", lambda: clock.mono, lambda: clock.wall)


def test_tick_sends_the_selected_colour(ctl, driver):
    ctl.update({"effect": "solid", "colors": ["#ff0000"], "brightness": 100})
    ctl.tick()
    assert driver.frames[-1] == encode_frame([(1.0, 0.0, 0.0)] * 25, 100)


def test_switched_off_tree_is_dark(ctl):
    ctl.update({"on": False})
    ctl.tick()
    assert ctl.frame == OFF


def test_manual_effect_shows_each_pixel(ctl):
    ctl.update({"effect": "manual", "pixels": ["#0000ff"] + ["#000000"] * 24})
    ctl.tick()
    assert ctl.frame[0] == (0.0, 0.0, 1.0)
    assert ctl.frame[1:] == OFF[1:]


def test_timer_switches_off_after_given_minutes(ctl, clock):
    ctl.set_timer(10)
    clock.mono += 599
    ctl.tick()
    assert ctl.snapshot()["on"] is True
    assert ctl.snapshot()["timer_seconds"] == 1
    clock.mono += 1
    ctl.tick()
    assert ctl.snapshot()["on"] is False
    assert ctl.snapshot()["timer_seconds"] is None


def test_timer_can_be_cancelled(ctl, clock):
    ctl.set_timer(1)
    ctl.set_timer(0)
    clock.mono += 100
    ctl.tick()
    assert ctl.snapshot()["on"] is True


@pytest.mark.parametrize("hour,expected", [(15, False), (16, True), (23, True), (0, True), (1, False)])
def test_schedule_over_midnight(ctl, clock, hour, expected):
    ctl.update({"schedule": {"enabled": True, "on": "16:00", "off": "01:00"}})
    clock.wall = clock.wall.replace(hour=hour)
    ctl.tick()
    assert ctl.snapshot()["on"] is expected


def test_manual_switch_wins_until_next_schedule_change(ctl, clock):
    ctl.update({"schedule": {"enabled": True, "on": "16:00", "off": "22:00"}})
    ctl.tick()
    ctl.update({"on": True})
    ctl.tick()
    assert ctl.snapshot()["on"] is True
    clock.wall = clock.wall.replace(hour=17)
    ctl.tick()
    clock.wall = clock.wall.replace(hour=22)
    ctl.tick()
    assert ctl.snapshot()["on"] is False


def test_state_is_saved_only_after_changes_settle(ctl, clock, tmp_path):
    ctl.update({"brightness": 77})
    ctl.tick()
    assert not (tmp_path / "s.json").exists()
    clock.mono += 3
    ctl.tick()
    assert load(tmp_path / "s.json")["brightness"] == 77


def test_close_saves_state_and_darkens_the_tree(ctl, driver, tmp_path):
    ctl.update({"brightness": 33})
    ctl.close()
    assert load(tmp_path / "s.json")["brightness"] == 33
    assert driver.frames[-1] == encode_frame(OFF, 33)


def test_higher_speed_moves_the_animation_faster(ctl, clock):
    def advance(speed):
        ctl.update({"speed": speed})
        before = ctl.phase
        clock.mono += 0.1
        ctl.tick()
        return ctl.phase - before
    ctl.tick()
    assert advance(100) > advance(50) > advance(1) > 0
