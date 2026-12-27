import QtQuick
import QtQuick.Shapes
import Quickshell
import Quickshell.Wayland
import "../shared" as Shared

PanelWindow {
    id: root

    property string frame: ""

    signal chosen(real x, real y, real width, real height)
    signal cancelled()

    readonly property color ink: Shared.AdaptiveTheme.accent

    // The selection, in this screen's coordinates. Before a drag it is just
    // the pointer, so the threads meet there.
    property point from: Qt.point(width / 2, height / 2)
    property point to: from

    readonly property bool dragging: pointer.pressed

    readonly property real boxX: Math.min(from.x, to.x)
    readonly property real boxY: Math.min(from.y, to.y)
    readonly property real boxWidth: Math.abs(to.x - from.x)
    readonly property real boxHeight: Math.abs(to.y - from.y)

    readonly property bool hasBox: dragging && boxWidth > 2 && boxHeight > 2

    // Trails the pointer on a spring, which makes the threads sway.
    property real lagX: to.x
    property real lagY: to.y

    Behavior on lagX { SpringAnimation { spring: 3.2; damping: 0.16; epsilon: 0.3 } }
    Behavior on lagY { SpringAnimation { spring: 3.2; damping: 0.16; epsilon: 0.3 } }

    anchors {
        top: true
        bottom: true
        left: true
        right: true
    }

    exclusionMode: ExclusionMode.Ignore
    color: "black"

    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "personal-snap-select"
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive

    // The captured picture covers every screen; show this screen's part.
    Image {
        id: picture

        x: root.layoutLeft - (root.screen?.x ?? 0)
        y: root.layoutTop - (root.screen?.y ?? 0)

        width: root.layoutRight - root.layoutLeft
        height: root.layoutBottom - root.layoutTop

        source: root.frame ? "file://" + root.frame : ""
        cache: false
        asynchronous: false
    }

    readonly property var screens: Quickshell.screens
    readonly property real layoutLeft: Math.min(...screens.map(s => s.x))
    readonly property real layoutTop: Math.min(...screens.map(s => s.y))
    readonly property real layoutRight: Math.max(...screens.map(s => s.x + s.width))
    readonly property real layoutBottom: Math.max(...screens.map(s => s.y + s.height))

    // Dims everything but the selection.
    component Shade: Rectangle {
        color: "#a6080a0f"
    }

    Shade {
        width: parent.width
        height: root.hasBox ? root.boxY : parent.height
    }

    Shade {
        visible: root.hasBox
        y: root.boxY + root.boxHeight
        width: parent.width
        height: parent.height - y
    }

    Shade {
        visible: root.hasBox
        y: root.boxY
        width: root.boxX
        height: root.boxHeight
    }

    Shade {
        visible: root.hasBox
        x: root.boxX + root.boxWidth
        y: root.boxY
        width: parent.width - x
        height: root.boxHeight
    }

    // Threads from the corners of the selection to the edges of the screen.
    Repeater {
        id: threads

        // cx, cy: which corner. ex, ey: where it is tied, as a share of the
        // screen. The first of each pair is the main thread.
        model: [
            { cx: 0, cy: 0, ex: 0, ey: 0, sag: 26, pull: 0.55 },
            { cx: 0, cy: 0, ex: 0.16, ey: 0, sag: 10, pull: 0.3 },
            { cx: 1, cy: 0, ex: 1, ey: 0, sag: 26, pull: 0.55 },
            { cx: 1, cy: 0, ex: 1, ey: 0.2, sag: 12, pull: 0.3 },
            { cx: 0, cy: 1, ex: 0, ey: 1, sag: 34, pull: 0.55 },
            { cx: 0, cy: 1, ex: 0, ey: 0.8, sag: 16, pull: 0.3 },
            { cx: 1, cy: 1, ex: 1, ey: 1, sag: 34, pull: 0.55 },
            { cx: 1, cy: 1, ex: 0.84, ey: 1, sag: 14, pull: 0.3 }
        ]

        delegate: Shape {
            id: thread

            required property var modelData
            required property int index

            readonly property bool fine: index % 2 === 1

            readonly property real startX:
                root.boxX + modelData.cx * root.boxWidth
            readonly property real startY:
                root.boxY + modelData.cy * root.boxHeight

            readonly property real endX: modelData.ex * root.width
            readonly property real endY: modelData.ey * root.height

            readonly property real bendX:
                (startX + endX) / 2
                + (root.lagX - root.to.x) * modelData.pull
            readonly property real bendY:
                (startY + endY) / 2 + modelData.sag
                + (root.lagY - root.to.y) * modelData.pull

            anchors.fill: parent
            preferredRendererType: Shape.CurveRenderer

            // A dark edge keeps the thread readable over a bright picture.
            ShapePath {
                strokeColor: "#66000000"
                strokeWidth: thread.fine ? 2 : 2.8
                fillColor: "transparent"

                startX: thread.startX
                startY: thread.startY

                PathQuad {
                    x: thread.endX
                    y: thread.endY
                    controlX: thread.bendX
                    controlY: thread.bendY
                }
            }

            ShapePath {
                strokeColor: Qt.alpha(root.ink, thread.fine ? 0.45 : 0.9)
                strokeWidth: thread.fine ? 0.8 : 1.2
                fillColor: "transparent"

                startX: thread.startX
                startY: thread.startY

                PathQuad {
                    x: thread.endX
                    y: thread.endY
                    controlX: thread.bendX
                    controlY: thread.bendY
                }
            }
        }
    }

    Rectangle {
        visible: root.hasBox

        x: root.boxX
        y: root.boxY
        width: root.boxWidth
        height: root.boxHeight

        color: "transparent"
        border.width: 1.5
        border.color: root.ink
    }

    // The knots that tie the threads to the corners.
    Repeater {
        model: 4

        Rectangle {
            required property int index

            x: root.boxX + (index % 2) * root.boxWidth - width / 2
            y: root.boxY + (index > 1 ? 1 : 0) * root.boxHeight - height / 2

            width: 9
            height: 9
            radius: 4.5

            color: "#0c0c0e"
            border.width: 2
            border.color: root.ink
        }
    }

    // The size, in the pixels the picture will have.
    Rectangle {
        visible: root.hasBox

        x: Math.max(6, Math.min(
            root.width - width - 6,
            root.boxX + (root.boxWidth - width) / 2
        ))
        y: root.boxY + root.boxHeight + 12 + height > root.height
           ? root.boxY + root.boxHeight - height - 10
           : root.boxY + root.boxHeight + 12

        width: sizeLabel.implicitWidth + 18
        height: 24
        radius: 12

        color: "#e60c0c0e"

        Text {
            id: sizeLabel

            anchors.centerIn: parent

            readonly property real ratio:
                picture.implicitWidth / Math.max(1, picture.width)

            text: Math.round(root.boxWidth * ratio) + " × "
                  + Math.round(root.boxHeight * ratio)

            color: "#f0f0f4"
            font.family: Shared.AdaptiveTheme.fontFamily
            font.pixelSize: 11
            font.features: { "tnum": 1 }
        }
    }

    Item {
        anchors.fill: parent
        focus: true
        Keys.onEscapePressed: root.cancelled()
    }

    MouseArea {
        id: pointer

        anchors.fill: parent

        hoverEnabled: true
        cursorShape: Qt.CrossCursor
        acceptedButtons: Qt.LeftButton | Qt.RightButton

        function clamp(mouse) {
            return Qt.point(
                Math.max(0, Math.min(root.width, mouse.x)),
                Math.max(0, Math.min(root.height, mouse.y))
            )
        }

        onPressed: mouse => {
            if (mouse.button === Qt.RightButton) {
                root.cancelled()
                return
            }

            root.from = clamp(mouse)
            root.to = root.from
        }

        onPositionChanged: mouse => {
            const point = clamp(mouse)

            if (!pressed)
                root.from = point

            root.to = point
        }

        onReleased: mouse => {
            if (mouse.button !== Qt.LeftButton)
                return

            // A plain click selects nothing, so keep waiting.
            if (root.boxWidth > 2 && root.boxHeight > 2) {
                root.chosen(
                    (root.screen?.x ?? 0) + root.boxX,
                    (root.screen?.y ?? 0) + root.boxY,
                    root.boxWidth,
                    root.boxHeight
                )
            } else {
                root.from = root.to
            }
        }
    }
}
