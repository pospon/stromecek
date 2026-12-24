import pytest

from stromecek.controller import Controller
from stromecek.effects import EFFECTS
from stromecek.web import create_app


class NullDriver:
    def write(self, data):
        pass


@pytest.fixture
def client(tmp_path):
    return create_app(Controller(NullDriver(), tmp_path / "s.json")).test_client()


def test_page_is_served(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "Stromeček" in r.text


def test_effects_are_listed_with_names(client):
    listed = client.get("/api/effects").json
    assert {e["id"] for e in listed} == set(EFFECTS) | {"manual"}
    assert all(e["name"] for e in listed)


def test_change_is_visible_in_state(client):
    r = client.post("/api/state", json={"brightness": 12, "effect": "fire"})
    assert r.status_code == 200
    state = client.get("/api/state").json
    assert (state["brightness"], state["effect"]) == (12, "fire")
    assert len(state["frame"]) == 25


def test_invalid_change_returns_400_with_reason(client):
    r = client.post("/api/state", json={"brightness": 900})
    assert r.status_code == 400
    assert "brightness" in r.json["error"]


def test_timer(client):
    assert 1790 <= client.post("/api/timer", json={"minutes": 30}).json["timer_seconds"] <= 1800


@pytest.mark.parametrize("body", [{}, {"minutes": -1}, {"minutes": "5"}, {"minutes": 9999}, []])
def test_invalid_timer_returns_400(client, body):
    assert client.post("/api/timer", json=body).status_code == 400
