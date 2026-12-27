import "../../notificationstate" as Shared
import QtQuick
import Quickshell
import Quickshell.Io

Rectangle {
    id: root

    required property var theme

    readonly property int unread: Shared.NotificationState.unread

    readonly property bool doNotDisturb: Shared.NotificationState.doNotDisturb

    readonly property bool centreOpened: Shared.NotificationState.centreOpened

    implicitWidth:
        theme.capsuleWidth

    implicitHeight:
        theme.capsuleWidth

    radius: width / 2

    color:
        mouse.pressed
        || mouse.containsMouse
        || centreOpened
        ? root.theme.hover
        : root.theme.surface

    Canvas {
        id: bell

        anchors.centerIn: parent

        width: 17
        height: 17

        readonly property color ink:
            root.unread > 0
            || root.centreOpened
            ? root.theme.accent
            : root.theme.muted

        onInkChanged: requestPaint()

        onPaint: {
            const ctx = getContext("2d")

            ctx.clearRect(
                0,
                0,
                width,
                height
            )

            ctx.strokeStyle = bell.ink

            ctx.lineWidth = 1.5

            ctx.lineJoin = "round"

            ctx.lineCap = "round"

            ctx.beginPath()

            ctx.moveTo(4, 7)

            ctx.bezierCurveTo(
                4, 0,
                13, 0,
                13, 7
            )

            ctx.lineTo(13, 10)

            ctx.lineTo(15, 12)

            ctx.lineTo(2, 12)

            ctx.lineTo(4, 10)

            ctx.closePath()

            ctx.moveTo(6.5, 14)

            ctx.quadraticCurveTo(
                8.5, 17,
                10.5, 14
            )

            if (root.doNotDisturb) {
                ctx.moveTo(1, 1)

                ctx.lineTo(16, 16)
            }

            ctx.stroke()
        }

        Connections {
            target: root

            function onUnreadChanged() {
                bell.requestPaint()
            }

            function onDoNotDisturbChanged() {
                bell.requestPaint()
            }

            function onCentreOpenedChanged() {
                bell.requestPaint()
            }
        }
    }

    Rectangle {
        anchors {
            top: parent.top

            right: parent.right

            topMargin: 4

            rightMargin: 4
        }

        width: 6
        height: 6

        radius: 3

        color: root.theme.accent

        visible:
            root.unread > 0
            && !root.doNotDisturb
    }

    MouseArea {
        id: mouse

        anchors.fill: parent

        hoverEnabled: true

        cursorShape:
            Qt.PointingHandCursor

        acceptedButtons:
            Qt.LeftButton
            | Qt.RightButton

        onClicked: event => {
            if (event.button === Qt.RightButton)
                Shared.NotificationState.toggleDnd()
            else
                Shared.NotificationState.toggleCentre()
        }
    }

    Behavior on color {
        ColorAnimation {
            duration:
                root.theme.animationFast
        }
    }
}