import QtQuick
import QtQuick.Layouts
import Quickshell
import "../components"

PopupWindow {
    id: root

    required property var theme

    property Item targetItem: null
    property string heading: ""
    property string category: ""
    property Component body
    property int popupWidth: 340

    anchor.item: targetItem
    anchor.edges: Edges.Right | Edges.Top
    anchor.gravity: Edges.Right | Edges.Bottom

    implicitWidth: popupWidth

    implicitHeight: Math.min(
        popupContent.implicitHeight + 32,
        640
    )

    visible: false
    grabFocus: true

    color: "transparent"

    function showAt(item, title, section, component, size) {
        if (visible && targetItem === item && body === component) {
            visible = false
            return
        }

        visible = false

        targetItem = item
        heading = title
        category = section
        body = component
        popupWidth = size || 340

        visible = true
        entrance.restart()
    }

    onVisibleChanged: {
        if (visible)
            surface.forceActiveFocus()
    }

    Rectangle {
        id: surface

        anchors.fill: parent

        focus: true

        Keys.onEscapePressed: root.visible = false

        radius: root.theme.popupRadius
        color: root.theme.background

        border.width: 1
        border.color: root.theme.divider

        clip: true

        ColumnLayout {
            id: popupContent

            anchors.fill: parent
            anchors.margins: root.theme.popupPadding

            spacing: 12

            RowLayout {
                Layout.fillWidth: true

                ColumnLayout {
                    Layout.fillWidth: true

                    spacing: 4

                    Text {
                        text: root.category

                        color: root.theme.muted

                        font.pixelSize: 9
                        font.letterSpacing: 1.6
                    }

                    Text {
                        text: root.heading

                        color: root.theme.foreground

                        font.pixelSize: 21
                        font.weight: Font.DemiBold
                    }
                }

                Rectangle {
                    Layout.preferredWidth: 26
                    Layout.preferredHeight: 26

                    radius: 8

                    color: closeMouse.containsMouse
                           ? root.theme.hover
                           : "transparent"

                    Glyph {
                        anchors.centerIn: parent

                        theme: root.theme
                        name: "close"
                        tint: root.theme.muted
                    }

                    MouseArea {
                        id: closeMouse

                        anchors.fill: parent

                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor

                        onClicked: root.visible = false
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 1

                color: root.theme.divider
            }

            Flickable {
                id: bodyArea

                Layout.fillWidth: true

                Layout.preferredHeight: Math.min(
                    loader.item?.implicitHeight ?? 0,
                    520
                )

                contentWidth: width
                contentHeight: loader.item?.implicitHeight ?? 0

                clip: true

                boundsBehavior: Flickable.StopAtBounds

                Loader {
                    id: loader

                    width: bodyArea.width

                    sourceComponent: root.body
                    active: root.visible
                }
            }
        }
    }

    NumberAnimation {
        id: entrance

        target: surface
        property: "opacity"

        from: 0
        to: 1

        duration: root.theme.animationNormal
        easing.type: Easing.OutCubic
    }
}