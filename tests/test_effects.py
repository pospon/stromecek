import pytest

from stromecek.effects import EFFECTS

RED, GREEN = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
TIMES = [i * 0.13 for i in range(300)]


@pytest.mark.parametrize("effect_id", EFFECTS)
def test_every_effect_returns_25_valid_colours(effect_id):
    for t in TIMES:
        frame = EFFECTS[effect_id].render(t, [RED, GREEN])
        assert len(frame) == 25
        assert all(len(p) == 3 and all(0 <= c <= 1 for c in p) for p in frame)


@pytest.mark.parametrize("effect_id", EFFECTS)
def test_every_effect_works_with_one_colour(effect_id):
    assert len(EFFECTS[effect_id].render(1.0, [RED])) == 25


@pytest.mark.parametrize("effect_id", [e for e in EFFECTS if e != "solid"])
def test_animated_effect_changes_and_lights_up(effect_id):
    frames = [EFFECTS[effect_id].render(t, [RED, GREEN]) for t in TIMES]
    assert any(f != frames[0] for f in frames)
    assert any(c > 0.3 for f in frames for p in f for c in p)


def test_solid_shows_first_colour_everywhere():
    assert EFFECTS["solid"].render(5.0, [GREEN, RED]) == [GREEN] * 25


def test_chase_lights_a_single_head():
    frame = EFFECTS["chase"].render(0.0, [RED])
    assert sum(p == RED for p in frame) == 1


def test_mix_goes_through_several_effects():
    from stromecek.effects import mix_effect_at
    assert len({mix_effect_at(t) for t in range(0, 600, 5)}) > 5
