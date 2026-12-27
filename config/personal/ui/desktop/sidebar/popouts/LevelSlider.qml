import QtQuick
import QtQuick.Controls.Basic as Controls

Controls.Slider {
    id: root

    required property var theme

    property color tint: theme.accent

    from: 0
    to: 1

    implicitHeight: 26

    leftPadding: 6
    rightPadding: 6

    background: Rectangle {
        x: root.leftPadding

        y: root.topPadding
           + root.availableHeight / 2 - height / 2

        width: root.availableWidth
        height: 5

        radius: height / 2
        color: root.theme.divider

        Rectangle {
            width: root.visualPosition * parent.width
            height: parent.height

            radius: parent.radius
            color: root.tint
        }
    }

    handle: Rectangle {
        x: root.leftPadding
           + root.visualPosition
             * (root.availableWidth - width)

        y: root.topPadding
           + root.availableHeight / 2 - height / 2

        width: root.pressed ? 16 : 12
        height: width

        radius: width / 2
        color: root.tint

        Behavior on width {
            NumberAnimation {
                duration: root.theme.animationFast
            }
        }
    }
}