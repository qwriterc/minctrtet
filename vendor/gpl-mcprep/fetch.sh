#!/usr/bin/env bash
# Fetch MCprep 3.6.3 without the game asset pack, with telemetry disabled.
set -euo pipefail
cd "$(dirname "$0")"
VERSION="3.6.3"
if [ -d src ]; then
  echo "src/ already exists; remove it to re-fetch"
  exit 0
fi
mkdir -p src
curl -sSL -o mcprep.zip \
  "https://github.com/Moo-Ack-Productions/MCprep/releases/download/${VERSION}/MCprep_addon_${VERSION}.zip"
unzip -q -o mcprep.zip -d src
rm -f mcprep.zip
rm -rf src/MCprep_addon/__pycache__ src/MCprep_addon/MCprep_resources
patch -p1 -d src/MCprep_addon < 0001-disable-telemetry.patch
echo "ready: point BLENDER_USER_SCRIPTS at a scripts dir containing addons/MCprep_addon"
