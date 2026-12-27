import QtQuick
import Quickshell
import "../popouts" as Popouts

Rectangle {
    id: root

    required property var theme

    implicitWidth: theme.capsuleWidth
    implicitHeight: theme.capsuleWidth

    radius: width / 2

    color: mouse.pressed
           ? theme.pressed
           : mouse.containsMouse || menu.visible
             ? theme.hover
             : theme.surface

    Canvas {
        id: powerIcon

        anchors.centerIn: parent

        width: 18
        height: 18

        readonly property color ink:
            menu.visible
            ? root.theme.accent
            : root.theme.secondary

        onInkChanged: requestPaint()

        onPaint: {
            const ctx = getContext("2d")

            ctx.clearRect(
                0,
                0,
                width,
                height
            )

            ctx.strokeStyle = powerIcon.ink

            ctx.lineWidth = 1.5
            ctx.lineCap = "round"

            ctx.beginPath()

            ctx.arc(
                9, 10,
                6,
                -Math.PI / 3,
                Math.PI * 4 / 3
            )

            ctx.moveTo(9, 2)
            ctx.lineTo(9, 9)

            ctx.stroke()
        }
    }

    MouseArea {
        id: mouse

        anchors.fill: parent

        hoverEnabled: true

        cursorShape: Qt.PointingHandCursor

        onClicked: menu.toggle()
    }

    Popouts.PowerMenu {
        id: menu

        theme: root.theme

        targetItem: root
    }

    Behavior on color {
        ColorAnimation {
            duration: root.theme.animationFast
        }
    }
}