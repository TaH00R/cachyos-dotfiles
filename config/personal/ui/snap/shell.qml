import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

ShellRoot {
    id: root

    property string imagePath: Quickshell.env("SNAP_IMAGE") || ""
    property string fileName: imagePath.split("/").pop()
    property int duration: 8000
    property int remaining: duration
    property bool closing: false
    property bool copied: false

    readonly property string reader:
        Quickshell.env("HOME") + "/.config/personal/scripts/snap-read"

    // "Text" appears once a text reader is installed, and "QR" only when
    // there is a code in the picture.
    property bool canRead: false
    property string code: ""
    property string textLabel: "Text"

    readonly property var actions: [
        "Copy",
        ...(canRead ? ["Text"] : []),
        ...(code ? ["QR"] : []),
        "Edit", "Open", "Delete"
    ]

    Process {
        command: [root.reader, "available"]
        running: true
        onExited: status => root.canRead = status === 0
    }

    Process {
        command: [root.reader, "code", root.imagePath]
        running: root.imagePath.length > 0

        stdout: StdioCollector {
            onStreamFinished: root.code = text.trim()
        }
    }

    Process {
        id: textReader

        command: [root.reader, "text", root.imagePath]

        onExited: status => {
            root.textLabel = status === 0 ? "Copied" : "No text"
            textReset.restart()
        }
    }

    Timer {
        id: textReset
        interval: 1600
        onTriggered: root.textLabel = "Text"
    }

    function run(command) {
        Quickshell.execDetached(command)
    }

    // Lets go of the card: far or fast enough leaves, otherwise it returns.
    function release(velocity) {
        if (closing)
            return

        if (swipe.offset > 90 || (velocity > 500 && swipe.offset > 12)) {
            closing = true
            entranceAnimation.stop()
            swipeOut.start()
        } else {
            settle.start()
        }
    }

    function dismiss() {
        if (closing)
            return

        closing = true
        entranceAnimation.stop()
        exitAnimation.start()
    }

    PanelWindow {
        id: panel

        anchors {
            bottom: true
            right: true
        }

        margins {
            bottom: 32
        }

        // Reaches the screen edge, so the card can be swiped off it.
        implicitWidth: 340 + 32
        implicitHeight: content.implicitHeight + 32

        exclusiveZone: 0
        color: "transparent"

        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.namespace: "personal-snap"

        Rectangle {
            id: surface

            width: 340
            height: parent.height

            radius: 12
            color: "#141416"

            border.width: 1
            border.color: "#353539"

            opacity: 0

            transform: Translate {
                id: slide
                y: 16
                x: swipe.offset
            }

            // Swipe the card to the right to dismiss it.
            DragHandler {
                id: swipe

                property real offset: 0

                target: null
                yAxis.enabled: false
                enabled: !root.closing
                cursorShape: active
                             ? Qt.ClosedHandCursor
                             : Qt.ArrowCursor

                onActiveTranslationChanged: {
                    if (active)
                        offset = Math.max(0, activeTranslation.x)
                }

                onActiveChanged: {
                    if (active) {
                        settle.stop()
                        return
                    }

                    root.release(centroid.velocity.x)
                }
            }

            // The same, with two fingers on a touchpad.
            WheelHandler {
                acceptedDevices: PointerDevice.TouchPad
                orientation: Qt.Horizontal
                target: null
                enabled: !root.closing

                onWheel: event => {
                    settle.stop()
                    swipe.offset = Math.max(
                        0,
                        swipe.offset + (event.pixelDelta.x
                                        || event.angleDelta.x / 4)
                    )
                    wheelEnd.restart()
                }
            }

            HoverHandler {
                id: hover
            }

            ColumnLayout {
                id: content

                anchors.fill: parent
                anchors.margins: 16

                spacing: 10

                RowLayout {
                    Layout.fillWidth: true

                    Text {
                        text: "S N A P"
                        color: "#a0a0a8"

                        font.pixelSize: 11
                        font.letterSpacing: 2
                    }

                    Item {
                        Layout.fillWidth: true
                    }

                    Rectangle {
                        Layout.preferredWidth: 24
                        Layout.preferredHeight: 24

                        radius: 6
                        color: closeArea.containsMouse
                               ? "#303034"
                               : "transparent"

                        Text {
                            anchors.centerIn: parent

                            text: "×"
                            color: closeArea.containsMouse
                                   ? "#ffffff"
                                   : "#909096"

                            font.pixelSize: 20
                        }

                        MouseArea {
                            id: closeArea

                            anchors.fill: parent

                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor

                            onClicked: root.dismiss()
                        }

                        Behavior on color {
                            ColorAnimation {
                                duration: 120
                            }
                        }
                    }
                }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 156

                    radius: 8
                    color: "#1d1d21"

                    clip: true

                    Image {
                        id: preview

                        anchors.fill: parent
                        anchors.margins: 4

                        source: root.imagePath
                                ? "file://" + root.imagePath
                                : ""

                        fillMode: Image.PreserveAspectFit
                        asynchronous: true
                    }

                    Text {
                        anchors.centerIn: parent

                        visible: preview.status !== Image.Ready

                        text: preview.status === Image.Error
                              ? "Unable to load image"
                              : "Loading preview..."

                        color: "#808088"
                        font.pixelSize: 12
                    }
                }

                RowLayout {
                    Layout.fillWidth: true

                    Text {
                        text: "Captured."
                        color: "#f5f5f5"

                        font.pixelSize: 20
                        font.weight: Font.DemiBold
                    }

                    Item {
                        Layout.fillWidth: true
                    }

                    Rectangle {
                        Layout.preferredWidth: 22
                        Layout.preferredHeight: 22

                        radius: 11
                        color: "#25332a"

                        Text {
                            anchors.centerIn: parent

                            text: "✓"
                            color: "#a6c9ad"

                            font.pixelSize: 13
                            font.weight: Font.DemiBold
                        }
                    }
                }

                Text {
                    Layout.fillWidth: true

                    text: preview.status === Image.Ready
                          ? preview.sourceSize.width + " × "
                            + preview.sourceSize.height + "  ·  PNG"
                          : "Loading image..."

                    color: "#a0a0a8"
                    font.pixelSize: 12
                }

                Text {
                    Layout.fillWidth: true

                    text: root.fileName
                    color: "#707078"

                    font.pixelSize: 10
                    elide: Text.ElideMiddle
                }

                RowLayout {
                    Layout.fillWidth: true

                    spacing: 6

                    Repeater {
                        model: root.actions

                        delegate: Rectangle {
                            required property string modelData

                            Layout.fillWidth: true
                            Layout.preferredHeight: 34

                            radius: 6

                            color: actionArea.pressed
                                   ? "#45454c"
                                   : actionArea.containsMouse
                                     ? modelData === "Delete"
                                       ? "#48282c"
                                       : "#35353b"
                                     : "#222226"

                            Text {
                                anchors.centerIn: parent

                                text: modelData === "Copy" && root.copied
                                      ? "Copied"
                                      : modelData === "Text"
                                        ? root.textLabel
                                        : modelData

                                color: modelData === "Copy" && root.copied
                                       ? "#a6c9ad"
                                       : modelData === "Delete"
                                         && actionArea.containsMouse
                                         ? "#f2a4a4"
                                         : "#eeeeee"

                                font.pixelSize: 12

                                Behavior on color {
                                    ColorAnimation {
                                        duration: 120
                                    }
                                }
                            }

                            MouseArea {
                                id: actionArea

                                anchors.fill: parent

                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor

                                enabled: !root.closing
                                         && root.imagePath.length > 0

                                onClicked: {
                                    switch (modelData) {
                                    case "Copy":
                                        root.run([
                                            "sh", "-c",
                                            'wl-copy --type image/png < "$1"',
                                            "snap", root.imagePath
                                        ])

                                        root.copied = true
                                        copyReset.restart()
                                        break

                                    case "Text":
                                        root.textLabel = "Reading"
                                        textReader.running = true
                                        break

                                    case "QR":
                                        root.run([
                                            root.reader,
                                            "use-code",
                                            root.code
                                        ])

                                        root.dismiss()
                                        break

                                    case "Edit":
                                        root.run([
                                            "satty",
                                            "--filename",
                                            root.imagePath
                                        ])

                                        root.dismiss()
                                        break

                                    case "Open":
                                        root.run([
                                            "xdg-open",
                                            root.imagePath
                                        ])

                                        root.dismiss()
                                        break

                                    case "Delete":
                                        root.run([
                                            "gio",
                                            "trash",
                                            root.imagePath
                                        ])

                                        root.dismiss()
                                        break
                                    }
                                }
                            }

                            Behavior on color {
                                ColorAnimation {
                                    duration: 120
                                }
                            }
                        }
                    }
                }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 2

                    radius: 1
                    color: "#303034"

                    Rectangle {
                        width: parent.width * Math.max(
                            0,
                            root.remaining / root.duration
                        )

                        height: parent.height

                        radius: 1
                        color: hover.hovered
                               ? "#777780"
                               : "#eeeeee"

                        Behavior on width {
                            NumberAnimation {
                                duration: 100
                                easing.type: Easing.Linear
                            }
                        }

                        Behavior on color {
                            ColorAnimation {
                                duration: 150
                            }
                        }
                    }
                }
            }
        }

        ParallelAnimation {
            id: entranceAnimation

            running: true

            NumberAnimation {
                target: surface
                property: "opacity"

                from: 0
                to: 1

                duration: 180
                easing.type: Easing.OutCubic
            }

            NumberAnimation {
                target: slide
                property: "y"

                from: 16
                to: 0

                duration: 220
                easing.type: Easing.OutCubic
            }
        }

        NumberAnimation {
            id: settle

            target: swipe
            property: "offset"
            to: 0

            duration: 260
            easing.type: Easing.OutBack
            easing.overshoot: 1.1
        }

        Timer {
            id: wheelEnd
            interval: 140
            onTriggered: root.release(0)
        }

        ParallelAnimation {
            id: swipeOut

            NumberAnimation {
                target: swipe
                property: "offset"
                to: 380
                duration: 200
                easing.type: Easing.OutCubic
            }

            NumberAnimation {
                target: surface
                property: "opacity"
                to: 0
                duration: 200
                easing.type: Easing.InCubic
            }

            onFinished: Qt.quit()
        }

        ParallelAnimation {
            id: exitAnimation

            NumberAnimation {
                target: surface
                property: "opacity"

                to: 0

                duration: 150
                easing.type: Easing.InCubic
            }

            NumberAnimation {
                target: slide
                property: "y"

                to: 16

                duration: 180
                easing.type: Easing.InCubic
            }

            onFinished: Qt.quit()
        }

        Timer {
            interval: 100

            running: !hover.hovered
                     && !swipe.active
                     && swipe.offset === 0
                     && !textReader.running
                     && !root.closing
                     && !entranceAnimation.running

            repeat: true

            onTriggered: {
                root.remaining = Math.max(
                    0,
                    root.remaining - 100
                )

                if (root.remaining <= 0)
                    root.dismiss()
            }
        }

        Timer {
            id: copyReset

            interval: 1200
            repeat: false

            onTriggered: root.copied = false
        }
    }
}