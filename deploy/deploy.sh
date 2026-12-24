#!/bin/bash
# Runs on the Mac: tests, copies the project to the Raspberry Pi and installs it.
set -euo pipefail
cd "$(dirname "$0")/.."
.venv/bin/pytest -q
SSH=(ssh -i ~/.ssh/raspberry_pi -o IdentitiesOnly=yes -o HostKeyAlias=stromecek.local stromecek@10.0.0.168)
COPYFILE_DISABLE=1 tar --no-xattrs -czf - --exclude __pycache__ stromecek deploy | "${SSH[@]}" 'rm -rf ~/stromecek-src && mkdir ~/stromecek-src && tar xzf - -C ~/stromecek-src'
"${SSH[@]}" 'sudo -n ~/stromecek-src/deploy/install.sh'
