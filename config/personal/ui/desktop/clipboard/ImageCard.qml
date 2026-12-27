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

    radius: 10

    color: selected || mouse.containsMouse
           ? theme.elevated
           : theme.cardBackground

    border.width: 1

    border.color: selected
                  ? theme.accent
                  : theme.cardBorder

    clip: true

    function formatSize(bytes) {
        if (bytes >= 1048576)
            return (bytes / 1048576).toFixed(1) + " MiB"

        return (bytes / 1024).toFixed(1) + " KiB"
    }

    MouseArea {
        id: mouse

        anchors.fill: parent

        hoverEnabled: true

        cursorShape: Qt.PointingHandCursor

        onClicked: root.activated()
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 9

        spacing: 6

        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true

            radius: 7

            color: root.theme.mantle

            clip: true

            Image {
                id: thumbnail

                anchors.fill: parent
                anchors.margins: 3

                source: root.entry.thumbnail || ""

                fillMode: Image.PreserveAspectFit

                asynchronous: true
                cache: false

                smooth: true
            }

            Text {
                anchors.centerIn: parent

                visible: thumbnail.status === Image.Error

                text: "Preview unavailable"

                color: root.theme.muted

                font.pixelSize: 10
            }
        }

        RowLayout {
            Layout.fillWidth: true

            spacing: 2

            Text {
                Layout.fillWidth: true

                text: root.entry.width
                      + " × "
                      + root.entry.height

                color: root.theme.foreground

                font.pixelSize: 11

                elide: Text.ElideRight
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

            text: (root.entry.mime || "image")
                  .split("/")
                  .pop()
                  .toUpperCase()
                  + " · "
                  + root.formatSize(root.entry.size)

            color: root.theme.muted

            font.pixelSize: 10
        }
    }

    Behavior on color {
        ColorAnimation {
            duration: root.theme.animationFast
        }
    }
}