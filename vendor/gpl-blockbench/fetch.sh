#!/usr/bin/env bash
# Fetch Blockbench at the pinned tag into ./src (GPL-3, kept as a separate program).
set -euo pipefail
cd "$(dirname "$0")"
TAG="v5.2.4"
if [ -d src ]; then
  echo "src/ already exists; remove it to re-fetch"
else
  git clone --depth 1 --branch "$TAG" https://github.com/JannisX11/blockbench.git src
fi
cd src
git apply ../patches/*.patch
echo "patched: $(git status -s | tr '\n' ' ')"
echo "next: npm ci && node ./build.js --target=web"
