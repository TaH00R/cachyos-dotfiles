import QtQuick
import "shared" as Shared

// One measurement with its last minute or so drawn behind it.
Rectangle {
    id: root

    property var info: ({})

    color: Shared.AdaptiveTheme.surface
    onInfoChanged: canvas.requestPaint()

    Canvas {
        id: canvas

        anchors.fill: parent
        anchors.topMargin: 34

        readonly property color tint: Shared.AdaptiveTheme.accent
        onTintChanged: requestPaint()
        onWidthChanged: requestPaint()

        onPaint: {
            const context = getContext("2d")
            const points = root.info.history || []
            context.clearRect(0, 0, width, height)

            if (points.length < 2)
                return

            const step = width / 59
            const left = width - (points.length - 1) * step
            const y = value => height - 1 - Math.min(1, value / root.info.top) * (height - 4)

            context.beginPath()
            points.forEach((value, i) => context.lineTo(left + i * step, y(value)))
            context.strokeStyle = tint
            context.lineWidth = 1.5
            context.stroke()
            context.lineTo(width, height)
            context.lineTo(left, height)
            context.closePath()
            context.fillStyle = Qt.alpha(tint, 0.15)
            context.fill()
        }
    }

    Label {
        x: 10; y: 8
        text: root.info.name || ""
        color: Shared.AdaptiveTheme.muted
    }

    Label {
        anchors.right: parent.right
        anchors.rightMargin: 10
        y: 7
        text: root.info.value || ""
        font.pixelSize: 14
        font.weight: Font.DemiBold
    }

    Label {
        x: 10; y: 27
        width: parent.width - 20
        text: root.info.detail || ""
        color: Shared.AdaptiveTheme.secondary
        font.pixelSize: 11
    }
}
