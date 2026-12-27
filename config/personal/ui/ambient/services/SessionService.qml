import QtQuick
import Quickshell
import Quickshell.Io

Item {
    id: root

    property bool active: true

    property var data: ({})

    property string errorMessage: ""

    readonly property bool available:
        data.session !== undefined

    readonly property int session:
        data.session || 0

    readonly property int activeTime:
        data.active || 0

    readonly property int idleTime:
        data.idle || 0

    readonly property int today:
        data.today || 0

    readonly property int weekly:
        data.weekly || 0

    readonly property string state:
        data.state || "offline"

    readonly property var week:
        data.week || []

    readonly property real started:
        data.started || 0

    // Active time since the locale's first day of the week.
    readonly property int thisWeek: {
        const first = Qt.locale().firstDayOfWeek % 7
        const back = (new Date().getDay() - first + 7) % 7

        return week.slice(-1 - back)
            .reduce((sum, day) => sum + day.active, 0)
    }

    // The tracker writes every few seconds; count the ones in between.
    property int shown: 0
    property real fetchedAt: 0

    function tick() {
        const running = state === "active" || state === "idle"

        const estimate = session + (running
            ? Math.floor((Date.now() - fetchedAt) / 1000)
            : 0)

        shown = running && Math.abs(estimate - shown) <= 8
            ? shown + 1
            : estimate
    }

    function sinceText() {
        if (!started)
            return ""

        const start = new Date(started * 1000)
        const time = Qt.formatDateTime(start, "HH:mm")

        const midnight = new Date()
        midnight.setHours(0, 0, 0, 0)

        const age = (midnight - start) / 86400000

        if (age <= 0)
            return ", since " + time

        if (age <= 1)
            return ", since " + time
                + (start.getHours() >= 18 ? " last night" : " yesterday")

        return ", since " + time + " on "
            + Qt.formatDateTime(start, age < 6 ? "dddd" : "d MMMM")
    }

    readonly property string backend:
        Quickshell.env("HOME")
        + "/.config/personal/ambient/session/tracker.py"

    function refresh() {
        if (reader.running)
            return

        reader.running = true
    }

    function formatClock(seconds) {
        const total = Math.max(
            0,
            Math.floor(seconds)
        )

        const hours = Math.floor(
            total / 3600
        )

        const minutes = Math.floor(
            total % 3600 / 60
        )

        const remainder = total % 60

        return String(hours)
            + ":"
            + String(minutes).padStart(2, "0")
            + ":"
            + String(remainder).padStart(2, "0")
    }

    function formatDuration(seconds) {
        const hours = Math.floor(
            seconds / 3600
        )

        const minutes = Math.floor(
            seconds % 3600 / 60
        )

        if (hours > 0)
            return hours + "h " + minutes + "m"

        if (minutes > 0)
            return minutes + "m"

        return Math.floor(seconds) + "s"
    }

    Process {
        id: reader

        command: [
            root.backend,
            "status"
        ]

        stdout: StdioCollector {
            id: output
        }

        stderr: StdioCollector {
            id: errors
        }

        onExited: (code, status) => {
            if (code !== 0) {
                root.errorMessage =
                    errors.text
                    || "Session tracker unavailable"

                return
            }

            try {
                root.data = JSON.parse(
                    output.text
                )

                root.fetchedAt = Date.now()

                if (root.shown === 0)
                    root.shown = root.session

                root.errorMessage = ""

            } catch (error) {
                root.errorMessage =
                    "Invalid tracker response"
            }
        }
    }

    Timer {
        interval: 10000

        repeat: true

        running: root.active

        onTriggered: root.refresh()
    }

    Timer {
        interval: 1000

        repeat: true

        running: root.active && root.available

        onTriggered: root.tick()
    }

    onActiveChanged: {
        if (active)
            refresh()
    }

    Component.onCompleted:
        refresh()
}