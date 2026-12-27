import QtQuick
import QtQuick.Effects
import QtQuick.Layouts
import Quickshell
import Quickshell.Wayland
import "../shared" as Shared

PanelWindow {
    id: root

    required property var music

    readonly property var theme: Shared.AdaptiveTheme
    readonly property string mono: "CaskaydiaCove Nerd Font Mono"
    readonly property var player: music.player
    readonly property var state: music.state

    readonly property string deviceName: state?.device?.name ?? ""
    readonly property string repeatMode: state?.repeat_state ?? "off"
    readonly property bool shuffled: state?.shuffle_state === true

    readonly property var choices: {
        const words = search.text.trim().toLowerCase()

        return [
            { id: "liked", name: "Liked songs", owner: "200 at random" },
            ...music.playlists
        ].filter(item => item.name.toLowerCase().includes(words))
    }

    function choose(item) {
        if (!item || music.busy)
            return

        music.run("play", item.id)
        search.text = ""
    }

    function time(seconds) {
        const total = Math.max(0, Math.floor(seconds))
        return Math.floor(total / 60) + ":"
            + String(total % 60).padStart(2, "0")
    }

    anchors {
        top: true
        bottom: true
        left: true
        right: true
    }

    exclusionMode: ExclusionMode.Ignore
    color: "transparent"

    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "personal-music"
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive

    Rectangle {
        id: shade

        anchors.fill: parent
        color: "#000000"
        opacity: 0

        MouseArea {
            anchors.fill: parent
            onClicked: root.music.close()
        }
    }

    component Label: Text {
        color: root.theme.foreground
        font.family: root.mono
        font.pixelSize: 12
        textFormat: Text.PlainText
        elide: Text.ElideRight
    }

    component Round: Rectangle {
        id: round

        property string glyph: ""
        property bool lit: false
        property bool main: false
        property real glyphSize: 15

        signal clicked()

        implicitWidth: main ? 52 : 38
        implicitHeight: implicitWidth

        opacity: enabled ? 1 : 0.4
        scale: press.pressed ? 0.93 : 1

        border.width: main || lit || press.containsMouse ? 1 : 0
        border.color: root.theme.accent

        color: main
               ? root.theme.accent
               : lit
                 ? Qt.alpha(root.theme.accent, 0.18)
                 : "transparent"

        Behavior on scale { NumberAnimation { duration: 90 } }
        Behavior on color { ColorAnimation { duration: 120 } }

        Text {
            anchors.centerIn: parent
            text: round.glyph
            color: round.main
                   ? root.theme.accentForeground
                   : round.lit
                     ? root.theme.accent
                     : root.theme.secondary
            font.family: root.mono
            font.pixelSize: round.main ? 24 : round.glyphSize + 5
        }

        MouseArea {
            id: press
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: round.clicked()
        }
    }

    component Pill: Rectangle {
        id: pill

        property string label: ""
        signal clicked()

        implicitWidth: pillText.implicitWidth + 24
        implicitHeight: 28
        color: pillMouse.containsMouse
               ? Qt.alpha(root.theme.accent, 0.2)
               : "transparent"

        Label {
            id: pillText
            anchors.centerIn: parent
            text: "[ " + pill.label + " ]"
            color: root.theme.accent
            font.pixelSize: 11
            font.weight: Font.Medium
        }

        MouseArea {
            id: pillMouse
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: pill.clicked()
        }
    }

    Rectangle {
        id: panel

        anchors.centerIn: parent

        width: Math.min(1060, root.width - 80)
        height: Math.min(620, root.height - 80)

        color: root.theme.background
        border.width: 1
        border.color: root.theme.accent

        opacity: 0
        transform: Translate { id: rise; y: 14 }

        // Clicks on the panel must not reach the shade behind it.
        MouseArea { anchors.fill: parent }

        RowLayout {
            anchors.fill: parent
            anchors.margins: 18
            spacing: 18

            // Left: lyrics
            TitledFrame {
                Layout.preferredWidth: 1
                Layout.fillWidth: true
                Layout.fillHeight: true
                title: "Lyrics"

                // Follows the song. Scroll freely; it catches up on the next line.
                ListView {
                    id: words

                    anchors.fill: parent

                    clip: true
                    spacing: 9
                    boundsBehavior: Flickable.StopAtBounds

                    model: root.music.lyrics

                    currentIndex: {
                        if (!root.music.lyricsSynced)
                            return -1

                        const now = root.music.position
                                    + root.music.lyricLead
                        const next = root.music.lyrics.findIndex(
                            line => line.at > now
                        )
                        return next < 0 ? root.music.lyrics.length - 1
                                        : next - 1
                    }

                    highlightRangeMode: root.music.lyricsSynced
                                        ? ListView.ApplyRange
                                        : ListView.NoHighlightRange
                    preferredHighlightBegin: height * 0.4
                    preferredHighlightEnd: height * 0.4 + 40
                    highlightMoveDuration: 450
                    highlightMoveVelocity: -1

                    delegate: Label {
                        id: line

                        required property var modelData
                        required property int index

                        readonly property bool current:
                            ListView.isCurrentItem

                        width: words.width
                        text: modelData.text || "\u266a"
                        wrapMode: Text.Wrap
                        elide: Text.ElideNone
                        font.pixelSize: 13

                        color: current
                               ? root.theme.accent
                               : root.music.lyricsSynced
                                 && index > words.currentIndex
                                 ? root.theme.secondary
                                 : root.music.lyricsSynced
                                   ? root.theme.subtle
                                   : root.theme.secondary

                        Behavior on color { ColorAnimation { duration: 250 } }

                        layer.enabled: current
                        layer.effect: MultiEffect {
                            shadowEnabled: true
                            shadowColor: root.theme.accent
                            shadowBlur: 1
                            shadowHorizontalOffset: 0
                            shadowVerticalOffset: 0
                            autoPaddingEnabled: true
                        }
                    }

                    Label {
                        visible: words.count === 0
                        text: root.music.lyricsLoading
                              ? "Looking for the lyrics..."
                              : "No lyrics for this song"
                        color: root.theme.subtle
                    }
                }
            }

            // Middle: the song, the buttons and the playlists
            ColumnLayout {
                Layout.preferredWidth: 1.25
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 12

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 14

                    Rectangle {
                        implicitWidth: 104
                        implicitHeight: 104
                        color: root.theme.surface

                        Image {
                            anchors.fill: parent
                            source: root.player?.trackArtUrl ?? ""
                            sourceSize.width: 208
                            sourceSize.height: 208
                            fillMode: Image.PreserveAspectCrop
                        }
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 3

                        Label {
                            Layout.fillWidth: true
                            text: root.player?.trackTitle || "Nothing playing"
                            font.pixelSize: 17
                            font.weight: Font.DemiBold
                            wrapMode: Text.Wrap
                            maximumLineCount: 2
                        }

                        Label {
                            Layout.fillWidth: true
                            text: root.player?.trackArtist ?? ""
                            color: root.theme.secondary
                            font.pixelSize: 12
                        }

                        Label {
                            Layout.fillWidth: true
                            text: root.deviceName ? "On " + root.deviceName : ""
                            color: root.theme.subtle
                            font.pixelSize: 11
                        }
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10

                    Label {
                        text: root.time(Math.min(
                            root.music.position,
                            root.player?.length || Infinity
                        ))
                        color: root.theme.muted
                        font.pixelSize: 11
                        font.features: { "tnum": 1 }
                    }

                    Rectangle {
                        id: track

                        readonly property real share: {
                            const length = root.player?.length ?? 0
                            return length > 0
                                   ? Math.min(1, root.music.position / length)
                                   : 0
                        }

                        Layout.fillWidth: true
                        implicitHeight: 3
                        color: root.theme.elevated

                        Rectangle {
                            width: parent.width * track.share
                            height: parent.height
                            color: root.theme.accent
                        }

                        MouseArea {
                            anchors.fill: parent
                            anchors.margins: -8
                            cursorShape: Qt.PointingHandCursor
                            enabled: root.player?.canSeek ?? false
                            onClicked: mouse => {
                                const share = (mouse.x - 8) / track.width
                                root.music.seek(
                                    Math.max(0, Math.min(1, share))
                                    * root.player.length
                                )
                            }
                        }
                    }

                    Label {
                        text: root.time(root.player?.length ?? 0)
                        color: root.theme.muted
                        font.pixelSize: 11
                        font.features: { "tnum": 1 }
                    }
                }

                RowLayout {
                    Layout.alignment: Qt.AlignHCenter
                    spacing: 10

                    Round {
                        glyph: "\uf074"
                        lit: root.shuffled
                        enabled: root.player !== null && !root.music.busy
                        onClicked: root.music.run("shuffle")
                    }

                    Round {
                        glyph: "\uf048"
                        enabled: root.player?.canGoPrevious ?? false
                        onClicked: root.player.previous()
                    }

                    Round {
                        main: true
                        glyph: root.player?.isPlaying ? "\uf04c" : "\uf04b"
                        enabled: root.player !== null
                        onClicked: root.player.togglePlaying()
                    }

                    Round {
                        glyph: "\uf051"
                        enabled: root.player?.canGoNext ?? false
                        onClicked: root.player.next()
                    }

                    Round {
                        glyph: root.repeatMode === "track"
                               ? "\udb81\udc58"
                               : "\udb81\udc56"
                        glyphSize: 18
                        lit: root.repeatMode !== "off"
                        enabled: root.player !== null && !root.music.busy
                        onClicked: root.music.run("repeat")
                    }
                }

                RowLayout {
                    Layout.alignment: Qt.AlignHCenter
                    spacing: 8

                    Pill {
                        label: "Shuffle again"
                        onClicked: root.music.run("reshuffle")
                    }

                    Pill {
                        visible: root.deviceName !== ""
                                 && root.deviceName !== "CachyOS"
                        label: "Play on this PC"
                        onClicked: root.music.run("here")
                    }
                }

                TitledFrame {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    title: "Playlists"

                    ColumnLayout {
                        anchors.fill: parent
                        spacing: 8

                        Rectangle {
                            Layout.fillWidth: true
                            implicitHeight: 36
                            color: root.theme.mantle

                            TextInput {
                                id: search

                                anchors.fill: parent
                                anchors.leftMargin: 12
                                anchors.rightMargin: 12

                                focus: true
                                clip: true
                                verticalAlignment: TextInput.AlignVCenter

                                color: root.theme.foreground
                                selectionColor: root.theme.accent
                                selectedTextColor: root.theme.accentForeground
                                font.family: root.mono
                                font.pixelSize: 12

                                onTextChanged: list.currentIndex = 0

                                Keys.onEscapePressed: root.music.close()
                                Keys.onUpPressed: list.decrementCurrentIndex()
                                Keys.onDownPressed: list.incrementCurrentIndex()
                                Keys.onReturnPressed:
                                    root.choose(root.choices[list.currentIndex])
                                Keys.onEnterPressed:
                                    root.choose(root.choices[list.currentIndex])

                                Label {
                                    anchors.fill: parent
                                    verticalAlignment: Text.AlignVCenter
                                    visible: search.text === ""
                                    text: "/ shuffle a playlist..."
                                    color: root.theme.subtle
                                    font.pixelSize: 12
                                }
                            }
                        }

                        ListView {
                            id: list

                            Layout.fillWidth: true
                            Layout.fillHeight: true

                            clip: true
                            spacing: 2
                            boundsBehavior: Flickable.StopAtBounds
                            highlightMoveDuration: 0

                            model: root.choices

                            delegate: Rectangle {
                                id: row

                                required property var modelData
                                required property int index

                                width: list.width
                                height: 34
                                color: list.currentIndex === index
                                       ? root.theme.selectedSurface
                                       : "transparent"

                                RowLayout {
                                    anchors.fill: parent
                                    anchors.leftMargin: 12
                                    anchors.rightMargin: 12
                                    spacing: 10

                                    Label {
                                        Layout.fillWidth: true
                                        text: (list.currentIndex === row.index ? "> " : "  ") + row.modelData.name
                                        font.pixelSize: 12
                                    }

                                    Label {
                                        Layout.maximumWidth: 110
                                        text: row.modelData.owner
                                        color: root.theme.subtle
                                        font.pixelSize: 11
                                    }
                                }

                                MouseArea {
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onPositionChanged: list.currentIndex = row.index
                                    onClicked: root.choose(row.modelData)
                                }
                            }
                        }
                    }
                }
            }

            // Right: the queue
            TitledFrame {
                Layout.preferredWidth: 1
                Layout.fillWidth: true
                Layout.fillHeight: true
                title: "Up next"

                ListView {
                    id: queueView

                    anchors.fill: parent

                    clip: true
                    spacing: 4
                    boundsBehavior: Flickable.StopAtBounds

                    model: root.music.queue
                    opacity: root.music.queueLoading ? 0.5 : 1

                    Behavior on opacity { NumberAnimation { duration: 150 } }

                    delegate: Rectangle {
                        id: next

                        required property var modelData
                        required property int index

                        readonly property bool wanted:
                            root.music.wanted === modelData.id

                        width: queueView.width
                        height: 46
                        color: wanted || nextMouse.containsMouse
                               ? root.theme.selectedSurface
                               : "transparent"

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 4
                            anchors.rightMargin: 4
                            spacing: 10

                            Rectangle {
                                implicitWidth: 38
                                implicitHeight: 38
                                color: root.theme.surface

                                Image {
                                    anchors.fill: parent
                                    source: next.modelData.art
                                    sourceSize.width: 64
                                    sourceSize.height: 64
                                    asynchronous: true
                                }
                            }

                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 1

                                Label {
                                    Layout.fillWidth: true
                                    text: next.modelData.name
                                    color: next.wanted
                                           ? root.theme.accent
                                           : root.theme.foreground
                                }

                                Label {
                                    Layout.fillWidth: true
                                    text: next.wanted
                                          ? "Skipping to it..."
                                          : next.modelData.artist
                                    color: root.theme.muted
                                    font.pixelSize: 11
                                }
                            }
                        }

                        MouseArea {
                            id: nextMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            enabled: !root.music.busy
                            onClicked: root.music.playQueued(
                                next.modelData.id, next.index + 1
                            )
                        }
                    }

                    Label {
                        visible: queueView.count === 0
                        text: root.music.queueLoading
                              ? "Loading the queue..."
                              : "Nothing queued"
                        color: root.theme.subtle
                        font.pixelSize: 12
                    }
                }
            }
        }
    }

    ParallelAnimation {
        running: true

        NumberAnimation { target: shade; property: "opacity"; to: 0.45; duration: 160 }
        NumberAnimation { target: panel; property: "opacity"; to: 1; duration: 160 }
        NumberAnimation {
            target: rise
            property: "y"
            to: 0
            duration: 220
            easing.type: Easing.OutCubic
        }
    }
}
