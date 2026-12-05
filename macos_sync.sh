#!/bin/sh
# Copy files the board needs, onto the CIRCUITPY drive
# The board reloads on its own, once the files are written
set -e
cd "$(dirname "$0")"

dest=/Volumes/CIRCUITPY
if [ ! -d "$dest" ]; then
    echo "CIRCUITPY drive not found - is the board plugged in?" >&2
    exit 1
fi
if [ ! -f .env ]; then
    echo "No .env file - copy .env.template to .env and fill it in." >&2
    exit 1
fi

# -X keeps macOS from writing ._ metadata files onto the drive
mkdir -p "$dest/lib"
cp -RX lib/ "$dest/lib/"
cp -X feathers3.py .env code.py "$dest/"
sync
echo "Synced to $dest"
