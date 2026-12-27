import QtQuick
import Quickshell
import Quickshell.Wayland
import "components"

Scope {
    Theme {
        id: theme
    }

    PanelWindow {
        id: panel

        anchors {
            left: true
            top: true
            bottom: true
        }

        implicitWidth: theme.barWidth + theme.cornerSize
        exclusiveZone: theme.barWidth

        color: "transparent"

        WlrLayershell.layer: WlrLayer.Top
        WlrLayershell.namespace: "personal-sidebar"

        mask: Region {
            item: sidebar
        }

        Bar {
            id: sidebar

            theme: theme
            panelWindow: panel

            anchors {
                top: parent.top
                bottom: parent.bottom
                left: parent.left
            }

            width: theme.barWidth
        }

        Corner {
            anchors {
                top: sidebar.top
                left: sidebar.right
            }

            width: theme.cornerSize
            height: theme.cornerSize

            fillColor: theme.background
        }

        Corner {
            anchors {
                bottom: sidebar.bottom
                left: sidebar.right
            }

            width: theme.cornerSize
            height: theme.cornerSize

            fillColor: theme.background
            inverted: true
        }
    }
}