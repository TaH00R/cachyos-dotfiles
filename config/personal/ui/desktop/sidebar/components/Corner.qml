import QtQuick

Canvas {
    id: root

    property color fillColor: "#141419"
    property bool inverted: false

    implicitWidth: 12
    implicitHeight: 12

    antialiasing: true

    onFillColorChanged: requestPaint()
    onInvertedChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()

    onPaint: {
        const ctx = getContext("2d")

        ctx.reset()
        ctx.clearRect(0, 0, width, height)
        ctx.save()

        if (inverted) {
            ctx.translate(0, height)
            ctx.scale(1, -1)
        }

        ctx.fillStyle = root.fillColor

        ctx.beginPath()
        ctx.moveTo(0, 0)
        ctx.lineTo(width, 0)
        ctx.quadraticCurveTo(0, 0, 0, height)
        ctx.closePath()
        ctx.fill()

        ctx.restore()
    }
}