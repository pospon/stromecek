#!/bin/bash
# Runs every minute and brings WiFi back when the router stops answering.
set -u
# The driver never switches WL_ON off, so neither its reload nor a reboot woke a deaf radio.
mmc_driver="${MMC_DRIVER:-/sys/bus/platform/drivers/mmc-bcm2835}"
mmc_host=3f300000.mmcnr
count_file="$RUNTIME_DIRECTORY/failures"
gateway=$(ip route show default dev wlan0 | awk '{print $3; exit}')
if [ -n "$gateway" ] && ping -c 3 -W 2 "$gateway" >/dev/null 2>&1; then
  rm -f "$count_file"
  exit 0
fi
failures=$(( $(cat "$count_file" 2>/dev/null || echo 0) + 1 ))
echo "$failures" > "$count_file"
read -r uptime _ < "${UPTIME_FILE:-/proc/uptime}"
echo "router unreachable, failure $failures, visible networks: $(iw dev wlan0 scan 2>/dev/null | grep -c 'SSID: .')"
if [ "$failures" -ge 10 ] && [ "${uptime%.*}" -ge 3600 ]; then
  echo "rebooting"
  systemctl reboot
elif [ $((failures % 2)) -eq 0 ]; then
  echo "power cycling the WiFi chip"
  echo "$mmc_host" > "$mmc_driver/unbind"
  # Low for one second, then toggled back to high.
  gpioset -t 1s,0 WL_ON=0
  sleep 1
  echo "$mmc_host" > "$mmc_driver/bind"
else
  echo "reconnecting"
  nmcli device wifi rescan ifname wlan0
  sleep 5
  nmcli device connect wlan0
fi
exit 0
