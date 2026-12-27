import QtQuick
import QtQuick.Effects
import Quickshell.Widgets

Tile {
    id: root

    required property var media

    property bool animate: false

    readonly property real innerWidth: designWidth - 56

    // Decorative shape, fixed by its seed.
    readonly property var wave: {
        let seed = 31
        const heights = []

        for (let i = 0; i < 58; i++) {
            seed = seed * 16807 % 2147483647
            heights.push(10 + Math.round(
                (0.35 + 0.65 * Math.abs(Math.sin(i * 0.21)))
                * (0.4 + 0.6 * seed / 2147483647) * 52))
        }

        return heights
    }

    // "Song - Remastered 2021" on "Album (Remastered 2021)" is just "Song".
    readonly property string title: {
        if (!/remaster/i.test(media.album))
            return media.title

        const short = media.title.replace(
            /\s*(?:[-–—]\s*[^-–—()\[\]]*remaster[^-–—()\[\]]*|[(\[][^()\[\]]*remaster[^()\[\]]*[)\]])\s*$/i, "")

        return short || media.title
    }

    Item {
        id: art

        x: 28
        y: 28
        width: root.innerWidth
        height: 330

        Canvas {
            id: disc

            readonly property real u: root.theme.unit

            // Centred where a 314 px disc sits, so scale and spin share a pivot.
            x: parent.width - 157 - width / 2
            y: 8 + 157 - height / 2

            width: 314 * u
            height: 314 * u
            scale: 1 / u

            onUChanged: requestPaint()

            Connections {
                target: root.theme.palette
                function onDataChanged() { disc.requestPaint() }
            }

            onPaint: {
                const g = getContext("2d")

                g.reset()
                g.clearRect(0, 0, width, height)
                g.scale(u, u)

                const circle = (radius, fill) => {
                    g.beginPath()
                    g.arc(157, 157, radius, 0, Math.PI * 2)
                    g.fillStyle = fill
                    g.fill()
                }

                circle(157, root.theme.vinyl)

                g.strokeStyle = root.theme.groove
                g.lineWidth = 1

                for (let r = 54.5; r < 157; r += 5) {
                    g.beginPath()
                    g.arc(157, 157, r, 0, Math.PI * 2)
                    g.stroke()
                }

                // Two soft highlights, so the turn is visible.
                for (const [from, peak, to, alpha] of [
                    [28.8, 66.8, 84.8, 0.33], [200, 236, 264.8, 0.2]
                ]) {
                    for (let a = from; a < to; a += 1) {
                        const k = a < peak
                            ? (a - from) / (peak - from)
                            : (to - a) / (to - peak)

                        const start = (a - 90) * Math.PI / 180

                        g.beginPath()
                        g.moveTo(157, 157)
                        g.arc(157, 157, 156.5, start, start + Math.PI / 180)
                        g.closePath()
                        g.fillStyle = root.theme.fade(root.theme.accent, alpha * k)
                        g.fill()
                    }
                }

                circle(50, root.theme.now)
                circle(7, root.theme.tile)
            }

            // 6 s per turn. 30 steps a second instead of the full refresh rate.
            Timer {
                interval: 33
                repeat: true
                running: root.animate && root.media.playing
                onTriggered: disc.rotation = (disc.rotation + 360 * 33 / 6000) % 360
            }
        }

        RectangularShadow {
            anchors.fill: sleeve
            offset.x: 10
            blur: 24
            radius: 6
            color: "#99000000"
        }

        ClippingRectangle {
            id: sleeve

            width: 330
            height: 330
            radius: 6
            color: root.theme.selected

            Label {
                anchors.centerIn: parent
                visible: cover.status !== Image.Ready
                theme: root.theme
                color: root.theme.textMuted
                text: root.media.available ? "No cover art" : "Nothing playing"
            }

            Image {
                id: cover

                anchors.fill: parent
                source: root.media.artwork
                sourceSize: Qt.size(660, 660)
                fillMode: Image.PreserveAspectCrop
                asynchronous: true
                mipmap: true
            }
        }
    }

    // The four blocks share the leftover height evenly.
    readonly property real slack: (designHeight - 56 - art.height
        - words.height - progress.height - controls.height) / 3

    Column {
        id: words

        x: 28
        y: art.y + art.height + root.slack
        width: root.innerWidth

        Label {
            width: parent.width
            theme: root.theme
            text: root.title
            size: 34
            weight: 600
            tracking: -0.01
            lineHeight: 1.12
            wrapMode: Text.Wrap
            maximumLineCount: 2
            elide: Text.ElideRight
        }

        Item { width: 1; height: 6 }

        Label {
            width: parent.width
            theme: root.theme
            text: root.media.artist
            size: 19
            elide: Text.ElideRight
        }

        Label {
            width: parent.width
            theme: root.theme
            color: root.theme.textMuted
            text: root.media.album
            elide: Text.ElideRight
        }
    }

    Item {
        id: progress

        x: 28
        y: words.y + words.height + root.slack
        width: root.innerWidth
        height: 95

        Accessible.role: Accessible.ProgressBar
        Accessible.name: "Track progress"

        Row {
            height: 64
            spacing: 3

            Repeater {
                model: root.wave

                Rectangle {
                    required property int index
                    required property int modelData

                    anchors.verticalCenter: parent.verticalCenter
                    width: (progress.width - 57 * 3) / 58
                    height: modelData
                    radius: 2
                    color: index / 58 < root.media.progress
                        ? root.theme.accent
                        : root.theme.track
                }
            }
        }

        MouseArea {
            width: parent.width
            height: 64
            enabled: root.media.canSeek
            cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
            onClicked: mouse => root.media.seekTo(mouse.x / width)
        }

        Label {
            y: 72
            theme: root.theme
            color: root.theme.textMuted
            text: root.media.formatTime(root.media.position)
            tabular: true
        }

        Label {
            y: 72
            anchors.horizontalCenter: parent.horizontalCenter
            theme: root.theme
            color: root.theme.textMuted
            text: root.media.available ? root.media.identity : ""
        }

        Label {
            y: 72
            anchors.right: parent.right
            theme: root.theme
            color: root.theme.textMuted
            text: root.media.formatTime(root.media.duration)
            tabular: true
        }
    }

    Item {
        id: controls

        x: 28
        y: root.designHeight - 28 - height
        width: root.innerWidth
        height: 64

        Row {
            anchors.verticalCenter: parent.verticalCenter
            spacing: (parent.width - 4 * 48 - 112) / 4

            IconButton {
                anchors.verticalCenter: parent.verticalCenter
                label: "Shuffle"
                path: "M3 7h4l10 10h4M3 17h4l3-3M14 10l3-3h4M18 4l3 3-3 3M18 14l3 3-3 3"
                enabled: root.media.canShuffle
                color: root.media.shuffled ? root.theme.selected : "transparent"
                iconColor: root.media.shuffled ? root.theme.accent : root.theme.textMuted
                onClicked: root.media.toggleShuffle()
            }

            IconButton {
                anchors.verticalCenter: parent.verticalCenter
                label: "Previous track"
                path: "M6 5v14M19 5v14L9 12z"
                filled: true
                iconSize: 26
                iconColor: root.theme.text
                enabled: root.media.player?.canGoPrevious ?? false
                onClicked: root.media.previous()
            }

            IconButton {
                width: 112
                height: 64
                radius: 14
                color: root.theme.accent
                iconColor: root.theme.onAccent
                iconSize: 28
                label: root.media.playing ? "Pause" : "Play"
                path: root.media.playing ? "M8 5v14M16 5v14" : "M7 4v16l13-8z"
                filled: !root.media.playing
                strokeWidth: root.media.playing ? 4 : 1.8
                enabled: root.media.player?.canTogglePlaying ?? false
                onClicked: root.media.toggle()
            }

            IconButton {
                anchors.verticalCenter: parent.verticalCenter
                label: "Next track"
                path: "M18 5v14M5 5v14l10-7z"
                filled: true
                iconSize: 26
                iconColor: root.theme.text
                enabled: root.media.player?.canGoNext ?? false
                onClicked: root.media.next()
            }

            IconButton {
                anchors.verticalCenter: parent.verticalCenter
                label: root.media.repeatTrack ? "Repeat track"
                    : root.media.repeating ? "Repeat playlist" : "Repeat off"
                path: "M4 11V9a3 3 0 0 1 3-3h13M17 3l3 3-3 3M20 13v2a3 3 0 0 1-3 3H4M7 21l-3-3 3-3"
                enabled: root.media.canRepeat
                color: root.media.repeating ? root.theme.selected : "transparent"
                iconColor: root.media.repeating ? root.theme.accent : root.theme.textMuted
                onClicked: root.media.toggleRepeat()

                Label {
                    anchors.centerIn: parent
                    visible: root.media.repeatTrack
                    theme: root.theme
                    color: root.theme.accent
                    text: "1"
                    size: 14
                    weight: 600
                    lineHeight: 1
                }
            }
        }
    }
}
