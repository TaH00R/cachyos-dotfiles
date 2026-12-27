import QtQuick
import QtQuick.Layouts
import QtQuick.Shapes
import Quickshell
import Quickshell.Hyprland
import "components"

Rectangle {
    id: root

    required property var theme
    required property var panelWindow

    color: theme.background

    ColumnLayout {
        id: sidebarLayout

        anchors.fill: parent
        anchors.margins: root.theme.padding

        spacing: root.theme.spacing

        Item {
            id: launcherButton

            Layout.fillWidth: true
            Layout.preferredHeight: 28

            Rectangle {
                anchors.fill: parent

                radius: 8

                color: launcherMouse.pressed
                       ? root.theme.pressed
                       : launcherMouse.containsMouse
                         ? root.theme.hover
                         : "transparent"

                Behavior on color {
                    ColorAnimation {
                        duration: root.theme.animationFast
                    }
                }
            }

            // The CachyOS mark (24 × 24 units), in the theme's accent colour.
            Shape {
                id: cachyLogo

                anchors.centerIn: parent

                width: 24
                height: 24

                preferredRendererType: Shape.CurveRenderer

                ShapePath {
                    strokeWidth: -1
                    fillColor: root.theme.accent

                    PathSvg {
                        path: "M5.301 2.646 0 11.771l5.541 9.583h11.486l2.904-5.017H8.102l-2.56-4.429L8.067 7.54h6.063l2.83-4.893Z"
                              + "M20.058 4.12a.748.748 0 0 0 0 1.496.748.748 0 0 0 0-1.496"
                              + "m-1.983 4.303a1.45 1.45 0 0 0 0 2.9 1.45 1.45 0 0 0 0-2.9"
                              + "m4.02 3.98a1.904 1.904 0 0 0 0 3.809 1.904 1.904 0 0 0 0-3.81"
                    }

                    Behavior on fillColor {
                        ColorAnimation {
                            duration: root.theme.animationNormal
                        }
                    }
                }

                scale: launcherMouse.pressed
                       ? 0.8
                       : launcherMouse.containsMouse
                         ? 1.0
                         : 0.92

                Behavior on scale {
                    NumberAnimation {
                        duration: root.theme.animationFast
                        easing.type: Easing.OutCubic
                    }
                }
            }

            MouseArea {
                id: launcherMouse

                anchors.fill: parent

                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor

                acceptedButtons: Qt.LeftButton

                onClicked: {
                    Quickshell.execDetached([
                        "bash",
                        "-c",
                        "$HOME/.config/personal/scripts/launcher"
                    ])
                }
            }
        }

        Workspaces {
            id: workspaceGroup

            Layout.alignment: Qt.AlignHCenter

            theme: root.theme
        }

        Item {
            id: windowTitle

            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumHeight: 0

            clip: true

            Text {
                anchors.centerIn: parent

                width: Math.max(
                    0,
                    parent.height - 8
                )

                rotation: -90

                text: Hyprland.activeToplevel?.title
                      || "Desktop"

                color: root.theme.muted

                font.family: root.theme.fontFamily
                font.pixelSize: 11
                font.weight: Font.Medium

                horizontalAlignment: Text.AlignHCenter

                elide: Text.ElideRight

                visible: parent.height >= 24
            }
        }

        Tray {
            id: tray

            Layout.alignment: Qt.AlignHCenter

            Layout.preferredWidth: implicitWidth
            Layout.preferredHeight: implicitHeight

            Layout.minimumHeight: collapsedHeight
            Layout.maximumHeight: maxHeight

            theme: root.theme
            panelWindow: root.panelWindow

            maxHeight: Math.max(
                collapsedHeight,
                sidebarLayout.height
                - launcherButton.height
                - workspaceGroup.height
                - notificationButton.height
                - clockGroup.height
                - statusGroup.height
                - powerButton.height
                - sidebarLayout.spacing * 7
                - 12
            )
        }

        NotificationButton {
            id: notificationButton

            Layout.alignment: Qt.AlignHCenter

            theme: root.theme
        }

        Clock {
            id: clockGroup

            Layout.alignment: Qt.AlignHCenter

            theme: root.theme
        }

        StatusIcons {
            id: statusGroup

            Layout.alignment: Qt.AlignHCenter

            theme: root.theme
        }

        PowerButton {
            id: powerButton

            Layout.alignment: Qt.AlignHCenter

            theme: root.theme
        }
    }
}