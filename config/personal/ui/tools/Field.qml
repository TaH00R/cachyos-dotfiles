import QtQuick
import "shared" as Shared

Rectangle {
    id: root

    property alias text: input.text
    property string placeholder: ""
    property alias input: input

    signal accepted()

    implicitHeight: 30
    color: Shared.AdaptiveTheme.surface
    border.width: 1
    border.color: input.activeFocus ? Shared.AdaptiveTheme.accent : Shared.AdaptiveTheme.divider

    TextInput {
        id: input

        anchors.fill: parent
        anchors.leftMargin: 10
        anchors.rightMargin: 10
        verticalAlignment: TextInput.AlignVCenter
        clip: true
        activeFocusOnTab: true
        selectByMouse: true
        color: Shared.AdaptiveTheme.foreground
        selectionColor: Shared.AdaptiveTheme.accent
        selectedTextColor: Shared.AdaptiveTheme.accentForeground
        font.family: "CaskaydiaCove Nerd Font Mono"
        font.pixelSize: 12
        onAccepted: root.accepted()
    }

    Label {
        anchors.fill: input
        verticalAlignment: Text.AlignVCenter
        visible: !input.text
        text: root.placeholder
        color: Shared.AdaptiveTheme.muted
    }
}
