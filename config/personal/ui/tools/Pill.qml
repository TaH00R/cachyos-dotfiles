import QtQuick
import "shared" as Shared

Rectangle {
    id: root

    property string label: ""
    property bool danger: false
    property bool lit: false
    readonly property color tint: danger ? Shared.AdaptiveTheme.danger : Shared.AdaptiveTheme.accent

    signal clicked()

    implicitWidth: text.implicitWidth + 20
    implicitHeight: 28
    opacity: enabled ? 1 : 0.4
    activeFocusOnTab: true
    color: lit || mouse.containsMouse || activeFocus ? Qt.alpha(tint, 0.18) : "transparent"
    border.width: lit || activeFocus ? 1 : 0
    border.color: tint

    Keys.onReturnPressed: clicked()
    Keys.onSpacePressed: clicked()

    Label {
        id: text
        anchors.centerIn: parent
        text: "[ " + root.label + " ]"
        color: root.tint
    }

    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.clicked()
    }
}
