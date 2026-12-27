import QtQuick
import QtQuick.Layouts
import Quickshell.Io
import "../components"

ColumnLayout {
    id: root

    required property var theme

    property bool detailed: false

    property int brightness: 0
    property int pendingBrightness: -1
    property bool brightnessReady: false
    property bool brightnessChecked: false
    property var monitors: []

    spacing: 10

    function refresh() {
        if (!reader.running && !writer.running)
            reader.running = true

        if (detailed && !monitorReader.running)
            monitorReader.running = true
    }

    function applyBrightness(value) {
        root.pendingBrightness = Math.round(value)
        root.brightness = root.pendingBrightness

        updateTimer.restart()
    }

    Component.onCompleted: refresh()

    Process {
        id: reader

        command: [
            "brightnessctl",
            "--class=backlight",
            "-m"
        ]

        stdout: StdioCollector {
            onStreamFinished: {
                const fields = text.trim().split(",")
                const value = parseInt(fields[3])

                root.brightnessChecked = true

                if (!isNaN(value)) {
                    // Do not pull the slider back while it is being moved.
                    if (root.pendingBrightness < 0 && !writer.running)
                        root.brightness = value

                    root.brightnessReady = true
                }
            }
        }
    }

    Process {
        id: writer

        onExited: {
            if (root.pendingBrightness >= 0)
                updateTimer.restart()
            else
                root.refresh()
        }
    }

    Process {
        id: monitorReader

        command: ["hyprctl", "monitors", "-j"]

        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    root.monitors = JSON.parse(text)
                } catch (error) {
                    root.monitors = []
                }
            }
        }
    }

    Timer {
        id: updateTimer

        interval: 70

        onTriggered: {
            if (writer.running || root.pendingBrightness < 0)
                return

            writer.command = [
                "brightnessctl",
                "--class=backlight",
                "--min-value=1",
                "set",
                root.pendingBrightness + "%"
            ]

            root.pendingBrightness = -1
            writer.running = true
        }
    }

    RowLayout {
        Layout.fillWidth: true

        Text {
            Layout.fillWidth: true

            text: "Display brightness"

            color: root.theme.muted
            font.pixelSize: 12
        }

        Text {
            text: root.brightnessReady
                  ? root.brightness + "%"
                  : "—"

            color: root.theme.secondary

            font.pixelSize: 26
            font.weight: Font.DemiBold
        }
    }

    RowLayout {
        Layout.fillWidth: true

        Glyph {
            theme: root.theme
            name: "brightness"
            tint: root.theme.secondary
        }

        LevelSlider {
            Layout.fillWidth: true

            theme: root.theme
            tint: root.theme.secondary

            from: 1
            to: 100
            stepSize: 1

            enabled: root.brightnessReady

            value: root.brightness

            onMoved: root.applyBrightness(value)
        }
    }

    Text {
        Layout.fillWidth: true

        visible: root.brightnessChecked
                 && !root.brightnessReady

        text: "No supported backlight device detected."

        color: root.theme.muted
        font.pixelSize: 11
    }

    ColumnLayout {
        Layout.fillWidth: true

        visible: root.detailed

        spacing: 10

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 1

            color: root.theme.divider
        }

        Text {
            text: "CONNECTED DISPLAYS"

            color: root.theme.muted

            font.pixelSize: 9
            font.letterSpacing: 1.5
        }

        Repeater {
            model: root.detailed ? root.monitors : []

            delegate: Rectangle {
                id: monitor

                required property var modelData

                Layout.fillWidth: true
                Layout.preferredHeight: info.implicitHeight + 24

                radius: 10
                color: root.theme.surface

                ColumnLayout {
                    id: info

                    anchors.fill: parent
                    anchors.margins: 12

                    spacing: 8

                    Text {
                        Layout.fillWidth: true

                        text: monitor.modelData.name

                        color: root.theme.foreground

                        font.pixelSize: 14
                        font.weight: Font.DemiBold
                    }

                    Text {
                        Layout.fillWidth: true

                        text: monitor.modelData.description || ""

                        color: root.theme.muted
                        font.pixelSize: 10

                        wrapMode: Text.WordWrap
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 1

                        color: root.theme.divider
                    }

                    Repeater {
                        model: [
                            {
                                label: "Resolution",
                                value: monitor.modelData.width
                                       + " × "
                                       + monitor.modelData.height
                            },
                            {
                                label: "Refresh rate",
                                value: Number(
                                    monitor.modelData.refreshRate
                                ).toFixed(0) + " Hz"
                            },
                            {
                                label: "Scale",
                                value: monitor.modelData.scale + "×"
                            },
                            {
                                label: "Position",
                                value: monitor.modelData.x
                                       + ", "
                                       + monitor.modelData.y
                            },
                            {
                                label: "Adaptive sync",
                                value: monitor.modelData.vrr
                                       ? "Enabled"
                                       : "Disabled"
                            }
                        ]

                        delegate: RowLayout {
                            required property var modelData

                            Layout.fillWidth: true

                            Text {
                                Layout.fillWidth: true

                                text: modelData.label
                                color: root.theme.muted

                                font.pixelSize: 11
                            }

                            Text {
                                text: modelData.value
                                color: root.theme.foreground

                                font.pixelSize: 11
                            }
                        }
                    }
                }
            }
        }
    }
}