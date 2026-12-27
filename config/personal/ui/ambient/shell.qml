//@ pragma AppId ambient-spotify

import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.UPower

import "components" as Components
import "services" as Services

ShellRoot {
    id: root

    readonly property var screen:
        Quickshell.screens.find(s => s.name === visibility.monitorName)
        || Quickshell.screens[0]

    readonly property bool animate: visibility.active && !motion.reduced
    readonly property bool onBattery: UPower.onBattery

    FontLoader { source: "fonts/InstrumentSans.ttf" }
    FontLoader { source: "fonts/SometypeMono.ttf" }

    Theme {
        id: theme

        unit: root.screen
            ? Math.min(1, root.screen.width / 1920, root.screen.height / 1080)
            : 1
    }

    Services.VisibilityService { id: visibility }
    Services.MotionService { id: motion }
    Services.GitHubService { id: github }

    Services.SessionService {
        id: tracker
        active: visibility.active
    }

    Services.MediaService {
        id: media
        active: visibility.active
    }

    FloatingWindow {
        title: "AMBIENT — GitHub"
        implicitWidth: 1365 * theme.unit
        implicitHeight: 724 * theme.unit
        color: theme.tile

        Components.CityTile {
            anchors.fill: parent
            theme: theme
            github: github
            raining: root.animate
            slow: root.onBattery
        }
    }

    FloatingWindow {
        title: "AMBIENT — Session"
        implicitWidth: 711 * theme.unit
        implicitHeight: 314 * theme.unit
        color: theme.tile

        Components.SessionTile {
            anchors.fill: parent
            theme: theme
            tracker: tracker
        }
    }

    FloatingWindow {
        title: "AMBIENT — Clock"
        implicitWidth: 460 * theme.unit
        implicitHeight: 250 * theme.unit
        color: theme.accent

        Components.ClockTile {
            anchors.fill: parent
            theme: theme
        }
    }

    FloatingWindow {
        title: "AMBIENT — Spotify"
        implicitWidth: 460 * theme.unit
        implicitHeight: 788 * theme.unit
        color: theme.tile

        Components.PlayerTile {
            anchors.fill: parent
            theme: theme
            media: media
            animate: root.animate
        }
    }

    // Keeps the terminal's fetch output true until the prompt is first used.
    readonly property string fetchState: [
        visibility.active, media.title, media.playing,
        UPower.displayDevice?.state,
        theme.accent, theme.now
    ].join("|")

    onFetchStateChanged: {
        if (visibility.active)
            fetchDelay.restart()
    }

    Timer {
        id: fetchDelay
        interval: 800
        onTriggered: fetchRefresh.running = true
    }

    // Keeps the session time and battery level moving.
    Timer {
        interval: 30000
        repeat: true
        running: visibility.active
        onTriggered: fetchRefresh.running = true
    }

    Process {
        id: fetchRefresh
        command: [Quickshell.env("HOME")
            + "/.config/personal/ambient/terminal/fetch.py", "--refresh"]
    }

    IpcHandler {
        target: "ambient"

        function setReducedMotion(value: bool): void {
            motion.reduced = value
        }

        function status(): string {
            return JSON.stringify({
                workspace: visibility.workspaceId,
                visible: visibility.shown,
                locked: visibility.locked,
                reducedMotion: motion.reduced,
                onBattery: root.onBattery,
                rain: root.animate,
                vinyl: root.animate && media.playing,
                spotifyUpdates: media.active,
                sessionUpdates: tracker.active
            })
        }
    }
}
