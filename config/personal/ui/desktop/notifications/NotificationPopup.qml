import QtQuick
import Quickshell
import Quickshell.Wayland

PanelWindow {
    id: root

    required property var palette
    required property var engine
    required property var entries

    property int countdownRevision: 0

    anchors {
        top: true
        right: true
    }

    margins {
        top: root.palette.screenMargin
        right: root.palette.screenMargin
    }

    implicitWidth: root.palette.popupWidth

    // A fixed height, so cards glide without the window resizing around
    // them. The mask lets clicks through everywhere but the cards.
    implicitHeight:
        (root.screen?.height || 1080)
        - root.palette.screenMargin * 2

    mask: Region {
        item: cardArea
    }

    // Stay up long enough for the last card to leave.
    visible: root.entries.length > 0 || linger.running

    onEntriesChanged: {
        if (root.entries.length > 0)
            linger.stop()
        else
            linger.restart()
    }

    color: "transparent"

    exclusionMode: ExclusionMode.Ignore

    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "personal-notifications"
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None

    Timer {
        id: linger
        interval: 350
    }

    Item {
        id: cardArea

        width: parent.width
        height: Math.min(stack.contentHeight, stack.height)
    }

    ListView {
        id: stack

        anchors.fill: parent

        spacing: root.palette.popupSpacing

        interactive: contentHeight > height
        boundsBehavior: Flickable.StopAtBounds

        // Keeps a card in place while others come and go.
        model: ScriptModel {
            values: root.entries
            objectProp: "id"
        }

        delegate: NotificationCard {
            required property var modelData

            palette: root.palette
            engine: root.engine
            entry: modelData

            countdownRevision: root.countdownRevision
        }

        add: Transition {
            NumberAnimation {
                property: "opacity"
                from: 0
                to: 1
                duration: 200
                easing.type: Easing.OutCubic
            }

            NumberAnimation {
                property: "x"
                from: 48
                to: 0
                duration: 340
                easing.type: Easing.OutQuint
            }
        }

        remove: Transition {
            NumberAnimation {
                property: "opacity"
                to: 0
                duration: 180
                easing.type: Easing.InCubic
            }

            NumberAnimation {
                property: "x"
                to: 48
                duration: 240
                easing.type: Easing.InCubic
            }
        }

        displaced: Transition {
            NumberAnimation {
                property: "y"
                duration: 300
                easing.type: Easing.OutQuint
            }

            // Finishes an entrance that a newer card interrupted.
            NumberAnimation {
                property: "opacity"
                to: 1
                duration: 120
            }

            NumberAnimation {
                property: "x"
                to: 0
                duration: 200
                easing.type: Easing.OutCubic
            }
        }
    }
}
