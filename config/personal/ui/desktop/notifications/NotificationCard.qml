import QtQuick
import QtQuick.Layouts
import Quickshell

Item {
    id: root

    required property var palette
    required property var engine
    required property var entry

    property int countdownRevision: 0

    readonly property var notification:
        entry?.notification || null

    readonly property bool critical:
        entry?.critical || false

    readonly property color accentColor:
        critical
        ? palette.danger
        : palette.accent

    readonly property real progress: {
        root.countdownRevision

        if (!root.entry
            || root.entry.duration <= 0)
            return 0

        const current =
            root.engine.activeNotifications.find(
                item => item.id === root.entry.id
            )

        if (!current)
            return 0

        return Math.max(
            0,
            Math.min(
                1,
                current.remaining / current.duration
            )
        )
    }

    // Kept here so the text stays put while a closed card slides away.
    property string appName: ""
    property string summary: ""
    property string body: ""
    property string image: ""
    property string icon: ""

    // The app's buttons. "default" is what a click on the card does.
    property var buttons: []

    // How far the card has been swiped to the right.
    property real swiped: 0

    function takeSnapshot() {
        if (!notification)
            return

        appName = notification.appName || "System"
        summary = notification.summary || ""
        body = notification.body || ""
        image = notification.image || ""
        icon = resolveIcon()

        buttons = (notification.actions || [])
            .filter(action => action.identifier !== "default" && action.text)
            .slice(0, 3)
            .map(action => ({
                identifier: action.identifier,
                text: action.text
            }))
    }

    function release(velocity) {
        if (swiped > 90 || (velocity > 500 && swiped > 12))
            swipeOut.start()
        else
            settle.start()
    }

    NumberAnimation {
        id: settle

        target: root
        property: "swiped"
        to: 0

        duration: 260
        easing.type: Easing.OutBack
        easing.overshoot: 1.1
    }

    NumberAnimation {
        id: swipeOut

        target: root
        property: "swiped"
        to: root.width + 40

        duration: 180
        easing.type: Easing.OutCubic

        onFinished: {
            if (root.entry)
                root.engine.dismiss(root.entry.id)
        }
    }

    Timer {
        id: wheelEnd
        interval: 140
        onTriggered: root.release(0)
    }

    onNotificationChanged: takeSnapshot()

    Component.onCompleted: takeSnapshot()

    Connections {
        target: root.notification

        function onSummaryChanged() { root.takeSnapshot() }
        function onBodyChanged() { root.takeSnapshot() }
        function onImageChanged() { root.takeSnapshot() }
    }

    width: palette.popupWidth
    height: card.implicitHeight

    function resolveIcon() {
        if (!notification)
            return Quickshell.iconPath(
                "dialog-information"
            )

        const icon =
            notification.appIcon || ""

        if (icon.startsWith("/"))
            return "file://" + icon

        if (icon.startsWith("file:")
            || icon.startsWith("image:"))
            return icon

        if (icon) {
            const path = Quickshell.iconPath(
                icon,
                true
            )

            if (path)
                return path
        }

        const desktopEntry =
            notification.desktopEntry || ""

        if (desktopEntry) {
            const desktop =
                DesktopEntries.heuristicLookup(
                    desktopEntry
                )

            if (desktop?.icon) {
                const path =
                    Quickshell.iconPath(
                        desktop.icon,
                        true
                    )

                if (path)
                    return path
            }
        }

        return Quickshell.iconPath(
            "dialog-information"
        )
    }

    Component.onDestruction: {
        if (engine && entry)
            engine.setHovered(
                entry.id,
                false
            )
    }

    HoverHandler {
        id: hover

        acceptedDevices:
            PointerDevice.Mouse
            | PointerDevice.TouchPad

        onHoveredChanged: {
            if (root.entry) {
                root.engine.setHovered(
                    root.entry.id,
                    hovered
                )
            }
        }
    }

    Rectangle {
        id: card

        width: parent.width
        x: root.swiped
        opacity: 1 - Math.min(1, root.swiped / root.width) * 0.8

        implicitHeight: Math.max(48, content.implicitHeight + 20)
        height: implicitHeight

        radius: root.palette.popupRadius
        color: Qt.alpha(root.palette.popupBackground, 0.97)

        border.width: 1
        border.color: root.critical
                      ? root.palette.danger
                      : root.palette.translucentBorder

        MouseArea {
            anchors.fill: parent

            cursorShape: Qt.PointingHandCursor

            onClicked: {
                if (root.entry)
                    root.engine.activate(root.entry.id)
            }
        }

        DragHandler {
            id: drag

            target: null
            yAxis.enabled: false
            enabled: !swipeOut.running

            onActiveTranslationChanged: {
                if (active)
                    root.swiped = Math.max(0, activeTranslation.x)
            }

            onActiveChanged: {
                if (active)
                    settle.stop()
                else
                    root.release(centroid.velocity.x)
            }
        }

        // The same, with two fingers on a touchpad.
        WheelHandler {
            acceptedDevices: PointerDevice.TouchPad
            orientation: Qt.Horizontal
            target: null
            enabled: !swipeOut.running

            onWheel: event => {
                settle.stop()
                root.swiped = Math.max(
                    0,
                    root.swiped + (event.pixelDelta.x
                                   || event.angleDelta.x / 4)
                )
                wheelEnd.restart()
            }
        }

        RowLayout {
            id: content

            anchors {
                left: parent.left
                right: parent.right
                verticalCenter: parent.verticalCenter

                leftMargin: 12
                rightMargin: 12
            }

            spacing: 11

            Image {
                Layout.preferredWidth: 26
                Layout.preferredHeight: 26
                Layout.alignment: Qt.AlignVCenter

                source: artwork.status === Image.Ready
                        ? root.image
                        : root.icon

                sourceSize.width: 64
                sourceSize.height: 64

                fillMode: Image.PreserveAspectFit

                smooth: true
                mipmap: true

                // Shows the notification's own picture once it has loaded.
                Image {
                    id: artwork

                    visible: false
                    source: root.image

                    sourceSize.width: 64
                    sourceSize.height: 64
                }
            }

            ColumnLayout {
                Layout.fillWidth: true

                spacing: 1

                RowLayout {
                    Layout.fillWidth: true

                    spacing: 8

                    Text {
                        Layout.fillWidth: true

                        text: root.summary || root.appName

                        color: root.palette.foreground

                        font.family: root.palette.fontFamily
                        font.pixelSize: 12
                        font.weight: Font.DemiBold

                        textFormat: Text.PlainText
                        elide: Text.ElideRight
                    }

                    // The app name gives way to a close button on hover.
                    Item {
                        Layout.preferredWidth: Math.max(
                            16,
                            appLabel.width
                        )
                        Layout.preferredHeight: 16

                        Text {
                            id: appLabel

                            anchors {
                                right: parent.right
                                verticalCenter: parent.verticalCenter
                            }

                            width: Math.min(implicitWidth, 90)

                            text: root.summary ? root.appName : ""

                            color: root.critical
                                   ? root.palette.danger
                                   : root.palette.muted

                            font.family: root.palette.fontFamily
                            font.pixelSize: 10

                            textFormat: Text.PlainText
                            elide: Text.ElideRight

                            opacity: hover.hovered ? 0 : 1

                            Behavior on opacity {
                                NumberAnimation {
                                    duration: root.palette.animationFast
                                }
                            }
                        }

                        Text {
                            anchors {
                                right: parent.right
                                verticalCenter: parent.verticalCenter
                            }

                            text: "×"

                            color: closeMouse.containsMouse
                                   ? root.palette.foreground
                                   : root.palette.muted

                            font.pixelSize: 17

                            opacity: hover.hovered ? 1 : 0

                            Behavior on opacity {
                                NumberAnimation {
                                    duration: root.palette.animationFast
                                }
                            }
                        }

                        MouseArea {
                            id: closeMouse

                            anchors {
                                right: parent.right
                                verticalCenter: parent.verticalCenter
                                rightMargin: -8
                            }

                            width: 30
                            height: 28

                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor

                            onClicked: {
                                if (root.entry)
                                    root.engine.dismiss(root.entry.id)
                            }
                        }
                    }
                }

                Text {
                    Layout.fillWidth: true

                    visible: text.length > 0

                    text: root.body

                    color: root.palette.secondary

                    font.family: root.palette.fontFamily
                    font.pixelSize: 11

                    textFormat: Text.PlainText
                    wrapMode: Text.Wrap

                    // Hold the pointer over a card to read the rest.
                    maximumLineCount: hover.hovered ? 6 : 2
                    elide: Text.ElideRight
                }

                Flow {
                    Layout.fillWidth: true
                    Layout.topMargin: 6

                    visible: root.buttons.length > 0
                    spacing: 6

                    Repeater {
                        model: root.buttons

                        delegate: Rectangle {
                            id: button

                            required property var modelData

                            width: Math.min(140, buttonText.implicitWidth + 20)
                            height: 24
                            radius: 12

                            color: buttonMouse.containsMouse
                                   ? Qt.alpha(root.accentColor, 0.28)
                                   : Qt.alpha(root.accentColor, 0.14)

                            Text {
                                id: buttonText

                                anchors.centerIn: parent
                                width: Math.min(implicitWidth, 120)

                                text: button.modelData.text
                                color: root.accentColor

                                font.family: root.palette.fontFamily
                                font.pixelSize: 11
                                font.weight: Font.Medium

                                textFormat: Text.PlainText
                                elide: Text.ElideRight
                            }

                            MouseArea {
                                id: buttonMouse

                                anchors.fill: parent

                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor

                                onClicked: {
                                    if (root.entry)
                                        root.engine.runAction(
                                            root.entry.id,
                                            button.modelData.identifier
                                        )
                                }
                            }
                        }
                    }
                }
            }
        }

        // Time left, as a hairline along the bottom edge.
        Rectangle {
            anchors {
                left: parent.left
                bottom: parent.bottom

                leftMargin: root.palette.popupRadius
                bottomMargin: 1
            }

            width: (parent.width - root.palette.popupRadius * 2)
                   * root.progress
            height: 1.5

            radius: 1

            visible: root.entry?.duration > 0

            color: root.accentColor
            opacity: 0.7
        }

        Behavior on height {
            NumberAnimation {
                duration: root.palette.animationFast
                easing.type: Easing.OutCubic
            }
        }
    }
}
