import QtQuick
import QtQuick.Controls.Basic as Controls

Controls.Button {
    id: root

    required property var theme

    property bool primary: false
    property bool destructive: false

    implicitHeight: 32
    implicitWidth: Math.max(
        72,
        contentItem.implicitWidth + 24
    )

    padding: 8

    font.pixelSize: 11
    font.weight: Font.Medium

    contentItem: Text {
        text: root.text

        color: root.primary
               ? root.theme.accentForeground
               : root.destructive
                 ? root.theme.danger
                 : root.theme.foreground

        font: root.font

        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
    }

    background: Rectangle {
        radius: 8

        opacity: root.enabled ? 1 : 0.4

        color: root.primary
               ? root.down
                 ? Qt.darker(root.theme.accent, 1.15)
                 : root.theme.accent
               : root.down
                 ? root.theme.pressed
                 : root.hovered
                   ? root.theme.hover
                   : root.theme.surface

        Behavior on color {
            ColorAnimation {
                duration: root.theme.animationFast
            }
        }
    }
}