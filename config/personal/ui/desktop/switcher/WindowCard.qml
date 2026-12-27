import QtQuick
import Quickshell
import Quickshell.Wayland

Rectangle {
    id: root

    required property var palette
    required property var toplevel
    required property bool selected

    signal chosen()

    width: palette.cardWidth
    height: palette.cardHeight

    radius: palette.cardRadius

    color: selected
           ? palette.selectedSurface
           : mouse.containsMouse
             ? palette.surface
             : palette.mantle

    border.width: selected ? 2 : 1

    border.color: selected
                  ? palette.accent
                  : mouse.containsMouse
                    ? palette.hover
                    : palette.divider

    function resolveIcon(appId) {
        const aliases = {
            "com.microsoft.vscode": [
                "visual-studio-code",
                "code",
                "vscode"
            ],
            "brave-browser": [
                "brave-browser",
                "brave"
            ],
            "discord": [
                "discord",
                "com.discordapp.Discord"
            ],
            "org.mozilla.firefox": [
                "firefox"
            ],
            "com.spotify.client": [
                "spotify"
            ],
            "kitty": [
                "kitty",
                "utilities-terminal"
            ],
            "org.kde.dolphin": [
                "dolphin"
            ]
        }

        const entry = DesktopEntries.heuristicLookup(appId)

        const candidates = [
            entry?.icon,
            ...(aliases[appId.toLowerCase()] || []),
            appId,
            appId.toLowerCase()
        ]

        for (const candidate of candidates) {
            if (!candidate)
                continue

            if (candidate.startsWith("/"))
                return "file://" + candidate

            const path = Quickshell.iconPath(candidate, true)

            if (path)
                return path
        }

        return Quickshell.iconPath(
            "application-x-executable"
        )
    }

    readonly property string appIcon: resolveIcon(
        toplevel?.appId || "application-x-executable"
    )

    Rectangle {
        id: preview

        anchors {
            top: parent.top
            left: parent.left
            right: parent.right

            margins: 9
        }

        height: root.height - 50

        radius: root.palette.previewRadius
        color: root.palette.crust

        clip: true

        Image {
            anchors.centerIn: parent

            width: 42
            height: 42

            source: root.appIcon

            visible: !capture.hasContent

            fillMode: Image.PreserveAspectFit

            smooth: true
            mipmap: true

            opacity: 0.85
        }

        ScreencopyView {
            id: capture

            anchors.centerIn: parent

            captureSource: root.toplevel

            live: false
            paintCursor: false

            constraintSize: Qt.size(
                preview.width,
                preview.height
            )

            visible: hasContent
        }
    }

    Row {
        anchors {
            left: parent.left
            right: parent.right
            bottom: parent.bottom

            leftMargin: 12
            rightMargin: 12
            bottomMargin: 12
        }

        spacing: 8

        Image {
            width: 18
            height: 18

            source: root.appIcon

            fillMode: Image.PreserveAspectFit

            smooth: true
            mipmap: true
        }

        Text {
            width: Math.max(
                0,
                parent.width - 26
            )

            anchors.verticalCenter: parent.verticalCenter

            text: root.toplevel?.title
                  || root.toplevel?.appId
                  || "Unknown window"

            color: root.selected
                   ? root.palette.foreground
                   : root.palette.muted

            font.family: root.palette.fontFamily
            font.pixelSize: 11

            font.weight: root.selected
                         ? Font.DemiBold
                         : Font.Normal

            elide: Text.ElideRight

            Behavior on color {
                ColorAnimation {
                    duration: root.palette.animationFast
                }
            }
        }
    }

    MouseArea {
        id: mouse

        anchors.fill: parent

        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor

        onClicked: root.chosen()
    }

    Behavior on color {
        ColorAnimation {
            duration: root.palette.animationFast
        }
    }

    Behavior on border.color {
        ColorAnimation {
            duration: root.palette.animationFast
        }
    }
}