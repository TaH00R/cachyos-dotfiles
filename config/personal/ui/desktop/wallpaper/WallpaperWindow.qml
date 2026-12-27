import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Wayland
import "../shared" as Shared
import "../shared" as AdaptiveColors

PanelWindow {
    id: root

    signal closeRequested()


    readonly property var theme: Shared.AdaptiveTheme

    property string filterMode: "all"

    readonly property var filtered: service.wallpapers.filter(item => {
        const matchesSearch =
            item.name.toLowerCase().includes(
                search.text.toLowerCase()
            )

        if (!matchesSearch)
            return false

        if (filterMode === "favourites")
            return item.favourite

        if (filterMode === "recent")
            return (service.settings.recent || [])
                .includes(item.path)

        return true
    })

    readonly property var selected: service.wallpapers.find(
        item => item.path === service.selectedPath
    ) || null

    anchors {
        top: true
        bottom: true
        left: true
        right: true
    }

    exclusionMode: ExclusionMode.Ignore

    color: "transparent"

    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "personal-wallpaper"
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive

    WallpaperService {
        id: service

        onApplied: root.closeRequested()
    }

    function close() {
        if (!service.applying && !service.favouriteBusy && !service.importing)
            root.closeRequested()
    }

    function navigate(offset) {
        if (!filtered.length || service.applying)
            return

        let index = filtered.findIndex(
            item => item.path === service.selectedPath
        )

        index = Math.max(
            0,
            Math.min(
                filtered.length - 1,
                index + offset
            )
        )

        service.select(filtered[index].path)

        library.positionViewAtIndex(
            index,
            GridView.Contain
        )
    }

    onVisibleChanged: {
        if (visible)
            keyboardSurface.forceActiveFocus()
    }

    Item {
        id: keyboardSurface


        anchors.fill: parent

        focus: true

        Keys.onEscapePressed: root.close()

        Keys.onLeftPressed: root.navigate(-1)
        Keys.onRightPressed: root.navigate(1)

        Keys.onUpPressed: root.navigate(
            -Math.max(
                1,
                Math.floor(library.width / library.cellWidth)
            )
        )

        Keys.onDownPressed: root.navigate(
            Math.max(
                1,
                Math.floor(library.width / library.cellWidth)
            )
        )

        Keys.onReturnPressed: service.apply()

        Keys.onPressed: event => {
            if (
                event.key === Qt.Key_F
                && event.modifiers & Qt.ControlModifier
            ) {
                search.forceActiveFocus()
                event.accepted = true
            }
        }

        Rectangle {
            anchors.fill: parent

            color: AdaptiveColors.AdaptiveTheme.overlay

            MouseArea {
                anchors.fill: parent

                onClicked: root.close()
            }
        }

        Rectangle {
            id: panel

            anchors.centerIn: parent

            width: Math.min(
                keyboardSurface.width - 80,
                1080
            )

            height: Math.min(
                keyboardSurface.height - 60,
                720
            )

            radius: 18

            color: root.theme.background

            border.width: 1
            border.color: imageDrop.containsDrag
                ? root.theme.accent
                : root.theme.divider

            clip: true

            MouseArea {
                anchors.fill: parent

                onClicked: {}
            }

            DropArea {
                id: imageDrop

                anchors.fill: parent

                enabled: !service.applying
                    && !service.importing
                    && !service.loading

                onDropped: drop => {
                    if (drop.hasUrls) {
                        service.importImages(drop.urls)
                        drop.acceptProposedAction()
                    }
                }
            }

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 22

                spacing: 16

                RowLayout {
                    Layout.fillWidth: true

                    Text {
                        text: "Wallpapers"

                        color: root.theme.foreground

                        font.family: root.theme.fontFamily
                        font.pixelSize: 23
                        font.weight: Font.DemiBold
                    }

                    Item {
                        Layout.fillWidth: true
                    }

                    Text {
                        text: service.wallpapers.length + " images"

                        color: root.theme.muted

                        font.family: root.theme.fontFamily
                        font.pixelSize: 12
                    }

                    PickerButton {
                        label: "Open folder"

                        enabled: !service.importing
                            && !service.applying

                        onClicked: {
                            Qt.openUrlExternally(
                                "file://"
                                + Quickshell.env("HOME")
                                + "/Pictures/Wallpapers"
                            )

                            root.close()
                        }
                    }

                    PickerButton {
                        label: service.importing
                            ? "Importing…"
                            : "+ Add images"

                        primary: true

                        enabled: !service.importing
                            && !service.applying
                            && !service.loading

                        onClicked: {
                            Quickshell.execDetached([
                                Quickshell.env("HOME")
                                + "/.config/personal/scripts/wallpaper-import"
                            ])

                            root.closeRequested()
                        }
                    }

                    PickerButton {
                        label: "Close  ×"

                        buttonWidth: 76

                        enabled: !service.applying

                        onClicked: root.close()
                    }
                }

                Rectangle {
                    Layout.fillWidth: true

                    height: 1

                    color: root.theme.divider
                }

                RowLayout {
                    Layout.fillWidth: true
                    Layout.fillHeight: true

                    spacing: 20

                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.fillHeight: true

                        Layout.minimumWidth: 280

                        spacing: 12

                        TextField {
                            id: search

                            Layout.fillWidth: true

                            implicitHeight: 38

                            placeholderText: "Search wallpapers..."

                            placeholderTextColor: root.theme.muted

                            color: root.theme.foreground

                            selectionColor: root.theme.accent
                            selectedTextColor: root.theme.accentForeground

                            font.family: root.theme.fontFamily
                            font.pixelSize: 13

                            leftPadding: 12

                            enabled: !service.applying

                            background: Rectangle {
                                radius: 8

                                color: root.theme.surface

                                border.width: 1

                                border.color: search.activeFocus
                                    ? root.theme.accent
                                    : root.theme.divider
                            }

                            Keys.onEscapePressed: {
                                keyboardSurface.forceActiveFocus()
                            }

                            Keys.onDownPressed: {
                                keyboardSurface.forceActiveFocus()
                                root.navigate(0)
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true

                            spacing: 6

                            Repeater {
                                model: [
                                    {
                                        label: "All",
                                        value: "all"
                                    },
                                    {
                                        label: "Favourites",
                                        value: "favourites"
                                    },
                                    {
                                        label: "Recent",
                                        value: "recent"
                                    }
                                ]

                                delegate: PickerButton {
                                    required property var modelData

                                    label: modelData.label

                                    selected:
                                        root.filterMode
                                        === modelData.value

                                    enabled: !service.applying

                                    onClicked: {
                                        root.filterMode =
                                            modelData.value
                                    }
                                }
                            }

                            Item {
                                Layout.fillWidth: true
                            }

                            Text {
                                text: root.filtered.length

                                color: root.theme.muted

                                font.pixelSize: 11
                            }
                        }

                        Item {
                            Layout.fillWidth: true
                            Layout.fillHeight: true

                            GridView {
                                id: library

                                anchors.fill: parent

                                // Lines the cards up with the search box.
                                anchors.leftMargin: -4
                                anchors.rightMargin: -4

                                clip: true

                                cellWidth: width / Math.max(
                                    2,
                                    Math.floor(width / 175)
                                )

                                cellHeight: cellWidth * 0.67 + 24

                                model: root.filtered

                                cacheBuffer: cellHeight

                                boundsBehavior:
                                    Flickable.StopAtBounds

                                ScrollBar.vertical: ScrollBar {
                                    policy: ScrollBar.AsNeeded
                                }

                                delegate: Item {
                                    id: entry

                                    required property var modelData

                                    onModelDataChanged: {
                                        if (modelData)
                                            service.requestThumbnail(
                                                modelData.path,
                                                modelData.thumbnail,
                                                false
                                            )
                                    }

                                    width: library.cellWidth
                                    height: library.cellHeight

                                    Rectangle {
                                        anchors.fill: parent
                                        anchors.margins: 4

                                        radius: 10

                                        color: root.theme.surface

                                        border.width:
                                            service.selectedPath
                                            === entry.modelData.path
                                            ? 2
                                            : 1

                                        border.color:
                                            service.selectedPath
                                            === entry.modelData.path
                                            ? root.theme.accent
                                            : cardMouse.containsMouse
                                                ? root.theme.muted
                                                : root.theme.divider

                                        clip: true

                                        ColumnLayout {
                                            anchors.fill: parent
                                            anchors.margins: 5

                                            spacing: 5

                                            Item {
                                                Layout.fillWidth: true
                                                Layout.fillHeight: true

                                                Image {
                                                    anchors.fill: parent

                                                    source: {
                                                        const thumbnail = service.thumbnailFor(
                                                            entry.modelData.path,
                                                            entry.modelData.thumbnail
                                                        )

                                                        return thumbnail
                                                            ? "file://" + thumbnail
                                                            : ""
                                                    }

                                                    Component.onCompleted: {
                                                        service.requestThumbnail(
                                                            entry.modelData.path,
                                                            entry.modelData.thumbnail,
                                                            false
                                                        )
                                                    }

                                                    fillMode:
                                                        Image.PreserveAspectCrop

                                                    asynchronous: true

                                                    cache: false
                                                    smooth: true

                                                    sourceSize.width: 480
                                                    sourceSize.height: 270
                                                }

                                                Rectangle {
                                                    anchors.top: parent.top
                                                    anchors.right: parent.right

                                                    anchors.margins: 5

                                                    width: 22
                                                    height: 22

                                                    radius: 6

                                                    visible:
                                                        entry.modelData.current
                                                        || entry.modelData.favourite

                                                    color: root.theme.accent

                                                    Text {
                                                        anchors.centerIn: parent

                                                        text:
                                                            entry.modelData.current
                                                            ? "✓"
                                                            : "♥"

                                                        color:
                                                            root.theme.accentForeground

                                                        font.pixelSize: 13
                                                    }
                                                }
                                            }

                                            Text {
                                                Layout.fillWidth: true

                                                text:
                                                    entry.modelData.name
                                                    .replace(/_/g, " ")

                                                textFormat: Text.PlainText

                                                color: root.theme.foreground

                                                font.family:
                                                    root.theme.fontFamily

                                                font.pixelSize: 11

                                                elide: Text.ElideRight
                                            }
                                        }

                                        MouseArea {
                                            id: cardMouse

                                            anchors.fill: parent

                                            enabled: !service.applying

                                            hoverEnabled: true

                                            cursorShape:
                                                Qt.PointingHandCursor

                                            onClicked: {
                                                service.select(
                                                    entry.modelData.path
                                                )

                                                keyboardSurface.forceActiveFocus()
                                            }
                                        }
                                    }
                                }
                            }

                            Column {
                                anchors.centerIn: parent

                                spacing: 12

                                visible:
                                    service.loading
                                    || root.filtered.length === 0

                                BusyIndicator {
                                    anchors.horizontalCenter:
                                        parent.horizontalCenter

                                    running: service.loading

                                    visible: running
                                }

                                Text {
                                    text: service.loading
                                        ? "Loading wallpaper library…"
                                        : "No wallpapers found"

                                    color: root.theme.muted

                                    font.family: root.theme.fontFamily
                                    font.pixelSize: 13
                                }
                            }
                        }
                    }

                    Rectangle {
                        Layout.fillHeight: true

                        width: 1

                        color: root.theme.divider
                    }

                    ColumnLayout {
                        Layout.preferredWidth: 330
                        Layout.maximumWidth: 380

                        Layout.fillHeight: true

                        spacing: 12

                        Rectangle {
                            Layout.fillWidth: true

                            // Gives up height first, so the buttons always fit.
                            Layout.fillHeight: true
                            Layout.minimumHeight: 80
                            Layout.maximumHeight: width * 9 / 16

                            radius: 10

                            color: root.theme.surface

                            clip: true

                            Image {
                                anchors.fill: parent

                                property var selectedWallpaper: root.selected

                                source: {
                                    if (!selectedWallpaper)
                                        return ""

                                    const thumbnail = service.thumbnailFor(
                                        selectedWallpaper.path,
                                        selectedWallpaper.thumbnail
                                    )

                                    return thumbnail
                                        ? "file://" + thumbnail
                                        : ""
                                }

                                function requestSelected() {
                                    if (selectedWallpaper)
                                        service.requestThumbnail(
                                            selectedWallpaper.path,
                                            selectedWallpaper.thumbnail,
                                            true
                                        )
                                }

                                onSelectedWallpaperChanged: requestSelected()

                                Component.onCompleted: requestSelected()

                                fillMode: Image.PreserveAspectCrop

                                asynchronous: true

                                cache: false
                                smooth: true
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true

                            Text {
                                Layout.fillWidth: true

                                text: root.selected?.name
                                    .replace(/_/g, " ")
                                    || "Select a wallpaper"

                                textFormat: Text.PlainText

                                color: root.theme.foreground

                                font.family: root.theme.fontFamily
                                font.pixelSize: 17
                                font.weight: Font.DemiBold

                                elide: Text.ElideRight
                            }

                            PickerButton {
                                label: root.selected?.favourite
                                    ? "♥"
                                    : "♡"

                                buttonWidth: 34

                                selected: root.selected?.favourite
                                    ?? false

                                enabled:
                                    !!root.selected
                                    && !service.favouriteBusy
                                    && !service.applying

                                onClicked: service.toggleFavourite()
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true

                            Text {
                                text: "Generated palette"

                                color: root.theme.muted

                                font.family: root.theme.fontFamily
                                font.pixelSize: 11
                            }

                            Item {
                                Layout.fillWidth: true
                            }

                            Text {
                                text: service.previewing
                                    ? "Analyzing…"
                                    : service.preview.mode === "light"
                                        ? "Light"
                                        : service.preview.mode === "dark"
                                            ? "Dark"
                                            : ""

                                color: root.theme.secondary

                                font.pixelSize: 11
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true

                            spacing: 4

                            Repeater {
                                model: [
                                    "crust",
                                    "background",
                                    "surface",
                                    "elevated",
                                    "accent",
                                    "foreground"
                                ]

                                delegate: Rectangle {
                                    required property string modelData

                                    Layout.fillWidth: true
                                    Layout.preferredWidth: 1

                                    height: 36

                                    radius: 6

                                    color:
                                        service.preview.palette?.[modelData]
                                        || root.theme.surface

                                    border.width: 1
                                    border.color: root.theme.divider

                                    MouseArea {
                                        id: swatchMouse

                                        anchors.fill: parent

                                        hoverEnabled: true

                                        acceptedButtons: Qt.NoButton
                                    }

                                    ToolTip.visible:
                                        swatchMouse.containsMouse

                                    ToolTip.delay: 400

                                    ToolTip.text:
                                        modelData
                                        + ": "
                                        + (
                                            service.preview.palette?.[modelData]
                                            || ""
                                        )
                                }
                            }
                        }

                        Rectangle {
                            Layout.fillWidth: true

                            height: 64

                            radius: 8

                            color:
                                service.preview.palette?.background
                                || root.theme.background

                            border.width: 1

                            border.color:
                                service.preview.palette?.divider
                                || root.theme.divider

                            RowLayout {
                                anchors.fill: parent
                                anchors.margins: 12

                                ColumnLayout {
                                    Layout.fillWidth: true

                                    spacing: 3

                                    Text {
                                        text: "Appearance preview"

                                        color:
                                            service.preview.palette?.muted
                                            || root.theme.muted

                                        font.pixelSize: 10
                                    }

                                    Text {
                                        text: "Hello, Tahoor"

                                        color:
                                            service.preview.palette?.foreground
                                            || root.theme.foreground

                                        font.family: root.theme.fontFamily
                                        font.pixelSize: 15
                                        font.weight: Font.Medium
                                    }
                                }

                                Item {

                                    Layout.fillWidth: true

                                }


                                Rectangle {
                                    width: 64
                                    height: 28

                                    radius: 6

                                    color:
                                        service.preview.palette?.accent
                                        || root.theme.accent

                                    Text {
                                        anchors.centerIn: parent

                                        text: "Accent"

                                        color:
                                            service.preview.palette?.accentForeground
                                            || root.theme.accentForeground

                                        font.pixelSize: 10
                                    }
                                }
                            }
                        }

                        Text {
                            text: "Appearance"

                            color: root.theme.muted

                            font.pixelSize: 11
                        }

                        RowLayout {
                            Layout.fillWidth: true

                            spacing: 5

                            Repeater {
                                model: [
                                    {
                                        label: "Auto",
                                        value: "auto"
                                    },
                                    {
                                        label: "Light",
                                        value: "light"
                                    },
                                    {
                                        label: "Dark",
                                        value: "dark"
                                    }
                                ]

                                delegate: PickerButton {
                                    required property var modelData

                                    Layout.fillWidth: true
                                    Layout.preferredWidth: 1

                                    label: modelData.label

                                    selected:
                                        service.mode
                                        === modelData.value

                                    enabled: !service.applying

                                    onClicked: {
                                        service.mode = modelData.value
                                    }
                                }
                            }
                        }

                        Text {
                            text: "Transition"
                            color: root.theme.muted
                            font.family: root.theme.fontFamily
                            font.pixelSize: 11
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 4

                            Repeater {
                                model: [
                                    "fade",
                                    "grow",
                                    "wipe",
                                    "wave",
                                    "outer",
                                    "random",
                                    "none"
                                ]

                                delegate: PickerButton {
                                    required property string modelData

                                    Layout.fillWidth: true

                                    implicitHeight: 28

                                    label: modelData.charAt(0).toUpperCase()
                                           + modelData.slice(1)

                                    buttonWidth: label.length * 6 + 10
                                    fontSize: 11

                                    selected:
                                        service.transition === modelData

                                    enabled: !service.applying

                                    onClicked:
                                        service.transition = modelData
                                }
                            }
                        }

                        Item {
                            Layout.fillHeight: true
                        }

                        Text {
                            Layout.fillWidth: true

                            visible: service.errorMessage.length > 0

                            text: service.errorMessage

                            color: root.theme.danger

                            font.pixelSize: 11

                            wrapMode: Text.Wrap

                            maximumLineCount: 3
                            elide: Text.ElideRight
                        }

                        RowLayout {
                            Layout.fillWidth: true

                            PickerButton {
                                label: "Random"

                                enabled:
                                    service.wallpapers.length > 0
                                    && !service.applying

                                onClicked: service.randomSelect()
                            }

                            PickerButton {
                                Layout.fillWidth: true

                                label: service.applying
                                    ? "Applying…"
                                    : "Apply wallpaper"

                                primary: true

                                enabled:
                                    !!service.selectedPath
                                    && !service.applying
                                    && !service.previewing
                                    && !service.importing
                                    && service.preview.wallpaper
                                        === service.selectedPath
                                    && service.preview.preference
                                        === service.mode

                                onClicked: service.apply()
                            }
                        }
                    }
                }

                Rectangle {
                    Layout.fillWidth: true

                    height: 1

                    color: root.theme.divider
                }

                RowLayout {
                    Layout.fillWidth: true

                    Text {
                        text: "↑ ↓ ← →  Navigate"

                        color: root.theme.muted

                        font.pixelSize: 10
                    }

                    Text {
                        text: "Ctrl+F  Search"

                        color: root.theme.muted

                        font.pixelSize: 10
                    }

                    Item {
                        Layout.fillWidth: true
                    }

                    Text {
                        text: "Enter  Apply     Esc  Close"

                        color: root.theme.muted

                        font.pixelSize: 10
                    }
                }
            }
        }
    }

    component PickerButton: Rectangle {
        id: control

        required property string label

        property bool selected: false
        property bool primary: false

        property int buttonWidth: buttonText.implicitWidth + 24
        property int fontSize: 12

        signal clicked()

        implicitWidth: buttonWidth
        implicitHeight: 34

        radius: 7

        opacity: enabled ? 1 : 0.4

        color: primary
            ? root.theme.accent
            : selected
                ? root.theme.selectedSurface
                : buttonMouse.containsMouse
                    ? root.theme.hover
                    : root.theme.surface

        border.width: selected ? 1 : 0

        border.color: root.theme.accent

        Text {
            id: buttonText

            anchors.centerIn: parent

            text: control.label

            color: control.primary
                ? root.theme.accentForeground
                : control.selected
                    ? root.theme.accent
                    : root.theme.foreground

            font.family: root.theme.fontFamily
            font.pixelSize: control.fontSize
            font.weight: Font.Medium
        }

        MouseArea {
            id: buttonMouse

            anchors.fill: parent

            hoverEnabled: true

            cursorShape: Qt.PointingHandCursor

            onClicked: control.clicked()
        }

        Behavior on color {
            ColorAnimation {
                duration: 120
            }
        }
    }
}