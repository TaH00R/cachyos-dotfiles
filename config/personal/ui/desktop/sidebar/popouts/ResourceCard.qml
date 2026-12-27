import QtQuick
import QtQuick.Layouts
import "../../shared" as AdaptiveColors

Rectangle {
    id: root

    required property var theme

    property string heading: ""
    property string value: "—"
    property string detail: ""
    property string unit: ""

    property color accentColor: theme.accent

    property var samples: []
    property real usage: -1

    property bool showGraph: true

    signal clicked()

    implicitWidth: 170
    implicitHeight: content.implicitHeight + 24

    radius: 10

    color: mouse.containsMouse
           ? theme.hover
           : AdaptiveColors.AdaptiveTheme.cardBackground

    border.width: 1
    border.color: AdaptiveColors.AdaptiveTheme.cardBorder

    ColumnLayout {
        id: content

        anchors {
            top: parent.top
            left: parent.left
            right: parent.right

            margins: 12
        }

        spacing: 7

        RowLayout {
            Layout.fillWidth: true

            Rectangle {
                Layout.preferredWidth: 6
                Layout.preferredHeight: 6

                radius: 3

                color: root.accentColor
            }

            Text {
                Layout.fillWidth: true

                text: root.heading

                color: root.theme.muted

                font.family: root.theme.fontFamily
                font.pixelSize: 11
                font.weight: Font.Medium

                elide: Text.ElideRight
            }
        }

        RowLayout {
            Layout.fillWidth: true

            spacing: 4

            Text {
                text: root.value

                color: root.theme.foreground

                font.family: root.theme.fontFamily
                font.pixelSize: 24
                font.weight: Font.DemiBold
            }

            Text {
                Layout.alignment: Qt.AlignBottom
                Layout.bottomMargin: 3

                text: root.unit

                color: root.theme.muted

                font.family: root.theme.fontFamily
                font.pixelSize: 11
            }
        }

        Sparkline {
            Layout.fillWidth: true
            Layout.preferredHeight: 38

            visible: root.showGraph

            samples: root.samples

            lineColor: root.accentColor
            gridColor: root.theme.divider
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 4

            visible: root.usage >= 0

            radius: 2
            color: root.theme.divider

            Rectangle {
                width: parent.width * Math.max(
                    0,
                    Math.min(
                        1,
                        root.usage / 100
                    )
                )

                height: parent.height

                radius: 2

                color: root.accentColor

                Behavior on width {
                    NumberAnimation {
                        duration: 250
                        easing.type: Easing.OutCubic
                    }
                }
            }
        }

        Text {
            Layout.fillWidth: true

            text: root.detail

            color: root.theme.secondary

            font.family: root.theme.fontFamily
            font.pixelSize: 10

            wrapMode: Text.Wrap
            maximumLineCount: 3
            elide: Text.ElideRight
        }
    }

    MouseArea {
        id: mouse

        anchors.fill: parent

        hoverEnabled: true

        cursorShape: Qt.PointingHandCursor

        onClicked: root.clicked()
    }

    Behavior on color {
        ColorAnimation {
            duration: root.theme.animationFast
        }
    }
}