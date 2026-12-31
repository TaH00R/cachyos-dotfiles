//@ pragma AppId personal-highlight

import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Io
import Quickshell.Wayland
import "shared" as Shared

// A ring around the pointer, and a ripple for every click. Clicks go through it.
ShellRoot {
    id: root

    readonly property color ink: Shared.AdaptiveTheme.accent
    signal clicked()

    function stop() {
        Quickshell.execDetached(["hyprctl", "eval", "hl.unbind('mouse:272')"])
        Qt.quit()
    }

    IpcHandler {
        target: "highlight"
        function stop(): void { root.stop() }
    }

    GlobalShortcut {
        appid: "personal"
        name: "click"
        onPressed: root.clicked()
    }

    Component.onCompleted: Quickshell.execDetached(["hyprctl", "eval",
        "hl.bind('mouse:272', hl.dsp.global('personal:click'), { non_consuming = true, ignore_mods = true })"])

    Variants {
        model: Quickshell.screens

        PanelWindow {
            id: window

            required property var modelData

            screen: modelData
            color: "transparent"
            anchors { top: true; bottom: true; left: true; right: true }
            exclusionMode: ExclusionMode.Ignore
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.namespace: "personal-overlay"
            mask: Region {}

            Pointer { id: spot; screen: window.modelData }

            Rectangle {
                visible: spot.known && spot.inside
                x: spot.x - width / 2; y: spot.y - height / 2
                width: 54; height: 54; radius: 27
                color: Qt.alpha(root.ink, 0.22)
                border { width: 2; color: Qt.alpha(root.ink, 0.8) }
            }

            Rectangle {
                id: ripple
                property real t: 1
                visible: t < 1
                width: 54 + 70 * t; height: width; radius: width / 2
                color: "transparent"
                border { width: 4; color: Qt.alpha(root.ink, 1 - t) }
                NumberAnimation on t { id: spread; running: false; from: 0; to: 1; duration: 420; easing.type: Easing.OutCubic }
            }

            Connections {
                target: root
                function onClicked() {
                    if (!spot.inside)
                        return
                    ripple.x = Qt.binding(() => spot.x - ripple.width / 2)
                    ripple.y = Qt.binding(() => spot.y - ripple.height / 2)
                    spread.restart()
                }
            }
        }
    }
}
