import QtQuick
import Quickshell
import Quickshell.Io

Item {
    id: root

    property bool active: true

    property bool loading: false

    property var data: ({})

    property string errorMessage: ""

    readonly property bool available:
        data.weeks !== undefined

    readonly property string login:
        data.login || ""

    readonly property int total:
        data.total || 0

    readonly property int today:
        data.today || 0

    readonly property int currentStreak:
        data.currentStreak || 0

    readonly property int longestStreak:
        data.longestStreak || 0

    readonly property int lastSeven:
        data.lastSeven || 0

    readonly property bool stale:
        data.stale || false

    readonly property var weeks:
        data.weeks || []

    readonly property string backend:
        Quickshell.env("HOME")
        + "/.config/personal/ambient/github/activity.py"

    function refresh(force) {
        if (fetchProcess.running)
            return

        loading = true

        errorMessage = ""

        fetchProcess.command = force
            ? [backend, "--refresh"]
            : [backend]

        fetchProcess.running = true
    }

    function updatedText() {
        if (!available)
            return ""

        return Qt.formatDateTime(
            new Date(data.updated * 1000),
            "hh:mm"
        )
    }

    Process {
        id: fetchProcess

        stdout: StdioCollector {
            id: output
        }

        stderr: StdioCollector {
            id: errors
        }

        onExited: (code, status) => {
            root.loading = false

            try {
                const result = JSON.parse(
                    output.text
                )

                if (result.weeks !== undefined)
                    root.data = result

                if (result.error)
                    root.errorMessage = result.error

            } catch (error) {
                root.errorMessage =
                    errors.text
                    || "Unable to retrieve GitHub activity"
            }
        }
    }

    Timer {
        interval: 900000

        repeat: true

        running: root.active

        onTriggered: root.refresh(false)
    }

    onActiveChanged: {
        if (active)
            refresh(false)
    }

    Component.onCompleted:
        refresh(false)
}