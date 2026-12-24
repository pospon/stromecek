import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "deploy" / "wifi-watch.sh"


@pytest.fixture
def watch(tmp_path):
    """Runs the script with stubbed system commands and returns the commands it called."""
    bin_dir, calls = tmp_path / "bin", tmp_path / "calls"
    bin_dir.mkdir()
    for name in ("nmcli", "modprobe", "systemctl", "sleep"):
        (bin_dir / name).write_text(f'#!/bin/sh\necho "{name} $*" >> {calls}\n')
    (bin_dir / "ip").write_text('#!/bin/sh\necho "default via 10.0.0.100 dev wlan0"\n')
    uptime = tmp_path / "uptime"

    def run(online, uptime_seconds=7200):
        (bin_dir / "ping").write_text(f"#!/bin/sh\nexit {0 if online else 1}\n")
        for f in bin_dir.iterdir():
            f.chmod(0o755)
        uptime.write_text(f"{uptime_seconds}.00 1.00\n")
        calls.write_text("")
        subprocess.run(["bash", SCRIPT], check=True, capture_output=True, env={
            "PATH": f"{bin_dir}:{os.environ['PATH']}",
            "RUNTIME_DIRECTORY": str(tmp_path), "UPTIME_FILE": str(uptime)})
        return calls.read_text()
    return run


def test_nothing_happens_while_online(watch):
    assert watch(online=True) == ""


def test_first_failure_reconnects(watch):
    called = watch(online=False)
    assert "nmcli device connect wlan0" in called
    assert "modprobe" not in called


def test_third_failure_reloads_the_wifi_driver(watch):
    called = [watch(online=False) for _ in range(3)]
    assert "modprobe" not in called[1]
    assert "modprobe -r" in called[2] and "modprobe brcmfmac" in called[2]


def test_tenth_failure_reboots(watch):
    called = [watch(online=False) for _ in range(10)]
    assert "reboot" not in "".join(called[:9])
    assert "systemctl reboot" in called[9]


def test_no_reboot_within_an_hour_after_start(watch):
    called = [watch(online=False, uptime_seconds=3000) for _ in range(12)]
    assert "reboot" not in "".join(called)


def test_success_resets_the_failure_count(watch):
    watch(online=False), watch(online=False), watch(online=True)
    assert "modprobe" not in watch(online=False)
