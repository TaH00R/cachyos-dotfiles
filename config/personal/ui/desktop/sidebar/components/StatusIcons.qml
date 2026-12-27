import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Bluetooth
import Quickshell.Networking
import Quickshell.Services.UPower
import Quickshell.Services.Pipewire
import "../popouts"

Rectangle {
    id: root

    required property var theme

    readonly property var speaker:
        Pipewire.defaultAudioSink

    readonly property var microphone:
        Pipewire.defaultAudioSource

    readonly property var battery:
        UPower.displayDevice

    readonly property var adapter:
        Bluetooth.defaultAdapter

    readonly property var wifiDevice:
        Networking.devices.values.find(
            device => device.type === DeviceType.Wifi
        ) || null

    readonly property bool wifiEnabled:
        Networking.wifiEnabled

    readonly property bool wifiConnected:
        (wifiDevice?.networks.values || []).some(
            network => network.connected
        )

    readonly property real volume:
        speaker?.audio?.volume ?? 0

    readonly property bool muted:
        speaker?.audio?.muted ?? false

    readonly property bool micMuted:
        microphone?.audio?.muted ?? false

    readonly property int batteryLevel:
        Math.round((battery?.percentage ?? 0) * 100)

    property int brightness: -1
    property int pendingBrightness: -1

    implicitWidth: theme.capsuleWidth
    implicitHeight: statusColumn.implicitHeight + 8

    radius: width / 2
    color: theme.surface

    PwObjectTracker {
        objects: [
            root.speaker,
            root.microphone
        ].filter(
            object => object !== null && object !== undefined
        )
    }

    function changeVolume(direction) {
        if (!speaker?.audio)
            return

        speaker.audio.volume = Math.max(
            0,
            Math.min(
                Math.max(1, volume),
                volume + direction * 0.05
            )
        )
    }

    function changeBrightness(direction) {
        if (brightness < 0)
            return

        // Stops at 1% so scrolling down cannot black out the screen.
        brightness = Math.max(
            1,
            Math.min(100, brightness + direction * 5)
        )

        pendingBrightness = brightness

        writeBrightness()
    }

    function writeBrightness() {
        if (brightnessProcess.running || pendingBrightness < 0)
            return

        brightnessProcess.command = [
            "brightnessctl",
            "--class=backlight",
            "--min-value=1",
            "set",
            pendingBrightness + "%"
        ]

        pendingBrightness = -1
        brightnessProcess.running = true
    }

    Process {
        id: brightnessReader

        command: [
            "brightnessctl",
            "--class=backlight",
            "-m"
        ]

        stdout: StdioCollector {
            onStreamFinished: {
                const fields = text.trim().split(",")
                const value = parseInt(fields[3])

                if (!isNaN(value)
                    && root.pendingBrightness < 0
                    && !brightnessProcess.running)
                    root.brightness = value
            }
        }
    }

    Process {
        id: brightnessProcess

        onExited: {
            if (root.pendingBrightness >= 0)
                root.writeBrightness()
            else if (!brightnessReader.running)
                brightnessReader.running = true
        }
    }

    Process {
        id: brightnessWatcher

        command: [
            Quickshell.env("HOME")
            + "/.config/personal/scripts/brightness-watch"
        ]

        running: true

        stdout: SplitParser {
            onRead: line => {
                if (line.startsWith("UDEV")
                    && line.includes("change")) {
                    brightnessDebounce.restart()
                }
            }
        }

        onExited: brightnessRetry.restart()
    }

    Timer {
        id: brightnessDebounce

        interval: 100
        repeat: false

        onTriggered: {
            if (!brightnessReader.running
                && !brightnessProcess.running)
                brightnessReader.running = true
        }
    }

    Timer {
        id: brightnessRetry

        interval: 2000
        repeat: false

        onTriggered: brightnessWatcher.running = true
    }

    Component.onCompleted: brightnessReader.running = true

    Timer {
        interval: 60000
        running: true
        repeat: true

        onTriggered: {
            if (!brightnessReader.running
                && !brightnessProcess.running)
                brightnessReader.running = true
        }
    }

    ControlPopup {
        id: popup

        theme: root.theme
    }

    Component {
        id: wifiPanel

        Wifi {
            theme: root.theme
        }
    }

    Component {
        id: bluetoothPanel

        BluetoothPanel {
            theme: root.theme
        }
    }

    Component {
        id: volumeQuick

        Audio {
            theme: root.theme
            detailed: false
        }
    }

    Component {
        id: volumeDetails

        Audio {
            theme: root.theme
            detailed: true
        }
    }

    Component {
        id: brightnessQuick

        Display {
            theme: root.theme
            detailed: false
        }
    }

    Component {
        id: brightnessDetails

        Display {
            theme: root.theme
            detailed: true
        }
    }

    Column {
        id: statusColumn

        anchors.centerIn: parent

        spacing: 2

        StatusButton {
            id: wifiButton

            theme: root.theme

            iconName: root.wifiConnected
                      ? "wifi"
                      : root.wifiEnabled
                        ? "wifi-disconnected"
                        : "wifi-off"

            active: root.wifiEnabled

            selected: popup.visible
                      && popup.targetItem === wifiButton

            onClicked: popup.showAt(
                wifiButton,
                "Wi-Fi",
                "CONNECTIVITY",
                wifiPanel,
                340
            )
        }

        StatusButton {
            id: bluetoothButton

            theme: root.theme

            visible: root.adapter !== null
                     && root.adapter !== undefined

            iconName: "bluetooth"

            active: root.adapter?.enabled ?? false

            selected: popup.visible
                      && popup.targetItem === bluetoothButton

            onClicked: popup.showAt(
                bluetoothButton,
                "Bluetooth",
                "CONNECTIVITY",
                bluetoothPanel,
                340
            )
        }

        StatusButton {
            id: volumeButton

            theme: root.theme

            visible: root.speaker !== null
                     && root.speaker !== undefined

            iconName: root.muted || root.volume === 0
                      ? "volume-muted"
                      : "volume"

            level: Math.round(root.volume * 100)

            active: !root.muted

            selected: popup.visible
                      && popup.targetItem === volumeButton

            onClicked: popup.showAt(
                volumeButton,
                "Volume",
                "AUDIO",
                volumeQuick,
                290
            )

            onRightClicked: popup.showAt(
                volumeButton,
                "Sound settings",
                "AUDIO / PROPERTIES",
                volumeDetails,
                360
            )

            onScrolled: direction => {
                root.changeVolume(direction)
            }
        }

        StatusButton {
            theme: root.theme

            visible: root.microphone !== null
                     && root.microphone !== undefined

            iconName: root.micMuted
                      ? "microphone-muted"
                      : "microphone"

            active: !root.micMuted

            onClicked: {
                if (root.microphone?.audio)
                    root.microphone.audio.muted =
                        !root.microphone.audio.muted
            }
        }

        StatusButton {
            id: brightnessButton

            theme: root.theme

            visible: root.brightness >= 0

            iconName: "brightness"
            accent: root.theme.secondary

            level: root.brightness

            selected: popup.visible
                      && popup.targetItem === brightnessButton

            onClicked: popup.showAt(
                brightnessButton,
                "Brightness",
                "DISPLAY",
                brightnessQuick,
                280
            )

            onRightClicked: popup.showAt(
                brightnessButton,
                "Display properties",
                "DISPLAY / PROPERTIES",
                brightnessDetails,
                340
            )

            onScrolled: direction => {
                root.changeBrightness(direction)
            }
        }

        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter

            width: 14
            height: 1

            color: root.theme.divider
        }

        StatusButton {
            theme: root.theme

            visible: (root.battery?.ready ?? false)
                     && (root.battery?.isPresent ?? false)

            iconName: UPower.onBattery
                      ? "battery"
                      : "battery-charging"

            label: root.batteryLevel + "%"

            level: root.batteryLevel

            actionable: false

            accent: UPower.onBattery
                    ? root.batteryLevel < 20
                      ? root.theme.danger
                      : root.theme.accent
                    : root.theme.success
        }
    }
}