import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as Controls
import Quickshell.Services.Pipewire
import "../components"

ColumnLayout {
    id: root

    required property var theme

    property bool detailed: false

    readonly property var speaker:
        Pipewire.defaultAudioSink

    readonly property var microphone:
        Pipewire.defaultAudioSource

    readonly property var outputs:
        Pipewire.nodes.values.filter(
            node => node.audio && !node.isStream && node.isSink
        )

    readonly property var inputs:
        Pipewire.nodes.values.filter(
            node => node.audio && !node.isStream && !node.isSink
        )

    readonly property var streams:
        Pipewire.nodes.values.filter(
            node => node.audio && node.isStream && !node.isSink
        )

    spacing: 10

    PwObjectTracker {
        objects: [
            root.speaker,
            root.microphone,
            ...(root.detailed ? root.streams : [])
        ].filter(
            object => object !== null && object !== undefined
        )
    }

    component DeviceSelector: Controls.ComboBox {
        id: selector

        Layout.fillWidth: true

        implicitHeight: 36
        leftPadding: 10
        rightPadding: 30

        font.pixelSize: 11

        contentItem: Text {
            text: selector.displayText

            color: root.theme.foreground
            font: selector.font

            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }

        background: Rectangle {
            radius: 8
            color: root.theme.surface
        }

        indicator: Glyph {
            x: selector.width - width - 10

            anchors.verticalCenter: parent.verticalCenter

            theme: root.theme
            name: "chevron"
            tint: root.theme.muted
        }

        delegate: Controls.ItemDelegate {
            width: selector.width

            text: modelData.description || modelData.name

            contentItem: Text {
                text: parent.text

                color: root.theme.foreground
                font.pixelSize: 11

                elide: Text.ElideRight
                verticalAlignment: Text.AlignVCenter
            }

            background: Rectangle {
                color: parent.highlighted
                       ? root.theme.hover
                       : root.theme.surface
            }
        }

        popup: Controls.Popup {
            y: selector.height + 4
            width: selector.width

            implicitHeight: Math.min(
                contentItem.implicitHeight + 8,
                220
            )

            padding: 4

            contentItem: ListView {
                clip: true

                implicitHeight: contentHeight
                model: selector.popup.visible
                       ? selector.delegateModel
                       : null

                currentIndex: selector.highlightedIndex
            }

            background: Rectangle {
                radius: 8
                color: root.theme.surface

                border.width: 1
                border.color: root.theme.divider
            }
        }
    }

    RowLayout {
        Layout.fillWidth: true

        Text {
            Layout.fillWidth: true

            text: "Output volume"

            color: root.theme.muted
            font.pixelSize: 12
        }

        Text {
            text: Math.round(
                (root.speaker?.audio?.volume ?? 0) * 100
            ) + "%"

            color: root.theme.accent

            font.pixelSize: 26
            font.weight: Font.DemiBold
        }
    }

    RowLayout {
        Layout.fillWidth: true

        Glyph {
            theme: root.theme

            name: root.speaker?.audio?.muted
                  ? "volume-muted"
                  : "volume"

            level: Math.round(
                (root.speaker?.audio?.volume ?? 0) * 100
            )
        }

        LevelSlider {
            Layout.fillWidth: true

            theme: root.theme

            enabled: !!root.speaker?.audio

            value: root.speaker?.audio?.volume ?? 0

            onMoved: {
                if (root.speaker?.audio)
                    root.speaker.audio.volume = value
            }
        }

        ActionButton {
            theme: root.theme

            text: root.speaker?.audio?.muted
                  ? "Unmute"
                  : "Mute"

            enabled: !!root.speaker?.audio

            onClicked: {
                if (root.speaker?.audio)
                    root.speaker.audio.muted =
                        !root.speaker.audio.muted
            }
        }
    }

    Text {
        Layout.fillWidth: true

        text: root.speaker?.description
              || root.speaker?.name
              || "No audio output"

        color: root.theme.muted
        font.pixelSize: 11

        elide: Text.ElideRight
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
            text: "OUTPUT DEVICE"

            color: root.theme.muted

            font.pixelSize: 9
            font.letterSpacing: 1.5
        }

        DeviceSelector {
            model: root.outputs

            textRole: "description"

            currentIndex: root.outputs.indexOf(root.speaker)

            onActivated: index => {
                Pipewire.preferredDefaultAudioSink =
                    root.outputs[index]
            }
        }

        Text {
            text: "INPUT DEVICE"

            color: root.theme.muted

            font.pixelSize: 9
            font.letterSpacing: 1.5
        }

        DeviceSelector {
            model: root.inputs

            textRole: "description"

            currentIndex: root.inputs.indexOf(root.microphone)

            onActivated: index => {
                Pipewire.preferredDefaultAudioSource =
                    root.inputs[index]
            }
        }

        RowLayout {
            Layout.fillWidth: true

            Text {
                Layout.fillWidth: true

                text: "Microphone level"

                color: root.theme.foreground
                font.pixelSize: 12
            }

            Text {
                text: Math.round(
                    (root.microphone?.audio?.volume ?? 0) * 100
                ) + "%"

                color: root.theme.accent
                font.pixelSize: 12
            }
        }

        LevelSlider {
            Layout.fillWidth: true

            theme: root.theme

            enabled: !!root.microphone?.audio

            value: root.microphone?.audio?.volume ?? 0

            onMoved: {
                if (root.microphone?.audio)
                    root.microphone.audio.volume = value
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 1

            color: root.theme.divider
        }

        Text {
            text: "APPLICATION VOLUME"

            color: root.theme.muted

            font.pixelSize: 9
            font.letterSpacing: 1.5
        }

        Flickable {
            id: appList

            Layout.fillWidth: true
            Layout.preferredHeight: Math.min(
                appColumn.implicitHeight,
                180
            )

            contentWidth: width
            contentHeight: appColumn.implicitHeight

            clip: true

            boundsBehavior: Flickable.StopAtBounds

            Column {
                id: appColumn

                width: appList.width

                spacing: 6

                Repeater {
                    model: root.detailed ? root.streams : []

                    delegate: Rectangle {
                        id: streamRow

                        required property var modelData

                        width: appColumn.width
                        height: 64

                        radius: 8
                        color: root.theme.surface

                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 10

                            spacing: 4

                            RowLayout {
                                Layout.fillWidth: true

                                Text {
                                    Layout.fillWidth: true

                                    text: streamRow.modelData.description
                                          || streamRow.modelData.name

                                    color: root.theme.foreground
                                    font.pixelSize: 11

                                    elide: Text.ElideRight
                                }

                                Text {
                                    text: Math.round(
                                        (streamRow.modelData.audio?.volume ?? 0)
                                        * 100
                                    ) + "%"

                                    color: root.theme.accent
                                    font.pixelSize: 10
                                }
                            }

                            LevelSlider {
                                Layout.fillWidth: true

                                theme: root.theme

                                value: streamRow.modelData.audio?.volume ?? 0

                                onMoved: {
                                    if (streamRow.modelData.audio)
                                        streamRow.modelData.audio.volume =
                                            value
                                }
                            }
                        }
                    }
                }
            }
        }

        Text {
            visible: root.streams.length === 0

            text: "No active application audio streams."

            color: root.theme.muted
            font.pixelSize: 11
        }
    }
}