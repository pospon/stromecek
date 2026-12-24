import colorsys
import math
import random
from typing import Callable, NamedTuple

N = 25
BLACK = (0.0, 0.0, 0.0)
WHITE = (1.0, 1.0, 1.0)
MIX_SECONDS = 20


class Effect(NamedTuple):
    name: str
    uses_colors: bool
    render: Callable


EFFECTS = {}


def effect(effect_id, name, uses_colors=True):
    def register(render):
        EFFECTS[effect_id] = Effect(name, uses_colors, render)
        return render
    return register


def scale(color, k):
    return tuple(c * k for c in color)


def blend(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def hue(h):
    return colorsys.hsv_to_rgb(h % 1, 1.0, 1.0)


def rnd(*key):
    return random.Random(repr(key)).random()


def wave(x):
    return (1 - math.cos(2 * math.pi * x)) / 2


def noise(t, i):
    step = math.floor(t)
    return rnd(step, i) + (rnd(step + 1, i) - rnd(step, i)) * (t - step)


@effect("solid", "Jedna barva")
def solid(t, colors):
    return [colors[0]] * N


@effect("rainbow", "Duha", False)
def rainbow(t, colors):
    return [hue(t * 0.1 + i / N) for i in range(N)]


@effect("huecycle", "Přelévání barev", False)
def huecycle(t, colors):
    return [hue(t * 0.05)] * N


@effect("fade", "Prolínání zvolených barev")
def fade(t, colors):
    pos = t * 0.4
    i = int(pos)
    return [blend(colors[i % len(colors)], colors[(i + 1) % len(colors)], wave(pos % 1 / 2))] * N


@effect("breathe", "Dýchání")
def breathe(t, colors):
    pos = t * 0.25
    return [scale(colors[int(pos) % len(colors)], wave(pos % 1))] * N


@effect("sparkle", "Jiskření")
def sparkle(t, colors):
    out = []
    for i in range(N):
        pos = t * 0.8 + rnd("offset", i)
        turn = int(pos)
        lit = rnd("lit", i, turn) < 0.5
        color = colors[int(rnd("color", i, turn) * len(colors))]
        out.append(scale(color, wave(pos % 1)) if lit else BLACK)
    return out


@effect("snow", "Sníh", False)
def snow(t, colors):
    base = (0.0, 0.02, 0.12)
    out = []
    for i in range(N):
        pos = t * 0.6 + rnd("snow", i)
        flake = rnd("flake", i, int(pos)) < 0.3
        out.append(blend(base, WHITE, (1 - pos % 1) ** 2) if flake else base)
    return out


@effect("candle", "Svíčka", False)
def candle(t, colors):
    return [scale((1.0, 0.45, 0.08), 0.5 + 0.5 * noise(t * 6, i)) for i in range(N)]


@effect("fire", "Oheň", False)
def fire(t, colors):
    out = []
    for i in range(N):
        heat = noise(t * 5, i)
        out.append(scale((1.0, 0.6 * heat ** 2, 0.0), 0.25 + 0.75 * heat))
    return out


@effect("chase", "Běžící světlo")
def chase(t, colors):
    pos = int(t * 8)
    color = colors[pos // N % len(colors)]
    return [scale(color, max(0.0, 1 - ((pos - i) % N) / 6)) for i in range(N)]


@effect("wipe", "Postupné rozsvěcení")
def wipe(t, colors):
    pos = int(t * 8)
    turn, head = divmod(pos, N)
    return [colors[(turn if i <= head else turn - 1) % len(colors)] if turn or i <= head else BLACK
            for i in range(N)]


@effect("alternate", "Střídání barev")
def alternate(t, colors):
    palette = colors if len(colors) > 1 else [colors[0], BLACK]
    return [palette[(i + int(t)) % len(palette)] for i in range(N)]


@effect("confetti", "Konfety", False)
def confetti(t, colors):
    return [hue(rnd("confetti", i, int(t * 1.5 + rnd("shift", i)))) for i in range(N)]


@effect("aurora", "Polární záře", False)
def aurora(t, colors):
    return [colorsys.hsv_to_rgb(0.33 + 0.45 * noise(t * 0.4, i), 1.0, 0.15 + 0.85 * noise(t * 0.7, i + 100))
            for i in range(N)]


@effect("strobe", "Záblesky")
def strobe(t, colors):
    # At most 3 flashes per second at top speed (4x), the photosensitive-epilepsy limit.
    pos = t * 0.75
    return [colors[int(pos) % len(colors)] if pos % 1 < 0.2 else BLACK] * N


def mix_effect_at(t):
    choices = [e for e in EFFECTS if e not in ("mix", "solid", "strobe")]
    turn = int(t // MIX_SECONDS)
    order = random.Random(turn // len(choices)).sample(choices, len(choices))
    return order[turn % len(choices)]


@effect("mix", "Náhodný mix")
def mix(t, colors):
    return EFFECTS[mix_effect_at(t)].render(t, colors)
