import QtQuick

Canvas {
    id: root

    required property var theme

    property string name: ""
    property color tint: theme.accent
    property int level: 100

    width: theme.iconSize
    height: theme.iconSize

    antialiasing: true

    onNameChanged: requestPaint()
    onTintChanged: requestPaint()
    onLevelChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()

    onPaint: {
        const ctx = getContext("2d")

        ctx.reset()
        ctx.clearRect(0, 0, width, height)
        ctx.scale(width / 24, height / 24)

        ctx.strokeStyle = root.tint
        ctx.fillStyle = root.tint
        ctx.lineWidth = root.theme.strokeWidth
        ctx.lineCap = "round"
        ctx.lineJoin = "round"

        function line(x1, y1, x2, y2) {
            ctx.moveTo(x1, y1)
            ctx.lineTo(x2, y2)
        }

        ctx.beginPath()

        switch (root.name) {
        case "arch":
            ctx.moveTo(12, 1)
            ctx.lineTo(23, 23)
            ctx.lineTo(15, 18)
            ctx.lineTo(12, 13)
            ctx.lineTo(9, 18)
            ctx.lineTo(1, 23)
            ctx.closePath()
            ctx.fill()
            break

        case "wifi":
        case "wifi-off":
        case "wifi-disconnected":
            ctx.moveTo(3, 8)
            ctx.quadraticCurveTo(12, 0, 21, 8)

            ctx.moveTo(6, 12)
            ctx.quadraticCurveTo(12, 6, 18, 12)

            ctx.moveTo(9, 16)
            ctx.quadraticCurveTo(12, 13, 15, 16)

            ctx.stroke()

            ctx.beginPath()
            ctx.arc(12, 20, 1, 0, Math.PI * 2)
            ctx.fill()

            if (root.name !== "wifi") {
                ctx.beginPath()
                line(3, 3, 21, 21)
                ctx.stroke()
            }

            break

        case "bluetooth":
            ctx.moveTo(6, 6)
            ctx.lineTo(18, 17)
            ctx.lineTo(12, 22)
            ctx.lineTo(12, 2)
            ctx.lineTo(18, 7)
            ctx.lineTo(6, 18)
            ctx.stroke()
            break

        case "volume":
        case "volume-muted":
            ctx.moveTo(3, 9)
            ctx.lineTo(7, 9)
            ctx.lineTo(13, 4)
            ctx.lineTo(13, 20)
            ctx.lineTo(7, 15)
            ctx.lineTo(3, 15)
            ctx.closePath()
            ctx.stroke()

            ctx.beginPath()

            if (root.name === "volume-muted") {
                line(17, 9, 22, 15)
                line(22, 9, 17, 15)
            } else {
                ctx.moveTo(16, 8)
                ctx.quadraticCurveTo(21, 12, 16, 16)

                if (root.level >= 60) {
                    ctx.moveTo(19, 4)
                    ctx.quadraticCurveTo(25, 12, 19, 20)
                }
            }

            ctx.stroke()
            break

        case "microphone":
        case "microphone-muted":
            ctx.moveTo(9, 5)
            ctx.quadraticCurveTo(9, 2, 12, 2)
            ctx.quadraticCurveTo(15, 2, 15, 5)

            ctx.lineTo(15, 11)
            ctx.quadraticCurveTo(15, 14, 12, 14)
            ctx.quadraticCurveTo(9, 14, 9, 11)
            ctx.closePath()

            ctx.moveTo(5, 10)
            ctx.lineTo(5, 12)
            ctx.quadraticCurveTo(5, 19, 12, 19)
            ctx.quadraticCurveTo(19, 19, 19, 12)
            ctx.lineTo(19, 10)

            line(12, 19, 12, 22)

            if (root.name === "microphone-muted")
                line(3, 3, 21, 21)

            ctx.stroke()
            break

        case "brightness":
            ctx.arc(12, 12, 4, 0, Math.PI * 2)
            ctx.stroke()
            ctx.beginPath()

            for (let i = 0; i < 8; i++) {
                const angle = i * Math.PI / 4

                line(
                    12 + Math.cos(angle) * 7,
                    12 + Math.sin(angle) * 7,
                    12 + Math.cos(angle) * 10,
                    12 + Math.sin(angle) * 10
                )
            }

            ctx.stroke()
            break

        case "battery":
        case "battery-charging":
            ctx.moveTo(4, 6)
            ctx.lineTo(18, 6)
            ctx.quadraticCurveTo(20, 6, 20, 8)
            ctx.lineTo(20, 16)
            ctx.quadraticCurveTo(20, 18, 18, 18)
            ctx.lineTo(4, 18)
            ctx.quadraticCurveTo(2, 18, 2, 16)
            ctx.lineTo(2, 8)
            ctx.quadraticCurveTo(2, 6, 4, 6)
            ctx.closePath()

            line(22, 10, 22, 14)
            ctx.stroke()

            if (root.name === "battery-charging") {
                ctx.beginPath()
                ctx.moveTo(12, 8)
                ctx.lineTo(9, 12)
                ctx.lineTo(13, 12)
                ctx.lineTo(10, 16)
                ctx.stroke()
            } else {
                ctx.globalAlpha = 0.65

                ctx.fillRect(
                    4.5,
                    8.5,
                    13 * Math.max(
                        0,
                        Math.min(100, root.level)
                    ) / 100,
                    7
                )

                ctx.globalAlpha = 1
            }

            break

        case "chevron":
            ctx.moveTo(6, 9)
            ctx.lineTo(12, 15)
            ctx.lineTo(18, 9)
            ctx.stroke()
            break

        case "close":
            line(6, 6, 18, 18)
            line(18, 6, 6, 18)
            ctx.stroke()
            break

        case "check":
            ctx.moveTo(5, 12)
            ctx.lineTo(10, 17)
            ctx.lineTo(20, 7)
            ctx.stroke()
            break

        case "lock":
            ctx.strokeRect(5, 10, 14, 11)

            ctx.beginPath()
            ctx.moveTo(8, 10)
            ctx.lineTo(8, 6)
            ctx.quadraticCurveTo(12, 0, 16, 6)
            ctx.lineTo(16, 10)
            ctx.stroke()
            break

        case "refresh":
            ctx.arc(12, 12, 8, 0.4, Math.PI * 1.9)
            ctx.stroke()

            ctx.beginPath()
            ctx.moveTo(20, 3)
            ctx.lineTo(20, 10)
            ctx.lineTo(13, 10)
            ctx.stroke()
            break

        case "speaker":
            ctx.strokeRect(5, 2, 14, 20)

            ctx.beginPath()
            ctx.arc(12, 15, 4, 0, Math.PI * 2)
            ctx.stroke()

            ctx.beginPath()
            ctx.arc(12, 6, 1.5, 0, Math.PI * 2)
            ctx.stroke()
            break
        }
    }
}