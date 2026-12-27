import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as Controls
import Quickshell
import Quickshell.Networking
import "../components"
import "../../shared" as AdaptiveColors

ColumnLayout {
    id: root

    required property var theme

    property var selectedNetwork: null
    property var failedNetwork: null

    // The network whose password was just typed here.
    property var typedNetwork: null
    property string message: ""

    readonly property var device:
        Networking.devices.values.find(
            device => device.type === DeviceType.Wifi
        ) || null

    spacing: 10

    function supportsPassword(network) {
        if (!network)
            return false

        return network.security === WifiSecurityType.WpaPsk
            || network.security === WifiSecurityType.Wpa2Psk
            || network.security === WifiSecurityType.Sae
    }

    // Saved networks only need a password when the saved one was rejected.
    function needsPassword(network) {
        return supportsPassword(network)
            && !network.connected
            && (!network.known || failedNetwork === network)
    }

    Binding {
        target: root.device
        property: "scannerEnabled"
        value: Networking.wifiEnabled
        when: root.device !== null
        restoreMode: Binding.RestoreBindingOrValue
    }

    RowLayout {
        Layout.fillWidth: true

        Text {
            Layout.fillWidth: true

            text: "Wireless networking"

            color: root.theme.foreground
            font.pixelSize: 12
        }

        Toggle {
            theme: root.theme

            checked: Networking.wifiEnabled

            onToggled: {
                Networking.wifiEnabled = checked
            }
        }
    }

    Text {
        visible: !root.device

        text: "No wireless adapter detected."
        color: root.theme.muted
        font.pixelSize: 11
    }

    Text {
        visible: !Networking.wifiEnabled

        text: "Wi-Fi is currently disabled."
        color: root.theme.muted
        font.pixelSize: 11
    }

    Text {
        visible: Networking.wifiEnabled && root.device !== null

        text: "AVAILABLE NETWORKS"

        color: root.theme.muted

        font.pixelSize: 9
        font.letterSpacing: 1.5
    }

    Flickable {
        id: networkList

        Layout.fillWidth: true
        Layout.preferredHeight: Math.min(
            networkColumn.implicitHeight,
            260
        )

        visible: Networking.wifiEnabled && root.device !== null

        contentWidth: width
        contentHeight: networkColumn.implicitHeight

        clip: true
        boundsBehavior: Flickable.StopAtBounds

        Column {
            id: networkColumn

            width: networkList.width

            spacing: 5

            Repeater {
                // Keeps rows in place while scans update the list.
                model: ScriptModel {
                    values: (root.device?.networks.values || [])
                        .filter(network => network.name.length > 0)
                        .sort((a, b) => {
                            if (a.connected !== b.connected)
                                return a.connected ? -1 : 1

                            return b.signalStrength - a.signalStrength
                        })
                }

                delegate: Rectangle {
                    id: networkRow

                    required property var modelData

                    width: networkColumn.width
                    height: 54

                    radius: 9

                    color: modelData.connected
                           ? AdaptiveColors.AdaptiveTheme.selectedSurface
                           : mouse.containsMouse
                             ? root.theme.hover
                             : root.theme.surface

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 10

                        spacing: 10

                        Glyph {
                            theme: root.theme
                            name: "wifi"

                            tint: networkRow.modelData.connected
                                  ? root.theme.success
                                  : root.theme.accent

                            Layout.preferredWidth: 20
                            Layout.preferredHeight: 20
                        }

                        ColumnLayout {
                            Layout.fillWidth: true

                            spacing: 3

                            Text {
                                Layout.fillWidth: true

                                text: networkRow.modelData.name

                                color: root.theme.foreground
                                font.pixelSize: 12

                                elide: Text.ElideRight
                            }

                            Text {
                                Layout.fillWidth: true

                                text: (
                                    networkRow.modelData.connected
                                    ? "Connected"
                                    : networkRow.modelData.stateChanging
                                      ? "Connecting..."
                                      : networkRow.modelData.security
                                        === WifiSecurityType.Open
                                        ? "Open"
                                        : networkRow.modelData.known
                                          ? "Saved"
                                          : "Secured"
                                ) + " · " + Math.round(
                                    networkRow.modelData.signalStrength
                                    * 100
                                ) + "%"

                                color: networkRow.modelData.connected
                                       ? root.theme.success
                                       : root.theme.muted

                                font.pixelSize: 10
                            }
                        }

                        Glyph {
                            theme: root.theme

                            name: networkRow.modelData.connected
                                  ? "check"
                                  : "lock"

                            visible: networkRow.modelData.connected
                                     || networkRow.modelData.security
                                        !== WifiSecurityType.Open

                            tint: networkRow.modelData.connected
                                  ? root.theme.success
                                  : root.theme.muted

                            Layout.preferredWidth: 14
                            Layout.preferredHeight: 14
                        }
                    }

                    MouseArea {
                        id: mouse

                        anchors.fill: parent

                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor

                        enabled: !networkRow.modelData.stateChanging

                        onClicked: {
                            root.message = ""
                            root.failedNetwork = null

                            const network = networkRow.modelData

                            root.selectedNetwork = network
                            password.clear()

                            if (network.connected)
                                return

                            if (network.known
                                || network.security === WifiSecurityType.Open) {
                                network.connect()
                            } else if (root.supportsPassword(network)) {
                                password.forceActiveFocus()
                            } else {
                                root.message =
                                    "Advanced authentication required."
                            }
                        }
                    }

                    Connections {
                        target: networkRow.modelData

                        function onConnectionFailed(reason) {
                            root.selectedNetwork = networkRow.modelData

                            const outOfRange =
                                reason === ConnectionFailReason.WifiNetworkLost

                            // Other failures are not about the password, so
                            // a saved network can simply be tried again.
                            const rejected =
                                reason === ConnectionFailReason.NoSecrets
                                || (reason === ConnectionFailReason.WifiAuthTimeout
                                    && root.typedNetwork === networkRow.modelData)

                            root.failedNetwork = rejected
                                                 ? networkRow.modelData
                                                 : null

                            root.message =
                                outOfRange
                                ? "The network is out of range."
                                : rejected
                                  ? "The password was not accepted."
                                  : "Could not connect. Select it to try again."
                        }

                        function onConnectedChanged() {
                            if (networkRow.modelData?.connected) {
                                root.message = ""
                                root.failedNetwork = null
                                root.typedNetwork = null
                            }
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
    }

    ActionButton {
        Layout.fillWidth: true

        theme: root.theme

        visible: root.selectedNetwork?.connected ?? false

        text: "Disconnect"
        destructive: true

        onClicked: root.selectedNetwork?.disconnect()
    }

    Rectangle {
        Layout.fillWidth: true
        Layout.preferredHeight: passwordContent.implicitHeight + 20

        visible: root.needsPassword(root.selectedNetwork)

        radius: 10
        color: root.theme.surface

        ColumnLayout {
            id: passwordContent

            anchors.fill: parent
            anchors.margins: 10

            spacing: 8

            Text {
                Layout.fillWidth: true

                text: root.selectedNetwork?.name || ""

                color: root.theme.foreground
                font.pixelSize: 12

                elide: Text.ElideRight
            }

            Controls.TextField {
                id: password

                Layout.fillWidth: true

                placeholderText: "Network password"
                echoMode: TextInput.Password

                color: root.theme.foreground
                placeholderTextColor: root.theme.muted

                background: Rectangle {
                    radius: 7
                    color: root.theme.background

                    border.width: 1
                    border.color: password.activeFocus
                                  ? root.theme.accent
                                  : root.theme.divider
                }

                onAccepted: connectButton.clicked()
            }

            ActionButton {
                id: connectButton

                Layout.fillWidth: true

                theme: root.theme
                primary: true

                text: "Connect"

                enabled: password.text.length > 0

                onClicked: {
                    if (!enabled)
                        return

                    root.message = ""
                    root.failedNetwork = null

                    root.typedNetwork = root.selectedNetwork

                    root.selectedNetwork?.connectWithPsk(
                        password.text
                    )

                    password.clear()
                }
            }
        }
    }

    Text {
        Layout.fillWidth: true

        visible: root.message.length > 0

        text: root.message

        color: root.theme.danger
        font.pixelSize: 11

        wrapMode: Text.WordWrap
    }
}