import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Io

Item {
    id: root

    readonly property var ambientWorkspaces:
        Hyprland.workspaces.values.filter(workspace =>
            workspace.toplevels.values.some(window => {
                const appId =
                    window.wayland?.appId
                    || window.lastIpcObject?.class
                    || ""

                return appId === "ambient-art"
                    || appId === "ambient-spotify"
                    || appId === "ambient-dashboard"
            })
        )

    readonly property var workspaceIds:
        ambientWorkspaces.map(workspace => workspace.id)

    readonly property int workspaceId:
        workspaceIds.length > 0 ? workspaceIds[0] : -1

    readonly property var monitor:
        ambientWorkspaces.length > 0 ? ambientWorkspaces[0].monitor : null

    readonly property string monitorName: monitor?.name ?? ""

    readonly property bool shown:
        Hyprland.monitors.values.some(monitor =>
            monitor.activeWorkspace
            && workspaceIds.includes(monitor.activeWorkspace.id))

    property bool locked: false

    // On screen and unlocked: the only time anything needs to update.
    readonly property bool active: shown && !locked

    // scripts/lock opens this file each time the screen locks. Hyprland has no
    // lock event, so from then on ask it until the screen is unlocked again.
    property int checks: 0

    FileView {
        path: Quickshell.env("XDG_RUNTIME_DIR") + "/personal-lock.lock"
        watchChanges: true
        printErrors: false

        onFileChanged: {
            root.checks = 10
            poll.running = true
        }
    }

    Process {
        id: poll

        command: ["hyprctl", "-j", "locked"]

        stdout: StdioCollector {
            onStreamFinished: {
                const was = root.locked

                try {
                    root.locked = JSON.parse(text).locked === true
                } catch (error) {
                    root.locked = false
                }

                root.checks = root.locked ? 10
                    : was ? 0 : root.checks - 1

                if (root.checks > 0)
                    again.restart()
            }
        }
    }

    Timer {
        id: again
        interval: 1500
        onTriggered: poll.running = true
    }

    Component.onCompleted: poll.running = true
}
