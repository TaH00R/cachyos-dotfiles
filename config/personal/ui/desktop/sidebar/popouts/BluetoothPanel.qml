import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Bluetooth
import "../components"
import "../../shared" as AdaptiveColors

ColumnLayout {
    id: root

    required property var theme

    readonly property var adapter:
        Bluetooth.defaultAdapter

    property bool startedDiscovery: false
    property var pairingDevice: null

    spacing: 10

    Component.onDestruction: {
        if (adapter && startedDiscovery)
            adapter.discovering = false
    }

    RowLayout {
        Layout.fillWidth: true

        Text {
            Layout.fillWidth: true

            text: "Bluetooth"

            color: root.theme.foreground
            font.pixelSize: 12
        }

        Toggle {
            theme: root.theme

            enabled: root.adapter !== null
                     && root.adapter !== undefined

            checked: root.adapter?.enabled ?? false

            onToggled: {
                if (root.adapter)
                    root.adapter.enabled = checked
            }
        }
    }

    RowLayout {
        Layout.fillWidth: true

        visible: root.adapter?.enabled ?? false

        Text {
            Layout.fillWidth: true

            text: "DEVICES"

            color: root.theme.muted

            font.pixelSize: 9
            font.letterSpacing: 1.5
        }

        ActionButton {
            theme: root.theme

            text: root.adapter?.discovering
                  ? "Stop scan"
                  : "Scan"

            onClicked: {
                if (!root.adapter)
                    return

                const enabled = !root.adapter.discovering

                root.adapter.discovering = enabled
                root.startedDiscovery = enabled
            }
        }
    }

    Flickable {
        id: deviceList

        Layout.fillWidth: true
        Layout.preferredHeight: Math.min(
            deviceColumn.implicitHeight,
            300
        )

        visible: root.adapter?.enabled ?? false

        contentWidth: width
        contentHeight: deviceColumn.implicitHeight

        clip: true
        boundsBehavior: Flickable.StopAtBounds

        Column {
            id: deviceColumn

            width: deviceList.width

            spacing: 6

            Repeater {
                // Keeps rows in place while scans update the list.
                model: ScriptModel {
                    values: (root.adapter?.devices.values || [])
                        .slice()
                        .sort((a, b) => {
                            if (a.connected !== b.connected)
                                return a.connected ? -1 : 1

                            if (a.paired !== b.paired)
                                return a.paired ? -1 : 1

                            return (a.name || "").localeCompare(
                                b.name || ""
                            )
                        })
                }

                delegate: Rectangle {
                    id: deviceRow

                    required property var modelData

                    readonly property bool busy:
                        modelData.pairing
                        || modelData.state
                           === BluetoothDeviceState.Connecting
                        || modelData.state
                           === BluetoothDeviceState.Disconnecting

                    // Trust and connect a device once it has paired.
                    Connections {
                        target: deviceRow.modelData

                        function onPairedChanged() {
                            const device = deviceRow.modelData

                            if (!device?.paired
                                || root.pairingDevice !== device)
                                return

                            root.pairingDevice = null
                            device.trusted = true

                            if (!device.connected)
                                device.connect()
                        }
                    }

                    width: deviceColumn.width
                    height: 62

                    radius: 9

                    color: modelData.connected
                           ? AdaptiveColors.AdaptiveTheme.selectedSurface
                           : root.theme.surface

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 10

                        spacing: 8

                        Glyph {
                            theme: root.theme
                            name: "bluetooth"

                            tint: deviceRow.modelData.connected
                                  ? root.theme.success
                                  : root.theme.accent
                        }

                        ColumnLayout {
                            Layout.fillWidth: true

                            spacing: 4

                            Text {
                                Layout.fillWidth: true

                                text: deviceRow.modelData.name
                                      || deviceRow.modelData.address

                                color: root.theme.foreground
                                font.pixelSize: 12

                                elide: Text.ElideRight
                            }

                            Text {
                                text: deviceRow.modelData.connected
                                      ? "Connected"
                                      : deviceRow.modelData.pairing
                                        ? "Pairing..."
                                        : deviceRow.modelData.state
                                          === BluetoothDeviceState.Connecting
                                        ? "Connecting..."
                                        : deviceRow.modelData.paired
                                          ? "Paired"
                                          : "Available"

                                color: deviceRow.modelData.connected
                                       ? root.theme.success
                                       : root.theme.muted

                                font.pixelSize: 10
                            }
                        }

                        ActionButton {
                            theme: root.theme

                            text: deviceRow.modelData.connected
                                  ? "Disconnect"
                                  : deviceRow.modelData.paired
                                    ? "Connect"
                                    : "Pair"

                            enabled: !deviceRow.busy

                            onClicked: {
                                const device = deviceRow.modelData

                                if (device.connected)
                                    device.disconnect()
                                else if (device.paired)
                                    device.connect()
                                else {
                                    root.pairingDevice = device
                                    device.pair()
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    Text {
        Layout.fillWidth: true

        visible: !(root.adapter?.enabled ?? false)

        text: "Enable Bluetooth to discover nearby devices."

        color: root.theme.muted
        font.pixelSize: 11

        wrapMode: Text.WordWrap
    }

    Text {
        Layout.fillWidth: true

        visible: (root.adapter?.enabled ?? false)
                 && (root.adapter?.devices.values.length ?? 0) === 0

        text: "No devices found. Start a scan to discover devices."

        color: root.theme.muted
        font.pixelSize: 11

        wrapMode: Text.WordWrap
    }
}