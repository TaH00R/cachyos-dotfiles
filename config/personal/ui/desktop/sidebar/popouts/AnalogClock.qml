import QtQuick

Item {
    id: root

    required property var theme
    required property date time

    implicitWidth: 86
    implicitHeight: 86

    onTimeChanged: face.requestPaint()

    Canvas {
        id: face

        anchors.fill: parent

        antialiasing: true

        onPaint: {
            const ctx = getContext("2d")

            ctx.clearRect(0, 0, width, height)

            const cx = width / 2
            const cy = height / 2
            const radius = Math.min(width, height) / 2 - 3

            ctx.beginPath()
            ctx.arc(cx, cy, radius, 0, Math.PI * 2)

            ctx.fillStyle = root.theme.calendarSurface
            ctx.fill()

            ctx.strokeStyle = root.theme.divider
            ctx.lineWidth = 1
            ctx.stroke()

            for (let i = 0; i < 60; i++) {
                const angle = i * Math.PI / 30

                const major = i % 5 === 0

                const outer = radius - 5
                const inner = outer - (major ? 5 : 2)

                ctx.beginPath()

                ctx.moveTo(
                    cx + Math.sin(angle) * inner,
                    cy - Math.cos(angle) * inner
                )

                ctx.lineTo(
                    cx + Math.sin(angle) * outer,
                    cy - Math.cos(angle) * outer
                )

                ctx.strokeStyle = major
                                  ? root.theme.muted
                                  : root.theme.divider

                ctx.lineWidth = major ? 1.5 : 0.7
                ctx.lineCap = "round"

                ctx.stroke()
            }

            const seconds = root.time.getSeconds()

            const minutes =
                root.time.getMinutes() + seconds / 60

            const hours =
                root.time.getHours() % 12 + minutes / 60

            function drawHand(angle, length, thickness, color) {
                ctx.beginPath()

                ctx.moveTo(cx, cy)

                ctx.lineTo(
                    cx + Math.sin(angle) * length,
                    cy - Math.cos(angle) * length
                )

                ctx.strokeStyle = color
                ctx.lineWidth = thickness
                ctx.lineCap = "round"

                ctx.stroke()
            }

            drawHand(
                hours * Math.PI / 6,
                radius * 0.49,
                3.2,
                root.theme.foreground
            )

            drawHand(
                minutes * Math.PI / 30,
                radius * 0.71,
                2.1,
                root.theme.secondary
            )

            drawHand(
                seconds * Math.PI / 30,
                radius * 0.79,
                1.1,
                root.theme.accent
            )

            ctx.beginPath()

            ctx.arc(cx, cy, 3, 0, Math.PI * 2)

            ctx.fillStyle = root.theme.accent

            ctx.fill()
        }
    }
}