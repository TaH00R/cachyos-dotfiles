import QtQuick
import Quickshell

Tile {
    id: root

    color: theme.accent

    SystemClock {
        id: clock
        precision: SystemClock.Minutes
    }

    Label {
        x: 28
        y: 26

        theme: root.theme
        color: root.theme.onAccent
        text: Qt.formatDateTime(clock.date, "HH:mm")

        size: 190
        weight: 600
        stretch: 75
        tracking: -0.04
        lineHeight: 0.78
        tabular: true
    }

    Label {
        x: 28
        y: root.designHeight - 26 - height

        theme: root.theme
        color: root.theme.onAccent
        text: Qt.formatDateTime(clock.date, "dddd d MMMM")

        size: 25
        weight: 500
        lineHeight: 1
    }

    Row {
        x: root.designWidth - 28 - width
        y: root.designHeight - 26 - height
        height: 24
        spacing: 2

        Repeater {
            model: 24

            Rectangle {
                required property int index

                anchors.bottom: parent.bottom
                width: 2
                height: index % 6 === 0 ? 24 : 14
                color: root.theme.onAccent
                opacity: index <= clock.hours ? 1 : 0.31
            }
        }
    }
}
