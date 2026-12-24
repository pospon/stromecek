import logging
import os
import signal
import threading
from pathlib import Path

from waitress import create_server

from .controller import Controller
from .driver import GpioDriver
from .web import create_app


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    state_dir = Path(os.environ.get("STATE_DIRECTORY", "."))
    controller = Controller(GpioDriver(), state_dir / "state.json")
    signal.signal(signal.SIGTERM, lambda *_: controller.stop())
    signal.signal(signal.SIGINT, lambda *_: controller.stop())
    port = int(os.environ.get("PORT", "80"))
    # Bound here, so that an occupied port stops the service instead of leaving it without the web.
    server = create_server(create_app(controller), listen=f"*:{port}", threads=4)
    threading.Thread(target=server.run, daemon=True).start()
    try:
        controller.run()
    finally:
        controller.close()


main()
