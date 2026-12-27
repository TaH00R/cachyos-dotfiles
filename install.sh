#!/usr/bin/env bash
# Set this desktop up on a CachyOS (or Arch) machine. Safe to run again.

set -euo pipefail

cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")"

if [[ "${1:-}" != "--no-packages" ]]; then
    mapfile -t packages < setup/packages
    sudo pacman -S --needed "${packages[@]}"
fi

bin/dots link

mapfile -t services < setup/services
systemctl --user daemon-reload
systemctl --user enable "${services[@]}"

echo
echo "Done. Log out and choose Hyprland (uwsm) to start."
echo "Then pick a wallpaper with Super+Shift+W; the colours follow it."
