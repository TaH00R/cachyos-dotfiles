import QtQuick
import QtQuick.Layouts

Rectangle {
    id: root

    required property var theme
    required property var entry

    property bool selected: false

    signal activated()
    signal pinRequested()
    signal deleteRequested()

    implicitHeight: content.implicitHeight + 24

    radius: 10

    color: selected || mouse.containsMouse
           ? theme.elevated
           : theme.cardBackground

    border.width: 1

    border.color: selected
                  ? theme.accent
                  : theme.cardBorder

    clip: true

    function relativeTime(timestamp) {
        const seconds = Math.max(
            0,
            Math.floor(Date.now() / 1000 - timestamp)
        )

        if (seconds < 60)
            return "Just now"

        if (seconds < 3600)
            return Math.floor(seconds / 60) + "m ago"

        if (seconds < 86400)
            return Math.floor(seconds / 3600) + "h ago"

        return Math.floor(seconds / 86400) + "d ago"
    }

    MouseArea {
        id: mouse

        anchors.fill: parent

        hoverEnabled: true

        cursorShape: Qt.PointingHandCursor

        onClicked: root.activated()
    }

    ColumnLayout {
        id: content

        anchors {
            top: parent.top
            left: parent.left
            right: parent.right
            margins: 12
        }

        spacing: 6

        RowLayout {
            Layout.fillWidth: true

            spacing: 5

            Text {
                text: root.entry.category || "Text"

                color: root.theme.muted

                font.family: root.theme.fontFamily
                font.pixelSize: 10
                font.weight: Font.Medium
            }

            Item {
                Layout.fillWidth: true
            }

            Text {
                text: root.relativeTime(root.entry.updated)

                color: root.theme.muted

                font.pixelSize: 10
            }

            IconButton {
                theme: root.theme

                symbol: "pin"

                selected: root.entry.pinned

                tint: root.entry.pinned
                      ? root.theme.accent
                      : root.theme.muted

                onClicked: root.pinRequested()
            }

            IconButton {
                theme: root.theme

                symbol: "trash"

                tint: root.theme.muted

                onClicked: root.deleteRequested()
            }
        }

        Text {
            Layout.fillWidth: true

            text: root.entry.preview || ""

            textFormat: Text.PlainText

            color: root.theme.foreground

            font.family: root.theme.fontFamily
            font.pixelSize: 13

            wrapMode: Text.WrapAnywhere

            maximumLineCount: 4

            elide: Text.ElideRight
        }
    }

    Behavior on color {
        ColorAnimation {
            duration: root.theme.animationFast
        }
    }
}