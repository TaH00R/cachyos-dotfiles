#!/bin/bash
# Run as root: restores the stock power-profiles-daemon setup.
systemctl disable --now platform-profile-sync.service
rm -f /usr/local/bin/platform-profile-sync /etc/systemd/system/platform-profile-sync.service
rm -f /etc/systemd/system/power-profiles-daemon.service.d/personal-platform.conf
rmdir --ignore-fail-on-non-empty /etc/systemd/system/power-profiles-daemon.service.d
systemctl daemon-reload
systemctl restart power-profiles-daemon.service
