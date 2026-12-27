import QtQuick

Rectangle {
    id: root

    required property var theme

    property string symbol: "close"

    property color tint: theme.secondary

    property bool selected: false

    signal clicked()

    implicitWidth: 28
    implicitHeight: 28

    radius: 7

    color: selected
           ? theme.elevated
           : mouse.pressed
             ? theme.pressed
             : mouse.containsMouse
               ? theme.hover
               : "transparent"

    onSymbolChanged: icon.requestPaint()
    onTintChanged: icon.requestPaint()

    Canvas {
        id: icon

        anchors.centerIn: parent

        width: 18
        height: 18

        onPaint: {
            const ctx = getContext("2d")

            ctx.clearRect(0, 0, width, height)

            ctx.strokeStyle = root.tint
            ctx.fillStyle = root.tint

            ctx.lineWidth = 1.4
            ctx.lineCap = "round"
            ctx.lineJoin = "round"

            ctx.beginPath()

            switch (root.symbol) {
            case "close":
                ctx.moveTo(4, 4)
                ctx.lineTo(14, 14)

                ctx.moveTo(14, 4)
                ctx.lineTo(4, 14)
                break

            case "search":
                ctx.arc(7.5, 7.5, 4.5, 0, Math.PI * 2)

                ctx.moveTo(11, 11)
                ctx.lineTo(15, 15)
                break

            case "pin":
                ctx.moveTo(6, 2)
                ctx.lineTo(12, 2)
                ctx.lineTo(11, 8)
                ctx.lineTo(14, 11)
                ctx.lineTo(4, 11)
                ctx.lineTo(7, 8)
                ctx.closePath()

                ctx.moveTo(9, 11)
                ctx.lineTo(9, 16)
                break

            case "trash":
                ctx.moveTo(3, 5)
                ctx.lineTo(15, 5)

                ctx.moveTo(6, 5)
                ctx.lineTo(6, 3)
                ctx.lineTo(12, 3)
                ctx.lineTo(12, 5)

                ctx.moveTo(5, 5)
                ctx.lineTo(6, 16)
                ctx.lineTo(12, 16)
                ctx.lineTo(13, 5)

                ctx.moveTo(8, 8)
                ctx.lineTo(8, 13)

                ctx.moveTo(10, 8)
                ctx.lineTo(10, 13)
                break

            case "shield":
                ctx.moveTo(9, 2)
                ctx.lineTo(15, 5)
                ctx.lineTo(15, 10)

                ctx.quadraticCurveTo(
                    14, 14,
                    9, 17
                )

                ctx.quadraticCurveTo(
                    4, 14,
                    3, 10
                )

                ctx.lineTo(3, 5)
                ctx.closePath()
                break

            case "text":
                ctx.rect(4, 2, 10, 14)

                for (let i = 0; i < 3; i++) {
                    ctx.moveTo(6.5, 6 + i * 3)
                    ctx.lineTo(11.5, 6 + i * 3)
                }

                break

            case "image":
                ctx.rect(2, 3, 14, 12)

                ctx.moveTo(3, 13)
                ctx.lineTo(7, 8)
                ctx.lineTo(10, 11)
                ctx.lineTo(12, 9)
                ctx.lineTo(16, 13)

                ctx.stroke()

                ctx.beginPath()
                ctx.arc(12, 6.5, 1.2, 0, Math.PI * 2)
                break
            }

            ctx.stroke()
        }
    }

    MouseArea {
        id: mouse

        anchors.fill: parent

        hoverEnabled: true

        cursorShape: Qt.PointingHandCursor

        onClicked: root.clicked()
    }

    Behavior on color {
        ColorAnimation {
            duration: root.theme.animationFast
        }
    }
}