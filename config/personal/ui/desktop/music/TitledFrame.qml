import QtQuick
import "../shared" as Shared

// A thin square frame with its title set into the top edge.
Item {
    id: frame

    property string title: ""
    default property alias content: inside.data

    readonly property var theme: Shared.AdaptiveTheme

    Rectangle {
        anchors.fill: parent
        anchors.topMargin: 8
        color: "transparent"
        border.width: 1
        border.color: frame.theme.divider
    }

    Rectangle {
        x: 12
        width: titleText.implicitWidth + 12
        height: 16
        color: frame.theme.background

        Text {
            id: titleText
            anchors.centerIn: parent
            text: frame.title
            textFormat: Text.PlainText
            color: frame.theme.accent
            font.family: "CaskaydiaCove Nerd Font Mono"
            font.pixelSize: 12
            font.weight: Font.DemiBold
        }
    }

    Item {
        id: inside
        anchors.fill: parent
        anchors.margins: 14
        anchors.topMargin: 24
    }
}
