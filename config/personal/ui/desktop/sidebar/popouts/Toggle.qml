import QtQuick
import QtQuick.Controls.Basic as Controls

Controls.Switch {
    id: root

    required property var theme

    implicitWidth: 42
    implicitHeight: 24

    padding: 0

    indicator: Rectangle {
        implicitWidth: 42
        implicitHeight: 24

        radius: height / 2

        color: root.checked
               ? root.theme.accent
               : root.theme.divider

        opacity: root.enabled ? 1 : 0.4

        Rectangle {
            x: root.checked ? parent.width - width - 3 : 3

            anchors.verticalCenter: parent.verticalCenter

            width: 18
            height: 18

            radius: width / 2

            color: root.checked
                   ? root.theme.accentForeground
                   : root.theme.muted

            Behavior on x {
                NumberAnimation {
                    duration: root.theme.animationNormal
                    easing.type: Easing.OutCubic
                }
            }
        }

        Behavior on color {
            ColorAnimation {
                duration: root.theme.animationNormal
            }
        }
    }
}