//@ pragma AppId personal-overlay

import QtQuick
import Quickshell
import Quickshell.Wayland
import "shared" as Shared

// Drawn over the whole screen for a moment: the zone picker and designer, the
// ruler, and the pointer finder. scripts/overlay starts it; it quits when done.
ShellRoot {
    id: root

    readonly property string mode: Quickshell.env("OVERLAY_MODE") || "ruler"
    readonly property var info: JSON.parse(Quickshell.env("OVERLAY_DATA") || "{}")
    readonly property var theme: Shared.AdaptiveTheme
    readonly property string helper: Quickshell.env("HOME") + "/.config/personal/tools/deskctl.py"

    function finish(args) {
        if (args)
            Quickshell.execDetached([helper, ...args])
        Qt.quit()
    }

    Variants {
        model: Quickshell.screens.filter(s => !root.info.screen || s.name === root.info.screen)

        PanelWindow {
            id: window

            required property var modelData

            screen: modelData
            color: "transparent"
            anchors { top: true; bottom: true; left: true; right: true }
            exclusionMode: ExclusionMode.Ignore
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.namespace: "personal-overlay"
            WlrLayershell.keyboardFocus: root.mode === "locate" ? WlrKeyboardFocus.None : WlrKeyboardFocus.Exclusive
            mask: root.mode === "locate" ? nothing : null

            Region { id: nothing }

            Loader {
                anchors.fill: parent
                focus: true
                sourceComponent: ({ zones: picker, design: designer, ruler: ruler, locate: finder, pictures: pictures })[root.mode] ?? null
            }

            // Click a zone or press its number to put the window there.
            Component {
                id: picker

                Rectangle {
                    focus: true
                    color: Qt.alpha(root.theme.crust, 0.35)
                    Keys.onPressed: event => {
                        const n = event.key - Qt.Key_0
                        if (event.key === Qt.Key_Escape)
                            root.finish()
                        else if (event.key === Qt.Key_A)
                            root.finish(["arrange"])
                        else if (n >= 1 && n <= Math.min(9, root.info.zones.length))
                            root.finish(["place", root.info.address, String(n)])
                    }

                    MouseArea { anchors.fill: parent; onClicked: root.finish() }

                    Item {
                        x: root.info.area[0]; y: root.info.area[1]
                        width: root.info.area[2]; height: root.info.area[3]

                        Repeater {
                            model: root.info.zones

                            Rectangle {
                                required property var modelData
                                required property int index

                                x: modelData[0] * parent.width + 5
                                y: modelData[1] * parent.height + 5
                                width: modelData[2] * parent.width - 10
                                height: modelData[3] * parent.height - 10
                                color: Qt.alpha(area.containsMouse ? root.theme.accent : root.theme.surface, area.containsMouse ? 0.45 : 0.75)
                                border { width: 2; color: root.theme.accent }

                                Label {
                                    anchors.centerIn: parent
                                    text: parent.index + 1
                                    font.pixelSize: 56
                                }

                                MouseArea {
                                    id: area
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    onClicked: root.finish(["place", root.info.address, String(parent.index + 1)])
                                }
                            }
                        }
                    }

                    Hint { text: "Where should “" + root.info.title.slice(0, 40) + "” go?   1-9 or click: put it there   A: arrange all windows   Esc: cancel" }
                }
            }

            // Drag on empty space to add a zone, inside one to move it, at its
            // bottom right corner to resize it. Right click removes it.
            Component {
                id: designer

                Rectangle {
                    id: board

                    property var zones: root.info.zones.map(z => z.slice())
                    // Lines every 1/24 of the screen: halves, thirds and quarters all fit.
                    readonly property int steps: 24
                    property var held: null

                    function snap(v) { return Math.round(v * steps) / steps }
                    function clamp(v, low, high) { return Math.max(low, Math.min(high, v)) }

                    function change(index, zone) {
                        const next = zones.slice()
                        next[index] = zone
                        zones = next
                    }

                    focus: true
                    color: Qt.alpha(root.theme.crust, 0.6)
                    Keys.onEscapePressed: root.finish()
                    Keys.onReturnPressed: save()
                    Keys.onEnterPressed: save()
                    Keys.onDeletePressed: zones = []

                    function save() {
                        if (zones.length)
                            root.finish(["save-zones", root.info.name, JSON.stringify(zones)])
                    }

                    Item {
                        id: field
                        x: root.info.area[0]; y: root.info.area[1]
                        width: root.info.area[2]; height: root.info.area[3]

                        Repeater {
                            model: board.steps + 1
                            Rectangle {
                                required property int index
                                x: index / board.steps * field.width
                                width: 1; height: field.height
                                color: Qt.alpha(root.theme.foreground, index % 6 ? 0.06 : 0.18)
                            }
                        }
                        Repeater {
                            model: board.steps + 1
                            Rectangle {
                                required property int index
                                y: index / board.steps * field.height
                                height: 1; width: field.width
                                color: Qt.alpha(root.theme.foreground, index % 6 ? 0.06 : 0.18)
                            }
                        }

                        Repeater {
                            model: board.zones.length

                            Rectangle {
                                required property int index
                                readonly property var zone: board.zones[index] ?? [0, 0, 0, 0]

                                x: zone[0] * field.width + 3
                                y: zone[1] * field.height + 3
                                width: Math.max(0, zone[2] * field.width - 6)
                                height: Math.max(0, zone[3] * field.height - 6)
                                color: Qt.alpha(root.theme.accent, 0.25)
                                border { width: 2; color: root.theme.accent }

                                Label { anchors.centerIn: parent; text: parent.index + 1; font.pixelSize: 40 }

                                Rectangle {
                                    anchors { right: parent.right; bottom: parent.bottom }
                                    width: 16; height: 16
                                    color: root.theme.accent
                                }
                            }
                        }

                        MouseArea {
                            anchors.fill: parent
                            acceptedButtons: Qt.LeftButton | Qt.RightButton

                            function under(x, y) {
                                for (let i = board.zones.length - 1; i >= 0; i--) {
                                    const z = board.zones[i]
                                    if (x >= z[0] && x <= z[0] + z[2] && y >= z[1] && y <= z[1] + z[3])
                                        return i
                                }
                                return -1
                            }

                            onPressed: mouse => {
                                const x = mouse.x / width, y = mouse.y / height
                                const index = under(x, y)

                                if (mouse.button === Qt.RightButton) {
                                    if (index >= 0)
                                        board.zones = board.zones.filter((_, i) => i !== index)
                                    return
                                }
                                if (index < 0) {
                                    if (board.zones.length >= 20)
                                        return
                                    board.held = { kind: "new", index: board.zones.length, x: board.snap(x), y: board.snap(y) }
                                    return
                                }
                                const z = board.zones[index]
                                const corner = (z[0] + z[2] - x) * width < 24 && (z[1] + z[3] - y) * height < 24
                                board.held = { kind: corner ? "size" : "move", index: index, x: x, y: y, zone: z.slice() }
                            }

                            onPositionChanged: mouse => {
                                const h = board.held
                                if (!h)
                                    return
                                const x = board.clamp(mouse.x / width, 0, 1), y = board.clamp(mouse.y / height, 0, 1)
                                const least = 1 / board.steps

                                if (h.kind === "new") {
                                    const a = board.snap(x), b = board.snap(y)
                                    const w = Math.abs(a - h.x), t = Math.abs(b - h.y)
                                    if (w > 0 && t > 0)
                                        board.change(h.index, [Math.min(a, h.x), Math.min(b, h.y), w, t])
                                } else if (h.kind === "size") {
                                    const z = h.zone
                                    board.change(h.index, [z[0], z[1], Math.max(least, board.snap(x) - z[0]), Math.max(least, board.snap(y) - z[1])])
                                } else {
                                    const z = h.zone
                                    board.change(h.index, [
                                        board.clamp(board.snap(z[0] + x - h.x), 0, 1 - z[2]),
                                        board.clamp(board.snap(z[1] + y - h.y), 0, 1 - z[3]), z[2], z[3]])
                                }
                            }

                            onReleased: board.held = null
                        }
                    }

                    Hint { text: "Drag: add or move a zone   Corner: resize   Right click: remove   Delete: clear all   Enter: save   Esc: cancel" }
                }
            }

            Component {
                id: ruler

                Item {
                    id: measure

                    property point from: Qt.point(0, 0)
                    property bool held: false
                    property bool done: false
                    property rect box: Qt.rect(0, 0, 0, 0)
                    readonly property real ratio: window.modelData.devicePixelRatio

                    focus: true
                    Keys.onEscapePressed: root.finish()

                    Rectangle { anchors.fill: parent; color: Qt.alpha(root.theme.crust, 0.12) }

                    // Lines through the pointer, for lining things up.
                    Rectangle { x: Math.round(mouse.mouseX); width: 1; height: parent.height; color: Qt.alpha(root.theme.accent, 0.6); visible: mouse.containsMouse }
                    Rectangle { y: Math.round(mouse.mouseY); height: 1; width: parent.width; color: Qt.alpha(root.theme.accent, 0.6); visible: mouse.containsMouse }

                    Rectangle {
                        visible: measure.held || measure.done
                        x: measure.box.x; y: measure.box.y
                        width: measure.box.width; height: measure.box.height
                        color: Qt.alpha(root.theme.accent, 0.15)
                        border { width: 1; color: root.theme.accent }
                    }

                    MouseArea {
                        id: mouse
                        anchors.fill: parent
                        hoverEnabled: true
                        acceptedButtons: Qt.LeftButton | Qt.RightButton
                        cursorShape: Qt.CrossCursor
                        onPressed: event => {
                            if (event.button === Qt.RightButton) {
                                root.finish()
                                return
                            }
                            measure.from = Qt.point(event.x, event.y)
                            measure.box = Qt.rect(event.x, event.y, 0, 0)
                            measure.held = true
                            measure.done = false
                        }
                        onPositionChanged: event => {
                            if (measure.held)
                                measure.box = Qt.rect(Math.min(event.x, measure.from.x), Math.min(event.y, measure.from.y),
                                                      Math.abs(event.x - measure.from.x), Math.abs(event.y - measure.from.y))
                        }
                        onReleased: { measure.held = false; measure.done = measure.box.width > 0 || measure.box.height > 0 }
                    }

                    Rectangle {
                        readonly property bool shown: measure.held || measure.done
                        x: Math.max(4, Math.min(parent.width - width - 4, (shown ? measure.box.x + measure.box.width : mouse.mouseX) + 14))
                        y: Math.max(4, Math.min(parent.height - height - 4, (shown ? measure.box.y + measure.box.height : mouse.mouseY) + 14))
                        width: size.implicitWidth + 16; height: size.implicitHeight + 10
                        color: root.theme.background
                        border { width: 1; color: root.theme.accent }
                        visible: mouse.containsMouse || measure.done

                        Label {
                            id: size
                            anchors.centerIn: parent
                            text: {
                                const r = measure.ratio, b = measure.box
                                if (!parent.shown)
                                    return Math.round(mouse.mouseX) + ", " + Math.round(mouse.mouseY)
                                const line = Math.round(b.width) + " × " + Math.round(b.height)
                                const across = "   diagonal " + Math.round(Math.hypot(b.width, b.height))
                                return line + across + (r === 1 ? "" : "\n" + Math.round(b.width * r) + " × " + Math.round(b.height * r) + " screen pixels")
                            }
                        }
                    }

                    Hint { text: "Drag to measure   Esc or right click: close"; visible: !measure.held }
                }
            }

            // Pictures that show what a screen gets wrong. They need exact pixels,
            // so sizes are divided by the scale.
            Component {
                id: pictures

                Rectangle {
                    id: stage

                    property int at: 0
                    readonly property real dot: 1 / window.modelData.devicePixelRatio
                    readonly property var names: ["Gamma: the bar marked 2.2 should melt into its stripes. Step back or squint",
                        "Greys: every step should differ from the next, and none should have a tint",
                        "Shadows: you should just see the squares from about 2 or 3 on", "Highlights: you should just see the squares up to about 252",
                        "Colours: smooth from dark to bright, without bands", "White: look for tints and stains", "Black: look for light leaking in",
                        "Red: look for dead pixels", "Green: look for dead pixels", "Blue: look for dead pixels"]
                    readonly property var plain: ["", "", "", "", "", "#ffffff", "#000000", "#ff0000", "#00ff00", "#0000ff"]

                    function next(by) {
                        at = (at + by + names.length) % names.length
                        note.visible = true
                        hide.restart()
                    }

                    focus: true
                    color: plain[at] || (at === 3 ? "#ffffff" : at === 2 ? "#000000" : "#808080")
                    Keys.onEscapePressed: root.finish()
                    Keys.onSpacePressed: next(1)
                    Keys.onRightPressed: next(1)
                    Keys.onLeftPressed: next(-1)

                    Row {
                        visible: stage.at === 0
                        anchors.centerIn: parent
                        spacing: 40

                        Repeater {
                            model: [1.4, 1.8, 2.0, 2.2, 2.4, 2.8]

                            Column {
                                required property real modelData
                                spacing: 10

                                Item {
                                    width: 130; height: 240 * stage.dot * 2

                                    // Black and white lines look half as bright as white; so should the bar.
                                    Repeater {
                                        model: 240
                                        Rectangle {
                                            required property int index
                                            y: index * 2 * stage.dot
                                            width: 130; height: stage.dot
                                            color: "white"
                                            antialiasing: false
                                        }
                                    }
                                    Rectangle { anchors.fill: parent; z: -1; color: "black" }
                                    Rectangle {
                                        readonly property real grey: Math.pow(0.5, 1 / parent.parent.modelData)
                                        x: 40; width: 50; height: parent.height
                                        color: Qt.rgba(grey, grey, grey, 1)
                                    }
                                }
                                Text { text: parent.modelData.toFixed(1); color: "white"; font.pixelSize: 18; anchors.horizontalCenter: parent.horizontalCenter }
                            }
                        }
                    }

                    Row {
                        visible: stage.at === 1
                        Repeater {
                            model: 17
                            Rectangle {
                                required property int index
                                width: stage.width / 17; height: stage.height
                                color: Qt.rgba(index / 16, index / 16, index / 16, 1)
                            }
                        }
                    }

                    Row {
                        visible: stage.at === 2 || stage.at === 3
                        anchors.centerIn: parent
                        spacing: 24
                        Repeater {
                            model: 12
                            Rectangle {
                                required property int index
                                readonly property int level: stage.at === 2 ? index + 1 : 254 - index
                                width: 70; height: 140
                                color: Qt.rgba(level / 255, level / 255, level / 255, 1)
                                Text {
                                    text: parent.level; color: "#808080"; font.pixelSize: 13
                                    anchors { top: parent.bottom; topMargin: 8; horizontalCenter: parent.horizontalCenter }
                                }
                            }
                        }
                    }

                    Column {
                        visible: stage.at === 4
                        Repeater {
                            model: ["#ff0000", "#00ff00", "#0000ff", "#ffffff"]
                            Rectangle {
                                required property color modelData
                                width: stage.width; height: stage.height / 4
                                gradient: Gradient {
                                    orientation: Gradient.Horizontal
                                    GradientStop { position: 0; color: "black" }
                                    GradientStop { position: 1; color: modelData }
                                }
                            }
                        }
                    }

                    MouseArea {
                        anchors.fill: parent
                        acceptedButtons: Qt.LeftButton | Qt.RightButton
                        cursorShape: Qt.BlankCursor
                        onClicked: mouse => stage.next(mouse.button === Qt.LeftButton ? 1 : -1)
                    }

                    Hint { id: note; text: stage.names[stage.at] + "   Space: next   Esc: close" }
                    Timer { id: hide; interval: 4000; running: true; onTriggered: note.visible = stage.at < 5 }
                }
            }

            // Rings that close in on the pointer, then disappear.
            Component {
                id: finder

                Item {
                    id: hunt
                    property real t: 0

                    Pointer { id: spot; screen: window.modelData }

                    Repeater {
                        model: 3
                        Rectangle {
                            required property int index
                            readonly property real part: Math.max(0, Math.min(1, hunt.t * 1.6 - index * 0.3))
                            readonly property real size: 30 + 420 * (1 - part)
                            visible: spot.known && spot.inside && part < 1 && part > 0
                            x: spot.x - size / 2; y: spot.y - size / 2
                            width: size; height: size; radius: size / 2
                            color: "transparent"
                            border { width: 5; color: Qt.alpha(root.theme.accent, 0.3 + 0.7 * part) }
                        }
                    }

                    NumberAnimation on t { from: 0; to: 1; duration: 1100; onFinished: root.finish() }
                }
            }

        }
    }

    component Hint: Rectangle {
        property alias text: words.text
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 40 }
        width: words.implicitWidth + 28; height: words.implicitHeight + 16
        color: root.theme.background
        border { width: 1; color: root.theme.accent }

        Label { id: words; anchors.centerIn: parent }
    }
}
