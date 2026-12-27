import QtQuick

Item {
    id: root

    property var samples: []

    property color lineColor: "#bdc9ef"
    property color gridColor: "#393941"

    property real minimum: 0
    property real maximum: 100

    property bool autoScale: false

    implicitWidth: 140
    implicitHeight: 40

    onSamplesChanged: graph.requestPaint()
    onLineColorChanged: graph.requestPaint()
    onMaximumChanged: graph.requestPaint()

    Canvas {
        id: graph

        anchors.fill: parent

        antialiasing: true

        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()

        onPaint: {
            const ctx = getContext("2d")

            ctx.clearRect(
                0,
                0,
                width,
                height
            )

            ctx.strokeStyle = root.gridColor
            ctx.lineWidth = 0.5

            for (let i = 1; i < 4; i++) {
                const y = height * i / 4

                ctx.beginPath()
                ctx.moveTo(0, y)
                ctx.lineTo(width, y)
                ctx.stroke()
            }

            const values = root.samples

            if (!values || values.length < 2)
                return

            let upper = root.maximum

            if (root.autoScale) {
                upper = Math.max(
                    1,
                    Math.max.apply(
                        null,
                        values
                    ) * 1.2
                )
            }

            const range = Math.max(
                1,
                upper - root.minimum
            )

            const step =
                (width - 4)
                / Math.max(1, values.length - 1)

            function point(index) {
                const normalized = Math.max(
                    0,
                    Math.min(
                        1,
                        (values[index] - root.minimum)
                        / range
                    )
                )

                return {
                    x: 2 + index * step,
                    y: height - 2
                       - normalized * (height - 4)
                }
            }

            const first = point(0)

            const gradient =
                ctx.createLinearGradient(
                    0, 0,
                    0, height
                )

            const color = root.lineColor

            gradient.addColorStop(
                0,
                Qt.rgba(
                    color.r,
                    color.g,
                    color.b,
                    0.22
                )
            )

            gradient.addColorStop(
                1,
                Qt.rgba(
                    color.r,
                    color.g,
                    color.b,
                    0
                )
            )

            ctx.beginPath()
            ctx.moveTo(first.x, height)
            ctx.lineTo(first.x, first.y)

            for (let i = 1; i < values.length; i++) {
                const p = point(i)
                ctx.lineTo(p.x, p.y)
            }

            const last = point(values.length - 1)

            ctx.lineTo(last.x, height)
            ctx.closePath()

            ctx.fillStyle = gradient
            ctx.fill()

            ctx.beginPath()
            ctx.moveTo(first.x, first.y)

            for (let i = 1; i < values.length; i++) {
                const p = point(i)
                ctx.lineTo(p.x, p.y)
            }

            ctx.strokeStyle = root.lineColor
            ctx.lineWidth = 1.5

            ctx.lineCap = "round"
            ctx.lineJoin = "round"

            ctx.stroke()
        }
    }
}