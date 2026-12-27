import QtQuick
import Quickshell
import "../popouts" as Popouts

Rectangle {
    id: root

    required property var theme

    implicitWidth: theme.capsuleWidth
    implicitHeight: clockContent.implicitHeight + 16

    radius: width / 2

    color: mouse.pressed
           ? theme.pressed
           : mouse.containsMouse || calendar.visible
             ? theme.hover
             : theme.surface

    SystemClock {
        id: clock

        precision: SystemClock.Minutes
    }

    Column {
        id: clockContent

        anchors.centerIn: parent

        spacing: 3

        Text {
            anchors.horizontalCenter: parent.horizontalCenter

            text: Qt.formatDateTime(clock.date, "hh")

            color: calendar.visible
                   ? root.theme.accent
                   : root.theme.foreground

            font.family: root.theme.fontFamily
            font.pixelSize: 15
            font.weight: Font.DemiBold
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter

            text: Qt.formatDateTime(clock.date, "mm")

            color: calendar.visible
                   ? root.theme.accent
                   : root.theme.foreground

            font.family: root.theme.fontFamily
            font.pixelSize: 15
            font.weight: Font.DemiBold
        }

        Item {
            anchors.horizontalCenter: parent.horizontalCenter

            width: 16
            height: 7

            Rectangle {
                anchors.centerIn: parent

                width: 14
                height: 1

                color: root.theme.divider
            }
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter

            text: Qt.formatDateTime(clock.date, "ddd").toUpperCase()

            color: root.theme.muted

            font.family: root.theme.fontFamily
            font.pixelSize: 8
            font.weight: Font.Medium
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter

            text: Qt.formatDateTime(clock.date, "dd")

            color: root.theme.accent

            font.family: root.theme.fontFamily
            font.pixelSize: 14
            font.weight: Font.DemiBold
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter

            text: Qt.formatDateTime(clock.date, "MMM").toUpperCase()

            color: root.theme.muted

            font.family: root.theme.fontFamily
            font.pixelSize: 8
            font.weight: Font.Medium
        }
    }

    MouseArea {
        id: mouse

        anchors.fill: parent

        hoverEnabled: true

        cursorShape: Qt.PointingHandCursor

        acceptedButtons: Qt.LeftButton

        onClicked: calendar.toggle()
    }

    Popouts.Calendar {
        id: calendar

        theme: root.theme
        targetItem: root
    }

    Behavior on color {
        ColorAnimation {
            duration: root.theme.animationFast
        }
    }
}