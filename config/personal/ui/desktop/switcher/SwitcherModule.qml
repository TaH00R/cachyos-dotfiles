import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Hyprland

Scope {
    id: root

    Theme {
        id: colors
    }

    property bool opened: false
    property bool commitPending: false

    property var history: []
    property var windows: []

    property var pendingWindow: null

    property int selectedIndex: 0

    readonly property var currentWindow:
        ToplevelManager.activeToplevel

    onCurrentWindowChanged: {
        if (!currentWindow || opened)
            return

        history = [
            currentWindow,
            ...history.filter(
                item => item && item !== currentWindow
            )
        ]
    }

    function collectWindows() {
        const available =
            ToplevelManager.toplevels.values

        const result = []

        if (currentWindow
            && available.includes(currentWindow)) {
            result.push(currentWindow)
        }

        for (const item of history) {
            if (item
                && available.includes(item)
                && !result.includes(item)) {
                result.push(item)
            }
        }

        for (const item of available) {
            if (item && !result.includes(item))
                result.push(item)
        }

        return result
    }

    function openSwitcher(direction) {
        if (commitPending)
            return

        windows = collectWindows()

        if (windows.length < 2) {
            windows = []
            return
        }

        selectedIndex = direction > 0
                        ? 1
                        : windows.length - 1

        viewport.contentY = 0

        opened = true

        keyboardSurface.forceActiveFocus()

        reveal.restart()
    }

    function cycle(direction) {
        if (commitPending)
            return

        if (!opened) {
            openSwitcher(direction)
            return
        }

        if (windows.length === 0)
            return

        selectedIndex = (
            selectedIndex
            + direction
            + windows.length
        ) % windows.length

        ensureSelectionVisible()
    }

    function ensureSelectionVisible() {
        if (!opened)
            return

        const row = Math.floor(
            selectedIndex / panel.columns
        )

        const rowHeight =
            colors.cardHeight + colors.cardSpacing

        const top = row * rowHeight
        const bottom = top + colors.cardHeight

        if (top < viewport.contentY) {
            viewport.contentY = top
        } else if (
            bottom > viewport.contentY
                     + viewport.height
        ) {
            viewport.contentY = Math.max(
                0,
                bottom - viewport.height
            )
        }
    }

    function commit() {
        if (!opened || commitPending)
            return

        const target = windows[selectedIndex]

        if (!target) {
            cancel()
            return
        }

        pendingWindow = target
        commitPending = true

        opened = false

        activationTimer.restart()
    }

    function cancel() {
        if (commitPending)
            return

        opened = false

        windows = []
        selectedIndex = 0
        pendingWindow = null
    }

    Timer {
        id: activationTimer

        interval: 60
        repeat: false

        onTriggered: {
            const target = root.pendingWindow

            root.pendingWindow = null
            root.windows = []
            root.selectedIndex = 0
            root.commitPending = false

            if (!target)
                return

            const available =
                ToplevelManager.toplevels.values

            if (!available.includes(target))
                return

            if (target.minimized)
                target.minimized = false

            target.activate()

            root.history = [
                target,
                ...root.history.filter(
                    item => item && item !== target
                )
            ]
        }
    }

    IpcHandler {
        target: "switcher"

        function next(): void {
            root.cycle(1)
        }

        function previous(): void {
            root.cycle(-1)
        }

        function commit(): void {
            root.commit()
        }

        function cancel(): void {
            root.cancel()
        }

        function status(): string {
            return JSON.stringify({
                opened: root.opened,
                commitPending: root.commitPending,
                selectedIndex: root.selectedIndex,
                availableWindows:
                    ToplevelManager.toplevels.values.length,
                historyLength: root.history.length,
                keyboardFocus:
                    keyboardSurface.activeFocus
            })
        }
    }

    PanelWindow {
        id: overlay

        visible: root.opened

        anchors {
            top: true
            bottom: true
            left: true
            right: true
        }

        exclusionMode: ExclusionMode.Ignore

        color: "transparent"

        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.namespace: "personal-switcher"

        WlrLayershell.keyboardFocus: root.opened
            ? WlrKeyboardFocus.Exclusive
            : WlrKeyboardFocus.None

        onVisibleChanged: {
            if (visible)
                keyboardSurface.forceActiveFocus()
        }

        Item {
            id: keyboardSurface

            anchors.fill: parent

            focus: true

            Keys.onPressed: event => {
                switch (event.key) {
                case Qt.Key_Tab:
                    root.cycle(
                        event.modifiers & Qt.ShiftModifier
                        ? -1
                        : 1
                    )

                    event.accepted = true
                    break

                case Qt.Key_Backtab:
                    root.cycle(-1)

                    event.accepted = true
                    break

                case Qt.Key_Right:
                    root.cycle(1)

                    event.accepted = true
                    break

                case Qt.Key_Left:
                    root.cycle(-1)

                    event.accepted = true
                    break

                case Qt.Key_Down:
                    root.cycle(panel.columns)

                    event.accepted = true
                    break

                case Qt.Key_Up:
                    root.cycle(-panel.columns)

                    event.accepted = true
                    break

                case Qt.Key_Return:
                case Qt.Key_Enter:
                    root.commit()

                    event.accepted = true
                    break

                case Qt.Key_Escape:
                    root.cancel()

                    event.accepted = true
                    break
                }
            }

            Keys.onReleased: event => {
                if (event.key === Qt.Key_Alt
                    || event.key === Qt.Key_AltGr) {
                    root.commit()

                    event.accepted = true
                }
            }

            Rectangle {
                anchors.fill: parent

                color: colors.overlay

                MouseArea {
                    anchors.fill: parent

                    onClicked: root.cancel()
                }
            }

            Rectangle {
                id: panel

                readonly property int columns:
                    Math.max(
                        1,
                        Math.min(
                            4,
                            Math.floor(
                                (
                                    overlay.width - 56
                                ) / (
                                    colors.cardWidth
                                    + colors.cardSpacing
                                )
                            ),
                            root.windows.length
                        )
                    )

                anchors.centerIn: parent

                width: Math.min(
                    overlay.width - 32,
                    columns * colors.cardWidth
                    + (columns - 1) * colors.cardSpacing
                    + colors.panelPadding * 2
                )

                height: Math.min(
    overlay.height - 48,
    cards.height + 58
)

                radius: colors.panelRadius

                color: colors.background

                border.width: 1
                border.color: colors.divider

                clip: true

                MouseArea {
                    anchors.fill: parent

                    onClicked: {}
                }

                Text {
                    anchors {
                        top: parent.top
                        left: parent.left

                        topMargin: 15
                        leftMargin: 16
                    }

                    text: "Switch applications"

                    color: colors.foreground

                    font.family: colors.fontFamily
                    font.pixelSize: 13
                    font.weight: Font.DemiBold
                }

                Rectangle {
                    anchors {
                        top: parent.top
                        right: parent.right

                        topMargin: 12
                        rightMargin: 14
                    }

                    width: counter.implicitWidth + 16
                    height: 24

                    radius: 7

                    color: colors.mantle

                    Text {
                        id: counter

                        anchors.centerIn: parent

                        text: (
                            root.selectedIndex + 1
                        ) + " / " + root.windows.length

                        color: colors.muted

                        font.family: colors.fontFamily
                        font.pixelSize: 10
                        font.weight: Font.Medium
                    }
                }

                Flickable {
                    id: viewport

                    anchors {
                        top: parent.top
                        bottom: parent.bottom
                        left: parent.left
                        right: parent.right

                        topMargin: 44
                        bottomMargin: 14

                        leftMargin: colors.panelPadding
                        rightMargin: colors.panelPadding
                    }

                    contentWidth: width
                    contentHeight: cards.height

                    interactive: contentHeight > height

                    clip: true

                    boundsBehavior:
                        Flickable.StopAtBounds

                    Grid {
                        id: cards

                        anchors.horizontalCenter:
                            parent.horizontalCenter

                        columns: panel.columns

                        rowSpacing: colors.cardSpacing
                        columnSpacing: colors.cardSpacing

                        Repeater {
                            model: root.opened
                                   ? root.windows
                                   : []

                            delegate: WindowCard {
                                required property int index
                                required property var modelData

                                palette: colors

                                toplevel: modelData

                                selected:
                                    index === root.selectedIndex

                                onChosen: {
                                    root.selectedIndex = index
                                    root.commit()
                                }
                            }
                        }
                    }

                    Behavior on contentY {
                        NumberAnimation {
                            duration: colors.animationNormal

                            easing.type: Easing.OutCubic
                        }
                    }

                    WheelHandler {
                        target: null

                        acceptedDevices: PointerDevice.Mouse
                                         | PointerDevice.TouchPad

                        onWheel: event => {
                            const delta =
                                event.pixelDelta.y
                                || event.angleDelta.y

                            if (delta === 0)
                                return

                            event.accepted = true

                            if (wheelCooldown.running)
                                return

                            root.cycle(
                                delta < 0 ? 1 : -1
                            )

                            wheelCooldown.restart()
                        }
                    }
                }

            }
        }

        Timer {
            id: wheelCooldown

            interval: 150
            repeat: false
        }

        ParallelAnimation {
            id: reveal

            NumberAnimation {
                target: panel

                property: "opacity"

                from: 0
                to: 1

                duration: 100

                easing.type: Easing.OutCubic
            }

            NumberAnimation {
                target: panel

                property: "scale"

                from: 0.97
                to: 1

                duration: 150

                easing.type: Easing.OutCubic
            }
        }
    }
}