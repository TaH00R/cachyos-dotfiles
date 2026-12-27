import QtQuick

// Fills its window and lets the content be laid out in design px.
Rectangle {
    id: root

    required property var theme

    default property alias content: canvas.data

    readonly property real designWidth: width / theme.unit
    readonly property real designHeight: height / theme.unit

    color: theme.tile
    clip: true

    Item {
        id: canvas

        width: root.designWidth
        height: root.designHeight

        scale: root.theme.unit
        transformOrigin: Item.TopLeft
    }
}
