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
install -m 644 deploy/stromecek.service /etc/systemd/system/stromecek.service
systemctl daemon-reload
systemctl enable stromecek
systemctl restart stromecek
