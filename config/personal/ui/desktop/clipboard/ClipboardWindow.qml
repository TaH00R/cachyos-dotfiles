import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import Quickshell
import Quickshell.Wayland
import "../shared" as AdaptiveColors

PanelWindow {
    id: root

    required property var theme

    property string activeTab: "text"
    property int selectedIndex: -1

    property bool confirmClear: false

    visible: false

    implicitWidth: 460
    implicitHeight: 620

    exclusiveZone: -1

    color: "transparent"

    WlrLayershell.layer: WlrLayer.Overlay

    WlrLayershell.namespace: "personal-clipboard"

    WlrLayershell.keyboardFocus:
        visible
        ? WlrKeyboardFocus.Exclusive
        : WlrKeyboardFocus.None

    ClipboardService {
        id: service

        active: root.visible

        kind: root.activeTab

        query: searchInput.text

        onCopied: root.close()
    }

    function open() {
        if (visible)
            return

        activeTab = "text"

        searchInput.text = ""

        selectedIndex = -1
        confirmClear = false

        visible = true

        Qt.callLater(function() {
            searchInput.forceActiveFocus()
        })

        entrance.restart()
    }

    function close() {
        confirmClear = false

        visible = false

        searchInput.text = ""
    }

    function toggle() {
        if (visible)
            close()
        else
            open()
    }

    function switchTab(kind) {
        if (activeTab === kind)
            return

        activeTab = kind

        searchInput.text = ""

        selectedIndex = -1

        searchInput.forceActiveFocus()
    }

    function moveSelection(amount) {
        const length = service.entries.length

        if (length === 0)
            return

        if (selectedIndex < 0)
            selectedIndex = 0
        else
            selectedIndex = Math.max(
                0,
                Math.min(
                    length - 1,
                    selectedIndex + amount
                )
            )

        if (activeTab === "text")
            textList.positionViewAtIndex(
                selectedIndex,
                ListView.Contain
            )
        else
            imageGrid.positionViewAtIndex(
                selectedIndex,
                GridView.Contain
            )
    }

    function activateSelected() {
        if (service.entries.length === 0)
            return

        const index = selectedIndex >= 0
                      ? selectedIndex
                      : 0

        const entry = service.entries[index]

        if (entry)
            service.copy(entry.id)
    }

    FocusScope {
        id: keyboardArea

        anchors.fill: parent

        focus: true

        Keys.onPressed: event => {
            if (event.key === Qt.Key_Escape) {
                if (root.confirmClear)
                    root.confirmClear = false
                else
                    root.close()

                event.accepted = true
            } else if (event.key === Qt.Key_Tab) {
                root.switchTab(
                    root.activeTab === "text"
                    ? "image"
                    : "text"
                )

                event.accepted = true
            } else if (event.key === Qt.Key_Down) {
                root.moveSelection(
                    root.activeTab === "image"
                    ? 2
                    : 1
                )

                event.accepted = true
            } else if (event.key === Qt.Key_Up) {
                root.moveSelection(
                    root.activeTab === "image"
                    ? -2
                    : -1
                )

                event.accepted = true
            } else if (
                event.key === Qt.Key_Return
                || event.key === Qt.Key_Enter
            ) {
                if (!root.confirmClear)
                    root.activateSelected()

                event.accepted = true
            }
        }

        Rectangle {
            id: panel

            anchors.fill: parent

            radius: 16

            color: root.theme.popupBackground

            border.width: 1
            border.color: root.theme.translucentBorder

            clip: true

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 16

                spacing: 12

                RowLayout {
                    Layout.fillWidth: true

                    Text {
                        Layout.fillWidth: true

                        text: "Clipboard"

                        color: root.theme.foreground

                        font.family: root.theme.fontFamily
                        font.pixelSize: 21
                        font.weight: Font.DemiBold
                    }

                    IconButton {
                        theme: root.theme

                        symbol: "shield"

                        selected: service.privateMode

                        tint: service.privateMode
                              ? root.theme.accent
                              : root.theme.muted

                        onClicked: service.togglePrivate()
                    }

                    IconButton {
                        theme: root.theme

                        symbol: "close"

                        onClicked: root.close()
                    }
                }

                RowLayout {
                    Layout.fillWidth: true

                    spacing: 8

                    Repeater {
                        model: [
                            {
                                label: "Text",
                                kind: "text"
                            },
                            {
                                label: "Images",
                                kind: "image"
                            }
                        ]

                        delegate: Rectangle {
                            id: tabButton

                            required property var modelData

                            readonly property bool selected:
                                root.activeTab
                                === modelData.kind

                            Layout.fillWidth: true
                            Layout.preferredHeight: 40

                            radius: 8

                            color: selected
                                   ? root.theme.elevated
                                   : tabMouse.containsMouse
                                     ? root.theme.hover
                                     : root.theme.surface

                            border.width: 1

                            border.color: selected
                                          ? root.theme.accent
                                          : root.theme.divider

                            Row {
                                anchors.centerIn: parent

                                spacing: 8

                                Text {
                                    text: tabButton.modelData.label

                                    color: tabButton.selected
                                           ? root.theme.foreground
                                           : root.theme.muted

                                    font.family: root.theme.fontFamily
                                    font.pixelSize: 12
                                    font.weight: Font.Medium
                                }

                                Text {
                                    text: service.stats[
                                        tabButton.modelData.kind
                                    ]?.count ?? 0

                                    color: tabButton.selected
                                           ? root.theme.accent
                                           : root.theme.muted

                                    font.pixelSize: 10
                                }
                            }

                            MouseArea {
                                id: tabMouse

                                anchors.fill: parent

                                hoverEnabled: true

                                cursorShape: Qt.PointingHandCursor

                                onClicked: root.switchTab(
                                    tabButton.modelData.kind
                                )
                            }

                            Behavior on color {
                                ColorAnimation {
                                    duration: root.theme.animationFast
                                }
                            }
                        }
                    }
                }

                Rectangle {
                    Layout.fillWidth: true

                    Layout.preferredHeight: 42

                    radius: 9

                    color: root.theme.surface

                    border.width: 1

                    border.color: searchInput.activeFocus
                                  ? root.theme.accent
                                  : root.theme.divider

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 6

                        spacing: 6

                        IconButton {
                            theme: root.theme

                            symbol: "search"

                            tint: root.theme.muted

                            onClicked:
                                searchInput.forceActiveFocus()
                        }

                        TextField {
                            id: searchInput

                            Layout.fillWidth: true

                            placeholderText:
                                root.activeTab === "text"
                                ? "Search copied text..."
                                : "Search dimensions, format..."

                            color: root.theme.foreground

                            placeholderTextColor:
                                root.theme.muted

                            selectionColor:
                                root.theme.accent

                            selectedTextColor:
                                root.theme.accentForeground

                            font.family: root.theme.fontFamily
                            font.pixelSize: 13

                            padding: 0

                            selectByMouse: true

                            background: Item {}

                            onTextChanged:
                                root.selectedIndex = -1

                            Keys.onPressed: event => {
                                if (event.key === Qt.Key_Down) {
                                    root.moveSelection(
                                        root.activeTab === "image"
                                        ? 2
                                        : 1
                                    )

                                    event.accepted = true
                                } else if (
                                    event.key === Qt.Key_Up
                                ) {
                                    root.moveSelection(
                                        root.activeTab === "image"
                                        ? -2
                                        : -1
                                    )

                                    event.accepted = true
                                } else if (
                                    event.key === Qt.Key_Tab
                                ) {
                                    root.switchTab(
                                        root.activeTab === "text"
                                        ? "image"
                                        : "text"
                                    )

                                    event.accepted = true
                                } else if (
                                    event.key === Qt.Key_Return
                                    || event.key === Qt.Key_Enter
                                ) {
                                    root.activateSelected()

                                    event.accepted = true
                                }
                            }
                        }

                        IconButton {
                            theme: root.theme

                            symbol: "close"

                            visible: searchInput.text.length > 0

                            onClicked: searchInput.clear()
                        }
                    }
                }

                Rectangle {
                    Layout.fillWidth: true

                    Layout.preferredHeight: 32

                    visible: service.privateMode

                    radius: 7

                    color: root.theme.elevated

                    Text {
                        anchors.centerIn: parent

                        text: "Private mode · Recording paused"

                        color: root.theme.accent

                        font.pixelSize: 11
                    }
                }

                Text {
                    Layout.fillWidth: true

                    visible: service.errorMessage.length > 0

                    text: service.errorMessage

                    color: root.theme.danger

                    font.pixelSize: 11

                    wrapMode: Text.Wrap
                }

                Item {
                    Layout.fillWidth: true
                    Layout.fillHeight: true

                    ListView {
                        id: textList

                        anchors.fill: parent

                        visible: root.activeTab === "text"

                        clip: true

                        spacing: 8

                        model: visible
                               ? service.entries
                               : []

                        boundsBehavior:
                            Flickable.StopAtBounds

                        ScrollBar.vertical: ScrollBar {
                            width: 4

                            policy: ScrollBar.AsNeeded
                        }

                        delegate: TextCard {
                            id: textDelegate

                            required property var modelData
                            required property int index

                            width: textList.width - 7

                            theme: root.theme

                            entry: modelData

                            selected:
                                index === root.selectedIndex

                            onActivated:
                                service.copy(entry.id)

                            onPinRequested:
                                service.pin(entry.id)

                            onDeleteRequested:
                                service.remove(entry.id)
                        }
                    }

                    GridView {
                        id: imageGrid

                        anchors.fill: parent

                        visible: root.activeTab === "image"

                        clip: true

                        cellWidth: Math.floor(
                            (width - 7) / 2
                        )

                        cellHeight: 192

                        model: visible
                               ? service.entries
                               : []

                        boundsBehavior:
                            Flickable.StopAtBounds

                        ScrollBar.vertical: ScrollBar {
                            width: 4

                            policy: ScrollBar.AsNeeded
                        }

                        delegate: ImageCard {
                            required property var modelData
                            required property int index

                            width: imageGrid.cellWidth - 6
                            height: imageGrid.cellHeight - 6

                            theme: root.theme

                            entry: modelData

                            selected:
                                index === root.selectedIndex

                            onActivated:
                                service.copy(entry.id)

                            onPinRequested:
                                service.pin(entry.id)

                            onDeleteRequested:
                                service.remove(entry.id)
                        }
                    }

                    Column {
                        anchors.centerIn: parent

                        spacing: 10

                        visible:
                            service.entries.length === 0

                        Text {
                            anchors.horizontalCenter:
                                parent.horizontalCenter

                            text: service.loading
                                  ? "Loading..."
                                  : service.query.length > 0
                                    ? "No matches found"
                                    : root.activeTab === "text"
                                      ? "No copied text"
                                      : "No copied images"

                            color: root.theme.muted

                            font.pixelSize: 14
                            font.weight: Font.Medium
                        }
                    }
                }

                Rectangle {
                    Layout.fillWidth: true

                    Layout.preferredHeight: 1

                    color: root.theme.divider
                }

                RowLayout {
                    Layout.fillWidth: true

                    Text {
                        Layout.fillWidth: true

                        text: service.entries.length
                              + (
                                  service.entries.length === 1
                                  ? " item"
                                  : " items"
                              )

                        color: root.theme.muted

                        font.pixelSize: 11
                    }

                    Rectangle {
                        Layout.preferredWidth: 110
                        Layout.preferredHeight: 28

                        radius: 7

                        color: clearMouse.containsMouse
                               ? root.theme.hover
                               : "transparent"

                        Text {
                            anchors.centerIn: parent

                            text: "Clear unpinned"

                            color: root.theme.muted

                            font.pixelSize: 11
                        }

                        MouseArea {
                            id: clearMouse

                            anchors.fill: parent

                            hoverEnabled: true

                            cursorShape:
                                Qt.PointingHandCursor

                            onClicked: {
                                root.confirmClear = true
                                clearConfirm.forceActiveFocus()
                            }
                        }
                    }
                }
            }

            Rectangle {
                anchors.fill: parent

                visible: root.confirmClear

                color: Qt.alpha(AdaptiveColors.AdaptiveTheme.mantle, 0.73)

                FocusScope {
                    id: clearConfirm

                    anchors.fill: parent

                    Keys.onPressed: event => {
                        if (event.key === Qt.Key_Escape) {
                            root.confirmClear = false
                            searchInput.forceActiveFocus()
                        }

                        event.accepted = true
                    }

                    MouseArea {
                        anchors.fill: parent
                    }

                    Rectangle {
                        anchors.centerIn: parent

                        width: parent.width - 60

                        height: confirmation.implicitHeight + 36

                        radius: 12

                        color: root.theme.background

                        border.width: 1
                        border.color: root.theme.divider

                        ColumnLayout {
                            id: confirmation

                            anchors {
                                top: parent.top
                                left: parent.left
                                right: parent.right
                                margins: 18
                            }

                            spacing: 14

                            Text {
                                Layout.fillWidth: true

                                text: root.activeTab === "text"
                                      ? "Clear text history?"
                                      : "Clear image history?"

                                color: root.theme.foreground

                                font.pixelSize: 17
                                font.weight: Font.DemiBold
                            }

                            Text {
                                Layout.fillWidth: true

                                text: "Pinned items will be kept."

                                color: root.theme.muted

                                font.pixelSize: 12

                                wrapMode: Text.Wrap
                            }

                            RowLayout {
                                Layout.fillWidth: true

                                Item {
                                    Layout.fillWidth: true
                                }

                                Repeater {
                                    model: [
                                        "Cancel",
                                        "Clear"
                                    ]

                                    delegate: Rectangle {
                                        id: confirmButton

                                        required property string modelData

                                        Layout.preferredWidth: 80
                                        Layout.preferredHeight: 32

                                        radius: 7

                                        color: modelData === "Clear"
                                               ? root.theme.danger
                                               : root.theme.surface

                                        Text {
                                            anchors.centerIn: parent

                                            text: confirmButton.modelData

                                            color:
                                                confirmButton.modelData
                                                === "Clear"
                                                ? root.theme.background
                                                : root.theme.foreground

                                            font.pixelSize: 12
                                        }

                                        MouseArea {
                                            anchors.fill: parent

                                            cursorShape:
                                                Qt.PointingHandCursor

                                            onClicked: {
                                                if (
                                                    confirmButton.modelData
                                                    === "Clear"
                                                )
                                                    service.clear()

                                                root.confirmClear = false

                                                searchInput.forceActiveFocus()
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    ParallelAnimation {
        id: entrance

        NumberAnimation {
            target: panel

            property: "opacity"

            from: 0
            to: 1

            duration: 160

            easing.type: Easing.OutCubic
        }

        NumberAnimation {
            target: panel

            property: "scale"

            from: 0.97
            to: 1

            duration: root.theme.animationNormal

            easing.type: Easing.OutCubic
        }
    }
}