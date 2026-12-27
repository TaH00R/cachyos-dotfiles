import QtQuick

// Text in a box of lineHeight * size, centred like a CSS line box.
Item {
    id: root

    required property var theme

    property alias text: label.text
    property alias color: label.color
    property alias elide: label.elide
    property alias maximumLineCount: label.maximumLineCount
    property alias wrapMode: label.wrapMode

    property real size: 17
    property int weight: 400
    property real stretch: 100
    property real tracking: 0
    property real lineHeight: 1.35
    property bool tabular: false

    implicitWidth: label.implicitWidth
    implicitHeight: size * lineHeight * Math.max(1, label.lineCount)

    Text {
        id: label

        anchors.verticalCenter: parent.verticalCenter
        width: root.width

        textFormat: Text.PlainText
        color: root.theme.text

        lineHeightMode: Text.FixedHeight
        lineHeight: lineCount > 1
            ? root.size * root.lineHeight
            : Math.ceil(metrics.height)

        font.family: root.theme.sans
        font.pixelSize: root.size
        font.weight: root.weight
        font.letterSpacing: root.size * root.tracking
        font.variableAxes: ({ wght: root.weight, wdth: root.stretch })
        font.features: root.tabular ? ({ tnum: 1 }) : ({})
    }

    FontMetrics {
        id: metrics
        font: label.font
    }
}
