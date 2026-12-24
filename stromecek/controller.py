import logging
import threading
import time
from datetime import datetime

from .driver import encode_frame
from .effects import BLACK, EFFECTS, N
from .state import MANUAL, apply_patch, load, save

FRAME_SECONDS = 1 / 25
SAVE_DELAY = 2
log = logging.getLogger(__name__)


def parse_color(value):
    return tuple(int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))


def format_color(pixel):
    return "#" + "".join(f"{round(c * 255):02x}" for c in pixel)


def in_window(schedule, now):
    start, end, current = schedule["on"], schedule["off"], now.strftime("%H:%M")
    if start < end:
        return start <= current < end
    return current >= start or current < end


class Controller:
    def __init__(self, driver, path, monotonic=time.monotonic, now=datetime.now):
        self._driver, self._path = driver, path
        self._monotonic, self._now = monotonic, now
        self._state = load(path)
        self._lock = threading.RLock()
        self._stop = threading.Event()
        self._last_tick = monotonic()
        self._changed_at = None
        self._off_at = None
        self._was_in_window = None
        self.phase = 0.0
        self.frame = [BLACK] * N

    def update(self, patch):
        with self._lock:
            self._state = apply_patch(self._state, patch)
            self._changed_at = self._monotonic()
            if "schedule" in patch:
                self._was_in_window = None

    def set_timer(self, minutes):
        with self._lock:
            self._off_at = self._monotonic() + minutes * 60 if minutes else None

    def snapshot(self):
        with self._lock:
            left = None if self._off_at is None else max(0, round(self._off_at - self._monotonic()))
            return {**self._state, "timer_seconds": left, "frame": [format_color(p) for p in self.frame]}

    def tick(self):
        with self._lock:
            now = self._monotonic()
            self.phase += (now - self._last_tick) * 2 ** ((self._state["speed"] - 50) / 25)
            self._last_tick = now
            self._apply_schedule()
            if self._off_at is not None and now >= self._off_at:
                self._off_at = None
                self.update({"on": False})
            if self._changed_at is not None and now - self._changed_at >= SAVE_DELAY:
                self._save()
            self.frame = self._render()
            data = encode_frame(self.frame, self._state["brightness"])
        self._driver.write(data)

    def _apply_schedule(self):
        schedule = self._state["schedule"]
        if not schedule["enabled"]:
            return
        inside = in_window(schedule, self._now())
        if inside != self._was_in_window:
            self._was_in_window = inside
            self.update({"on": inside})

    def _render(self):
        state = self._state
        if not state["on"]:
            return [BLACK] * N
        if state["effect"] == MANUAL:
            return [parse_color(c) for c in state["pixels"]]
        return EFFECTS[state["effect"]].render(self.phase, [parse_color(c) for c in state["colors"]])

    def _save(self):
        self._changed_at = None
        try:
            save(self._path, self._state)
        except OSError:
            log.exception("state was not saved")

    def run(self):
        while not self._stop.is_set():
            started = time.monotonic()
            self.tick()
            self._stop.wait(max(0, FRAME_SECONDS - (time.monotonic() - started)))

    def stop(self):
        self._stop.set()

    def close(self):
        if self._changed_at is not None:
            self._save()
        self._driver.write(encode_frame([BLACK] * N, self._state["brightness"]))
