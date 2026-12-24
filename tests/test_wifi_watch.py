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
    for name in ("nmcli", "gpioset", "systemctl", "sleep"):
        (bin_dir / name).write_text(f'#!/bin/sh\necho "{name} $*" >> {calls}\n')
    (bin_dir / "ip").write_text('#!/bin/sh\necho "default via 10.0.0.100 dev wlan0"\n')
    (bin_dir / "iw").write_text("#!/bin/sh\necho 'SSID: a'; echo 'SSID: b'\n")
    uptime, host_driver = tmp_path / "uptime", tmp_path / "driver"
    host_driver.mkdir()

    def run(online, uptime_seconds=7200):
        (bin_dir / "ping").write_text(f"#!/bin/sh\nexit {0 if online else 1}\n")
        for f in bin_dir.iterdir():
            f.chmod(0o755)
        uptime.write_text(f"{uptime_seconds}.00 1.00\n")
        calls.write_text("")
        for name in ("unbind", "bind"):
            (host_driver / name).write_text("")
        result = subprocess.run(["bash", SCRIPT], check=True, capture_output=True, text=True, env={
            "PATH": f"{bin_dir}:{os.environ['PATH']}", "MMC_DRIVER": str(host_driver),
            "RUNTIME_DIRECTORY": str(tmp_path), "UPTIME_FILE": str(uptime)})
        chip = "".join(f"{n} {(host_driver / n).read_text()}" for n in ("unbind", "bind"))
        return calls.read_text() + chip + result.stdout
    return run


def test_nothing_happens_while_online(watch):
    assert watch(online=True) == "unbind bind "


def test_first_failure_reconnects_and_logs_what_the_radio_hears(watch):
    called = watch(online=False)
    assert "nmcli device connect wlan0" in called
    assert "visible networks: 2" in called
    assert "mmcnr" not in called


def test_every_second_failure_power_cycles_the_wifi_chip(watch):
    called = [watch(online=False) for _ in range(4)]
    assert ["unbind 3f300000.mmcnr" in c and "\nbind 3f300000.mmcnr" in c for c in called] == [False, True, False, True]
    assert ["WL_ON=0" in c for c in called] == [False, True, False, True]


def test_tenth_failure_reboots(watch):
    called = [watch(online=False) for _ in range(10)]
    assert "reboot" not in "".join(called[:9])
    assert "systemctl reboot" in called[9]


def test_no_reboot_within_an_hour_after_start(watch):
    called = [watch(online=False, uptime_seconds=3000) for _ in range(12)]
    assert "reboot" not in "".join(called)


def test_success_resets_the_failure_count(watch):
    watch(online=False), watch(online=True)
    assert "mmcnr" not in watch(online=False)
