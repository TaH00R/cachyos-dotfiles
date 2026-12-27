import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Services.SystemTray

Rectangle {
    id: root

    required property var theme
    required property var panelWindow

    property bool expanded: false
    property real maxHeight: 240

    property int itemSize: 26
    property int iconSize: 15
    property int padding: 3
    property int spacing: 3

    readonly property int trayCount:
        SystemTray.items.values.length

    readonly property int collapsedHeight:
        itemSize + padding * 2

    readonly property int rowHeight:
        itemSize + spacing

    readonly property int visibleRows: Math.max(
        0,
        Math.min(
            Math.max(1, trayCount),
            Math.floor(
                (maxHeight - collapsedHeight) / rowHeight
            )
        )
    )

    implicitWidth: theme.capsuleWidth

    implicitHeight: collapsedHeight
                    + (expanded
                       ? visibleRows * rowHeight
                       : 0)

    radius: width / 2
    color: theme.surface

    clip: true

    onExpandedChanged: {
        if (!expanded) {
            trayMenu.visible = false
            trayView.positionViewAtBeginning()
        }
    }

    TrayMenu {
        id: trayMenu
        theme: root.theme
    }

    // The app's open window, matched by name ("spotify-client" is Spotify).
    function windowFor(item) {
        const names = [item.id, item.title]
            .map(name => String(name || "").toLowerCase().split(/[^a-z0-9]/)[0])
            .filter(name => name.length > 2)

        return Hyprland.toplevels.values.find(window =>
            names.includes(
                String(window.lastIpcObject?.class
                       || window.wayland?.appId
                       || "").toLowerCase()
            )
        ) || null
    }

    Behavior on implicitHeight {
        NumberAnimation {
            duration: root.theme.animationSlow
            easing.type: Easing.OutCubic
        }
    }

    Rectangle {
        id: toggle

        anchors.horizontalCenter: parent.horizontalCenter

        y: root.padding

        width: root.itemSize
        height: root.itemSize

        radius: width / 2

        color: toggleMouse.pressed
               ? root.theme.hover
               : toggleMouse.containsMouse
                 ? root.theme.hover
                 : "transparent"

        Glyph {
            anchors.centerIn: parent

            theme: root.theme
            name: "chevron"

            width: 14
            height: 14

            rotation: root.expanded ? 180 : 0

            Behavior on rotation {
                NumberAnimation {
                    duration: root.theme.animationNormal
                    easing.type: Easing.OutCubic
                }
            }
        }

        MouseArea {
            id: toggleMouse

            anchors.fill: parent

            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor

            acceptedButtons: Qt.LeftButton | Qt.RightButton

            onClicked: root.expanded = !root.expanded
        }

        Behavior on color {
            ColorAnimation {
                duration: root.theme.animationFast
            }
        }
    }

    Text {
        anchors.horizontalCenter: parent.horizontalCenter

        y: toggle.y + toggle.height + root.spacing

        width: root.itemSize
        height: root.itemSize

        visible: root.expanded
                 && root.trayCount === 0
                 && root.visibleRows > 0

        text: "—"
        color: root.theme.muted

        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter

        font.pixelSize: 12
    }

    ListView {
        id: trayView

        anchors {
            top: toggle.bottom
            bottom: parent.bottom

            horizontalCenter: parent.horizontalCenter

            topMargin: root.spacing
            bottomMargin: root.padding
        }

        width: root.itemSize

        model: SystemTray.items

        spacing: root.spacing

        clip: true

        visible: root.expanded && root.trayCount > 0

        interactive: contentHeight > height

        orientation: ListView.Vertical

        boundsBehavior: Flickable.StopAtBounds

        snapMode: ListView.SnapToItem

        maximumFlickVelocity: 800
        flickDeceleration: 1800

        opacity: root.expanded ? 1 : 0

        Behavior on opacity {
            NumberAnimation {
                duration: root.theme.animationNormal
            }
        }

        WheelHandler {
            target: null

            acceptedDevices: PointerDevice.Mouse
                             | PointerDevice.TouchPad

            acceptedModifiers: Qt.NoModifier

            onWheel: event => {
                if (!trayView.interactive)
                    return

                const delta = event.pixelDelta.y !== 0
                              ? event.pixelDelta.y
                              : event.angleDelta.y
                                / 120 * root.rowHeight

                if (delta === 0)
                    return

                scrollAnimation.stop()

                scrollAnimation.from = trayView.contentY

                scrollAnimation.to = Math.max(
                    0,
                    Math.min(
                        Math.max(
                            0,
                            trayView.contentHeight
                            - trayView.height
                        ),
                        trayView.contentY - delta
                    )
                )

                scrollAnimation.restart()

                event.accepted = true
            }
        }

        NumberAnimation {
            id: scrollAnimation

            target: trayView
            property: "contentY"

            duration: 110
            easing.type: Easing.OutCubic

            onFinished: {
                snapTimer.restart()
            }
        }

        Timer {
            id: snapTimer

            interval: 120
            repeat: false

            onTriggered: {
                if (!trayView.moving) {
                    const row = Math.round(
                        trayView.contentY / root.rowHeight
                    )

                    trayView.positionViewAtIndex(
                        row,
                        ListView.Beginning
                    )
                }
            }
        }

        delegate: Rectangle {
            id: trayItem

            required property SystemTrayItem modelData

            width: root.itemSize
            height: root.itemSize

            radius: width / 2

            color: itemMouse.pressed
                   ? root.theme.hover
                   : itemMouse.containsMouse
                     ? root.theme.hover
                     : "transparent"

            Image {
                anchors.centerIn: parent

                width: root.iconSize
                height: root.iconSize

                source: trayItem.modelData?.icon || ""

                fillMode: Image.PreserveAspectFit

                smooth: true
                mipmap: true
            }

            // Shows the app's window if it has one. Without a window, some
            // apps only offer their menu, so those get the menu instead.
            function openApp() {
                const window = root.windowFor(modelData)

                if (window) {
                    trayMenu.visible = false

                    Quickshell.execDetached([
                        "hyprctl",
                        "dispatch",
                        "hl.dsp.focus({ window = \"address:0x"
                            + window.address.replace(/^0x/, "")
                            + "\" })"
                    ])
                    return
                }

                if (modelData.onlyMenu
                    || ["nm-applet", "steam"].includes(modelData.id)) {
                    openMenu()
                    return
                }

                trayMenu.visible = false
                modelData.activate()
            }

            function openMenu() {
                if (!modelData.hasMenu)
                    return

                trayMenu.showAt(trayItem, modelData.menu)
            }

            MouseArea {
                id: itemMouse

                anchors.fill: parent

                hoverEnabled: true

                cursorShape: Qt.PointingHandCursor

                acceptedButtons: Qt.LeftButton
                                 | Qt.RightButton
                                 | Qt.MiddleButton

                onClicked: event => {
                    if (event.button === Qt.RightButton) {
                        trayItem.openMenu()
                    } else if (
                        event.button === Qt.MiddleButton
                    ) {
                        trayItem.modelData.secondaryActivate()
                    } else {
                        trayItem.openApp()
                    }
                }
            }

            WheelHandler {
                target: null

                acceptedDevices: PointerDevice.Mouse
                                 | PointerDevice.TouchPad

                acceptedModifiers: Qt.ShiftModifier

                onWheel: event => {
                    const horizontal =
                        Math.abs(event.angleDelta.x)
                        > Math.abs(event.angleDelta.y)

                    const delta = horizontal
                                  ? event.angleDelta.x
                                  : event.angleDelta.y

                    if (delta !== 0) {
                        trayItem.modelData.scroll(
                            delta,
                            horizontal
                        )
                    }

                    event.accepted = true
                }
            }

            Behavior on color {
                ColorAnimation {
                    duration: root.theme.animationFast
                }
            }
        }
    }
}