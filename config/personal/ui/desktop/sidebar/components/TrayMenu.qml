import QtQuick
import Quickshell

// A tray app's own menu, drawn in the shell's style.
PopupWindow {
    id: root

    required property var theme

    property Item targetItem: null

    // Submenus open in place: the last entry is the one being shown.
    property var trail: []

    readonly property var current:
        trail.length ? trail[trail.length - 1] : null

    anchor.item: targetItem
    anchor.edges: Edges.Right | Edges.Top
    anchor.gravity: Edges.Right | Edges.Bottom
    anchor.adjustment: PopupAdjustment.SlideY
    anchor.margins.left: 8

    implicitWidth: 220
    implicitHeight: Math.min(rows.implicitHeight + 12, 520)

    visible: false
    grabFocus: true
    color: "transparent"

    function showAt(item, menu) {
        if (visible && targetItem === item) {
            visible = false
            return
        }

        visible = false
        targetItem = item
        trail = [menu]
        visible = true
        surface.forceActiveFocus()
        entrance.restart()
    }

    onVisibleChanged: {
        if (!visible)
            trail = []
    }

    QsMenuOpener {
        id: opener

        menu: root.current
    }

    Rectangle {
        id: surface

        anchors.fill: parent

        focus: true
        Keys.onEscapePressed: root.visible = false

        radius: 12
        color: root.theme.background

        border.width: 1
        border.color: root.theme.divider

        Flickable {
            anchors.fill: parent
            anchors.margins: 6

            contentHeight: rows.implicitHeight
            clip: true
            interactive: contentHeight > height
            boundsBehavior: Flickable.StopAtBounds

            Column {
                id: rows

                width: parent.width

                MenuRow {
                    visible: root.trail.length > 1
                    label: "‹  Back"
                    muted: true

                    onPicked: root.trail = root.trail.slice(0, -1)
                }

                Repeater {
                    model: opener.children

                    delegate: Loader {
                        id: slot

                        required property var modelData

                        width: rows.width

                        sourceComponent: modelData.isSeparator
                                         ? separator
                                         : row

                        Component {
                            id: separator

                            Item {
                                implicitHeight: 9

                                Rectangle {
                                    anchors.verticalCenter: parent.verticalCenter
                                    x: 8
                                    width: parent.width - 16
                                    height: 1
                                    color: root.theme.divider
                                }
                            }
                        }

                        Component {
                            id: row

                            MenuRow {
                                label: slot.modelData.text.replace(/_(?=\S)/g, "")
                                enabled: slot.modelData.enabled
                                picture: slot.modelData.icon

                                mark: slot.modelData.hasChildren
                                      ? "›"
                                      : slot.modelData.checkState !== Qt.Unchecked
                                        ? "✓"
                                        : ""

                                onPicked: {
                                    if (slot.modelData.hasChildren) {
                                        root.trail = [
                                            ...root.trail,
                                            slot.modelData
                                        ]
                                        return
                                    }

                                    slot.modelData.triggered()
                                    root.visible = false
                                }
                            }
                        }
                    }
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

        duration: root.theme.animationFast
        easing.type: Easing.OutCubic
    }

    component MenuRow: Rectangle {
        id: item

        property string label: ""
        property string picture: ""
        property string mark: ""
        property bool muted: false

        signal picked()

        width: rows.width
        implicitHeight: 30

        radius: 7
        opacity: enabled ? 1 : 0.45

        color: rowMouse.containsMouse
               ? root.theme.hover
               : "transparent"

        Image {
            id: rowIcon

            anchors.verticalCenter: parent.verticalCenter
            x: 9

            width: 15
            height: 15

            visible: item.picture.length > 0
            source: item.picture
            sourceSize.width: 32
            sourceSize.height: 32
            fillMode: Image.PreserveAspectFit
        }

        Text {
            anchors {
                left: rowIcon.visible ? rowIcon.right : parent.left
                right: markText.left
                verticalCenter: parent.verticalCenter

                leftMargin: 9
                rightMargin: 6
            }

            text: item.label
            textFormat: Text.PlainText

            color: item.muted
                   ? root.theme.muted
                   : root.theme.foreground

            font.family: root.theme.fontFamily
            font.pixelSize: 12
            elide: Text.ElideRight
        }

        Text {
            id: markText

            anchors {
                right: parent.right
                rightMargin: 10
                verticalCenter: parent.verticalCenter
            }

            text: item.mark
            color: root.theme.accent
            font.pixelSize: 12
        }

        MouseArea {
            id: rowMouse

            anchors.fill: parent

            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor

            onClicked: item.picked()
        }
    }
}
