#!/bin/bash
# Run as root.
set -e
cd "$(dirname "$(readlink -f "$0")")"
trap 'echo "install failed, rolling back"; bash ./uninstall.sh' ERR
install -Dm755 platform-profile-sync /usr/local/bin/platform-profile-sync
install -Dm644 platform-profile-sync.service /etc/systemd/system/platform-profile-sync.service
install -Dm644 override.conf /etc/systemd/system/power-profiles-daemon.service.d/personal-platform.conf
systemctl daemon-reload
systemctl enable platform-profile-sync.service
systemctl restart power-profiles-daemon.service
systemctl restart platform-profile-sync.service
sleep 1
systemctl is-active power-profiles-daemon.service platform-profile-sync.service
