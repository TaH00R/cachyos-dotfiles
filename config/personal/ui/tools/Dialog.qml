import QtQuick
import QtQuick.Layouts
import "shared" as Shared

// Asks for confirmation, asks for values, or shows a long answer.
Rectangle {
    id: root

    property var ask: null
    property var values: ({})
    // False until everything that must be typed to confirm is typed.
    property bool ready: true

    function check() {
        ready = (ask?.form ?? []).every(f => !f.must || String(values[f.id]).trim() === f.must)
    }

    readonly property var theme: Shared.AdaptiveTheme

    signal accepted(var values)
    signal closed()

    function open(request) {
        const start = {}

        for (const field of request.form || [])
            start[field.id] = request.values?.[field.id] ?? field.value ?? ""

        values = start
        ask = request
        check()
        // The safe answer has the focus when there is nothing to fill in.
        Qt.callLater(() => {
            const first = fields.itemAt(0)

            if (first && !first.modelData.options.length)
                first.focusInput()
            else
                cancel.forceActiveFocus()
        })
    }

    function close() {
        ask = null
        closed()
    }

    function submit() {
        if (!ready)
            return

        const result = values
        close()
        accepted(result)
    }

    anchors.fill: parent
    visible: ask !== null
    color: theme.overlay

    Keys.onEscapePressed: close()

    MouseArea {
        anchors.fill: parent
        hoverEnabled: true
        onClicked: root.close()
        onWheel: wheel => wheel.accepted = true
    }

    Rectangle {
        anchors.centerIn: parent
        width: root.ask?.output ? Math.min(820, root.width - 60) : 440
        height: body.implicitHeight + 40
        color: root.theme.background
        border.width: 1
        border.color: root.ask?.danger ? root.theme.danger : root.theme.accent

        MouseArea { anchors.fill: parent }

        ColumnLayout {
            id: body

            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.margins: 20
            spacing: 12

            Label {
                text: root.ask?.title ?? ""
                font.pixelSize: 15
                font.weight: Font.DemiBold
                Layout.fillWidth: true
            }

            Label {
                visible: text !== ""
                text: root.ask?.message ?? ""
                color: root.theme.secondary
                wrapMode: Text.Wrap
                Layout.fillWidth: true
            }

            Label {
                visible: text !== ""
                text: root.ask?.warn ?? ""
                color: root.theme.danger
                wrapMode: Text.Wrap
                Layout.fillWidth: true
            }

            Flickable {
                visible: !!root.ask?.output
                Layout.fillWidth: true
                Layout.preferredHeight: Math.min(output.implicitHeight, root.height - 200)
                contentWidth: output.implicitWidth
                contentHeight: output.implicitHeight
                boundsBehavior: Flickable.StopAtBounds
                clip: true

                TextEdit {
                    id: output
                    text: root.ask?.output ?? ""
                    textFormat: TextEdit.PlainText
                    readOnly: true
                    selectByMouse: true
                    color: root.theme.secondary
                    selectionColor: root.theme.accent
                    font.family: "CaskaydiaCove Nerd Font Mono"
                    font.pixelSize: 11
                }
            }

            Repeater {
                id: fields
                model: root.ask?.form ?? []

                ColumnLayout {
                    id: entry

                    required property var modelData
                    property string value: root.values[modelData.id] ?? ""

                    function focusInput() { box.input.forceActiveFocus() }

                    function set(text) {
                        value = text
                        root.values[modelData.id] = text
                        root.check()
                    }

                    Layout.fillWidth: true
                    spacing: 5

                    Label {
                        text: entry.modelData.label
                        color: root.theme.muted
                    }

                    Field {
                        id: box
                        visible: !entry.modelData.options.length || entry.modelData.options.length > 20
                        Layout.fillWidth: true
                        placeholder: entry.modelData.placeholder
                                     || (entry.modelData.options.length ? "Type to find" : "")
                        Component.onCompleted: text = entry.value
                        onTextChanged: entry.set(text)
                        onAccepted: root.submit()
                    }

                    Flow {
                        visible: entry.modelData.options.length > 0
                        Layout.fillWidth: true
                        spacing: 4

                        Repeater {
                            // Long lists show only what matches the text above.
                            model: entry.modelData.options.length <= 20
                                   ? entry.modelData.options
                                   : entry.modelData.options.filter(o => o.includes(entry.value)).slice(0, 12)

                            Pill {
                                required property string modelData
                                label: modelData
                                lit: entry.value === modelData
                                onClicked: {
                                    entry.set(modelData)
                                    box.text = modelData
                                }
                            }
                        }
                    }
                }
            }

            RowLayout {
                Layout.alignment: Qt.AlignRight
                spacing: 6

                Pill {
                    id: cancel
                    label: root.ask?.confirm ? "Cancel" : "Close"
                    onClicked: root.close()
                }

                Pill {
                    visible: !!root.ask?.confirm
                    label: root.ask?.confirm ?? ""
                    danger: root.ask?.danger ?? false
                    enabled: root.ready
                    onClicked: root.submit()
                }
            }
        }
    }
}
