#!/bin/bash
# Runs on the Raspberry Pi as root, from the unpacked project folder.
set -euo pipefail
cd "$(dirname "$0")/.."
packages="python3-flask python3-waitress python3-lgpio"
if ! dpkg -s $packages >/dev/null 2>&1; then
  apt-get update -q
  DEBIAN_FRONTEND=noninteractive apt-get install -yq --no-install-recommends $packages
fi
install -d /opt/stromecek
rm -rf /opt/stromecek/stromecek
cp -r stromecek /opt/stromecek/
chown -R root:root /opt/stromecek
chmod -R u=rwX,go=rX /opt/stromecek
install -m 755 deploy/wifi-watch.sh /opt/stromecek/wifi-watch.sh
install -m 644 deploy/stromecek.service deploy/wifi-watch.service deploy/wifi-watch.timer /etc/systemd/system/
install -D -m 644 deploy/wifi-powersave.conf /etc/NetworkManager/conf.d/90-stromecek-wifi-powersave.conf
install -D -m 644 deploy/journal.conf /etc/systemd/journald.conf.d/90-stromecek.conf
mkdir -p /var/log/journal
systemctl restart systemd-journald
journalctl --flush
systemctl daemon-reload
systemctl enable stromecek
systemctl restart stromecek
systemctl enable --now wifi-watch.timer
