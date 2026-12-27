import QtQuick

Tile {
    id: root

    required property var tracker

    readonly property real innerWidth: designWidth - 56

    // One bar per 10 minutes until a long session runs out of room, then the
    // bars cover more time each and the caption says so.
    readonly property int barMinutes: {
        for (const minutes of [10, 20, 30, 60, 120, 240]) {
            if (tracker.session / 60 / minutes * 5 <= innerWidth)
                return minutes
        }
        return 480
    }

    readonly property int activeBars:
        Math.round(tracker.activeTime / 60 / barMinutes)

    readonly property int idleBars:
        Math.round(tracker.idleTime / 60 / barMinutes)

    readonly property int bars: Math.max(1, activeBars + idleBars)

    Label {
        id: since

        x: 28
        y: 24

        theme: root.theme
        color: root.theme.textMuted
        text: root.tracker.errorMessage.length > 0
            ? "Session tracker unavailable"
            : "This session" + root.tracker.sinceText()
    }

    Label {
        id: timer

        x: 28
        y: since.y + since.height + 8

        theme: root.theme
        text: root.tracker.formatClock(root.tracker.shown)

        size: 76
        weight: 600
        stretch: 75
        tracking: -0.02
        lineHeight: 0.95
        tabular: true
    }

    Row {
        x: root.designWidth - 28 - width
        y: timer.y + timer.height - height
        spacing: 32

        Repeater {
            model: [
                { value: root.tracker.today, label: "today" },
                { value: root.tracker.thisWeek, label: "this week" }
            ]

            Column {
                required property var modelData

                Label {
                    theme: root.theme
                    text: root.tracker.formatDuration(modelData.value)
                    size: 26
                    weight: 600
                }

                Label {
                    theme: root.theme
                    color: root.theme.textMuted
                    text: modelData.label
                }
            }
        }
    }

    Row {
        x: 28
        y: caption.y - 10 - height
        height: 58
        spacing: 2

        Repeater {
            model: root.bars

            Rectangle {
                required property int index

                readonly property bool active: index < root.activeBars
                readonly property real position:
                    index / Math.max(1, root.activeBars - 1)

                anchors.bottom: parent.bottom

                width: Math.min(12,
                    (root.innerWidth - (root.bars - 1) * 2) / root.bars)
                height: active ? 58 : 58 * 0.45
                radius: 2

                color: active
                    ? root.theme.mix(root.theme.accentDeep, root.theme.accent, position)
                    : root.theme.idle
            }
        }
    }

    Item {
        id: caption

        x: 28
        y: root.designHeight - 24 - height
        width: root.innerWidth
        height: 23

        Label {
            theme: root.theme
            text: root.tracker.formatDuration(root.tracker.activeTime) + " active"
        }

        Label {
            anchors.horizontalCenter: parent.horizontalCenter
            theme: root.theme
            color: root.theme.textMuted
            text: root.barMinutes < 60
                ? "1 bar is " + root.barMinutes + " minutes"
                : root.barMinutes === 60
                    ? "1 bar is 1 hour"
                    : "1 bar is " + root.barMinutes / 60 + " hours"
        }

        Label {
            anchors.right: parent.right
            theme: root.theme
            color: root.theme.textMuted
            text: root.tracker.formatDuration(root.tracker.idleTime) + " idle"
        }
    }
}
