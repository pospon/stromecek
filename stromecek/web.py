from flask import Flask, jsonify, request

from .effects import EFFECTS
from .state import MANUAL, InvalidState

MAX_TIMER_MINUTES = 24 * 60


def create_app(controller):
    app = Flask(__name__)

    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    @app.get("/api/effects")
    def effects():
        listed = [{"id": k, "name": e.name, "uses_colors": e.uses_colors} for k, e in EFFECTS.items()]
        return jsonify(listed + [{"id": MANUAL, "name": "Vlastní", "uses_colors": False}])

    @app.get("/api/state")
    def state():
        return jsonify(controller.snapshot())

    @app.post("/api/state")
    def update():
        try:
            controller.update(request.get_json())
        except InvalidState as e:
            return jsonify(error=str(e)), 400
        return jsonify(controller.snapshot())

    @app.post("/api/timer")
    def timer():
        body = request.get_json()
        minutes = body.get("minutes") if isinstance(body, dict) else None
        if type(minutes) is not int or not 0 <= minutes <= MAX_TIMER_MINUTES:
            return jsonify(error=f"minutes must be 0-{MAX_TIMER_MINUTES}"), 400
        controller.set_timer(minutes)
        return jsonify(controller.snapshot())

    return app
