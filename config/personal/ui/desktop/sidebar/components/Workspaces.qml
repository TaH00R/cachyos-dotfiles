import QtQuick
import Quickshell
import Quickshell.Hyprland

Rectangle {
    id: root

    required property var theme

    property int count: 5
    property int itemSize: 26
    property int appIconSize: 15
    property int spacing: 2
    property int padding: 3
    property int maxIcons: 3

    property real scrollAccumulator: 0

    readonly property int activeWorkspace:
        Math.max(1, Hyprland.focusedWorkspace?.id || 1)

    readonly property int groupOffset:
        Math.floor((activeWorkspace - 1) / count) * count

    readonly property int activeIndex:
        activeWorkspace - groupOffset - 1

    implicitWidth: itemSize + padding * 2
    implicitHeight: workspaceColumn.implicitHeight + padding * 2

    radius: width / 2
    color: theme.surface

    function switchWorkspace(id) {
    const workspace = Math.max(1, id)

    Hyprland.dispatch(
        "hl.dsp.focus({ workspace = " + workspace + " })"
    )
}

    function resolveIcon(appId) {
        const aliases = {
            "com.microsoft.vscode": [
                "visual-studio-code",
                "code",
                "vscode",
                "com.microsoft.VSCode"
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
            "org.kde.dolphin": [
                "dolphin",
                "system-file-manager"
            ],
            "kitty": [
                "kitty",
                "utilities-terminal"
            ],
            "spotify-player": [
                "spotify",
                "spotify-client"
            ],
            "spotify": [
                "spotify",
                "com.spotify.Client"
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

        return Quickshell.iconPath("application-x-executable")
    }

    Rectangle {
        id: indicator

        readonly property var targetItem:
            workspaceRepeater.itemAt(root.activeIndex)

        x: root.padding
        y: root.padding + (targetItem?.y || 0)

        width: root.itemSize
        height: targetItem?.height || root.itemSize

        radius: width / 2
        color: root.theme.accent

        Behavior on y {
            NumberAnimation {
                duration: root.theme.animationNormal
                easing.type: Easing.OutCubic
            }
        }

        Behavior on height {
            NumberAnimation {
                duration: root.theme.animationNormal
                easing.type: Easing.OutCubic
            }
        }
    }

    Column {
        id: workspaceColumn

        x: root.padding
        y: root.padding

        spacing: root.spacing

        Repeater {
            id: workspaceRepeater

            model: root.count

            delegate: Item {
                id: workspace

                required property int index

                readonly property int workspaceId:
                    root.groupOffset + index + 1

                readonly property bool isActive:
                    workspaceId === root.activeWorkspace

                readonly property var workspaceObject:
                    Hyprland.workspaces.values.find(
                        ws => ws.id === workspaceId
                    ) || null

                readonly property var applications: {
                    const windows =
                        workspaceObject?.toplevels.values || []

                    const result = []
                    const seen = new Set()

                    for (const window of windows) {
                        const appId =
                            window.wayland?.appId
                            || window.lastIpcObject?.class
                            || "application-x-executable"

                        const key = appId.toLowerCase()

                        if (!seen.has(key)) {
                            seen.add(key)
                            result.push(appId)
                        }
                    }

                    return result
                }

                readonly property bool occupied:
                    applications.length > 0

                readonly property int hiddenIcons:
                    Math.max(
                        0,
                        applications.length - root.maxIcons
                    )

                width: root.itemSize

                height: isActive
                        ? Math.max(
                            root.itemSize,
                            workspaceItems.implicitHeight + 12
                        )
                        : root.itemSize

                Behavior on height {
                    NumberAnimation {
                        duration: root.theme.animationNormal
                        easing.type: Easing.OutCubic
                    }
                }

                Rectangle {
                    anchors.fill: parent

                    radius: width / 2

                    color: mouse.containsMouse && !workspace.isActive
                           ? root.theme.hover
                           : "transparent"

                    Behavior on color {
                        ColorAnimation {
                            duration: root.theme.animationFast
                        }
                    }
                }

                Column {
                    id: workspaceItems

                    anchors.centerIn: parent

                    spacing: 4

                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter

                        text: workspace.isActive || workspace.occupied
                              ? workspace.workspaceId
                              : "·"

                        color: workspace.isActive
                               ? root.theme.accentForeground
                               : workspace.occupied
                                 ? root.theme.foreground
                                 : root.theme.muted

                        font.pixelSize: 11
                        font.weight: Font.DemiBold

                        Behavior on color {
                            ColorAnimation {
                                duration: root.theme.animationFast
                            }
                        }
                    }

                    Repeater {
                        model: workspace.isActive
                               ? workspace.applications.slice(
                                   0,
                                   root.maxIcons
                               )
                               : []

                        delegate: Image {
                            required property string modelData

                            anchors.horizontalCenter:
                                parent.horizontalCenter

                            width: root.appIconSize
                            height: root.appIconSize

                            source: root.resolveIcon(modelData)

                            sourceSize.width: root.appIconSize * 2
                            sourceSize.height: root.appIconSize * 2

                            fillMode: Image.PreserveAspectFit

                            smooth: true
                            mipmap: true
                            asynchronous: true
                        }
                    }

                    Text {
                        anchors.horizontalCenter:
                            parent.horizontalCenter

                        visible: workspace.isActive
                                 && workspace.hiddenIcons > 0

                        text: "+" + workspace.hiddenIcons

                        color: root.theme.accentForeground
                        font.pixelSize: 9
                    }
                }

                MouseArea {
                    id: mouse

                    anchors.fill: parent

                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor

                    onClicked: root.switchWorkspace(
                        workspace.workspaceId
                    )
                }
            }
        }
    }

    Timer {
    id: scrollCooldown

    interval: 180
    repeat: false
}

Timer {
    id: scrollReset

    interval: 250
    repeat: false

    onTriggered: root.scrollAccumulator = 0
}

WheelHandler {
    target: null

    acceptedDevices: PointerDevice.Mouse
                     | PointerDevice.TouchPad

    onWheel: event => {
        event.accepted = true

        if (scrollCooldown.running)
            return

        const smooth = event.pixelDelta.y !== 0

        const delta = smooth
                      ? event.pixelDelta.y
                      : event.angleDelta.y

        if (delta === 0)
            return

        root.scrollAccumulator += delta

        scrollReset.restart()

        const threshold = smooth ? 35 : 120

        if (Math.abs(root.scrollAccumulator) < threshold)
            return

        const direction =
            root.scrollAccumulator > 0 ? -1 : 1

        root.scrollAccumulator = 0

        root.switchWorkspace(
            root.activeWorkspace + direction
        )

        scrollCooldown.restart()
    }
}
}