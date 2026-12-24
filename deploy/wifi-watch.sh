#!/bin/bash
# Runs every minute and brings WiFi back when the router stops answering.
set -u
count_file="$RUNTIME_DIRECTORY/failures"
gateway=$(ip route show default dev wlan0 | awk '{print $3; exit}')
if [ -n "$gateway" ] && ping -c 3 -W 2 "$gateway" >/dev/null 2>&1; then
  rm -f "$count_file"
  exit 0
fi
failures=$(( $(cat "$count_file" 2>/dev/null || echo 0) + 1 ))
echo "$failures" > "$count_file"
read -r uptime _ < "${UPTIME_FILE:-/proc/uptime}"
echo "router unreachable, failure $failures"
if [ "$failures" -ge 10 ] && [ "${uptime%.*}" -ge 3600 ]; then
  echo "rebooting"
  systemctl reboot
elif [ $((failures % 3)) -eq 0 ]; then
  echo "reloading the WiFi driver"
  modprobe -r brcmfmac_cyw brcmfmac
  sleep 2
  modprobe brcmfmac
else
  echo "reconnecting"
  nmcli device wifi rescan ifname wlan0
  sleep 5
  nmcli device connect wlan0
fi
exit 0
