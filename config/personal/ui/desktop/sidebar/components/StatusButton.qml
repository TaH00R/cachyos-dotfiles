import QtQuick

Rectangle {
    id: root

    required property var theme

    property string iconName: ""
    property string label: ""
    property color accent: theme.accent

    property bool active: true
    property bool actionable: true
    property bool selected: false

    property int level: 100

    property real wheelTotal: 0

    signal clicked()
    signal rightClicked()
    signal scrolled(int direction)

    implicitWidth: 26
    implicitHeight: label.length > 0 ? 34 : 25

    radius: 8

    color: selected
           ? theme.hover
           : mouse.pressed && actionable
             ? theme.pressed
             : mouse.containsMouse && actionable
               ? theme.hover
               : "transparent"

    Column {
        anchors.centerIn: parent

        spacing: 1

        Glyph {
            anchors.horizontalCenter: parent.horizontalCenter

            theme: root.theme
            name: root.iconName
            tint: root.accent
            level: root.level

            opacity: root.active ? 1 : 0.4

            Behavior on opacity {
                NumberAnimation {
                    duration: root.theme.animationFast
                }
            }
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter

            visible: root.label.length > 0

            text: root.label
            color: root.accent

            font.pixelSize: 8
            font.weight: Font.Medium
        }
    }

    MouseArea {
        id: mouse

        anchors.fill: parent

        hoverEnabled: true
        enabled: root.actionable

        cursorShape: Qt.PointingHandCursor

        acceptedButtons: Qt.LeftButton | Qt.RightButton

        onClicked: event => {
            if (event.button === Qt.RightButton)
                root.rightClicked()
            else
                root.clicked()
        }

        onWheel: event => {
            const delta = event.angleDelta.y

            if (delta === 0)
                return

            event.accepted = true

            // Touchpads send many small events, so wait for a full notch.
            if (delta * root.wheelTotal < 0)
                root.wheelTotal = 0

            root.wheelTotal += delta

            if (Math.abs(root.wheelTotal) < 120)
                return

            root.scrolled(root.wheelTotal > 0 ? 1 : -1)
            root.wheelTotal = 0
        }
    }

    Behavior on color {
        ColorAnimation {
            duration: root.theme.animationFast
        }
    }
}