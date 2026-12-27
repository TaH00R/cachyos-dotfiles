import QtQuick
import Quickshell
import Quickshell.Io

import "services" as Services
import "sidebar" as Sidebar
import "notifications" as Notifications
import "clipboard" as Clipboard
import "switcher" as Switcher
import "wallpaper" as Wallpaper
import "snap" as Snap
import "music" as Music

ShellRoot {
    id: root

    Services.BatteryService {
        id: batteryService
    }

    Sidebar.SidebarModule {
        id: sidebar
    }

    Notifications.NotificationModule {
        id: notifications
    }

    Clipboard.ClipboardModule {
        id: clipboard
    }

    Switcher.SwitcherModule {
        id: switcher
    }

    Wallpaper.WallpaperModule {
        id: wallpaper
    }

    Snap.SnapModule {
        id: snap
    }

    Music.MusicModule {
        id: music
    }

    IpcHandler {
        target: "desktop"

        function status(): string {
            return JSON.stringify({
                sidebar: sidebar !== null,
                notifications: notifications !== null,
                clipboard: clipboard !== null,
                switcher: switcher !== null,
                wallpaper: wallpaper !== null
            })
        }
    }
}
