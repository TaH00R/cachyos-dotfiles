import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import Quickshell
import Quickshell.Wayland
import "../shared" as AdaptiveColors

PanelWindow {
    id: root

    required property var palette
    required property var engine

    property bool opened: false

    property double currentTime: Date.now()

    anchors {
        left: true
        bottom: true
    }

    margins {
        left: 52
        bottom: 12
    }

    implicitWidth:
        palette.centreWidth

    implicitHeight: Math.min(
        palette.centreHeight,
        (root.screen?.height || 1080) - 48
    )

    visible: opened

    color: "transparent"

    exclusionMode:
        ExclusionMode.Ignore

    WlrLayershell.layer:
        WlrLayer.Overlay

    WlrLayershell.namespace:
        "personal-notification-centre"

    WlrLayershell.keyboardFocus:
        opened
        ? WlrKeyboardFocus.OnDemand
        : WlrKeyboardFocus.None

    onOpenedChanged: {
        if (opened) {
            currentTime = Date.now()

            engine.markRead()

            entrance.restart()

            keyboardArea.forceActiveFocus()
        }
    }

    Timer {
        interval: 30000

        running: root.opened
        repeat: true

        onTriggered: {
            root.currentTime = Date.now()
        }
    }

    function formatTime(timestamp, now) {
        const elapsed = Math.max(
            0,
            now - timestamp
        )

        const minutes = Math.floor(
            elapsed / 60000
        )

        if (minutes < 1)
            return "Now"

        if (minutes < 60)
            return minutes + "m"

        const hours = Math.floor(
            minutes / 60
        )

        if (hours < 24)
            return hours + "h"

        return Math.floor(
            hours / 24
        ) + "d"
    }

    function resolveIcon(name) {
        if (name && name.startsWith("/"))
            return "file://" + name

        if (name && name.startsWith("file:"))
            return name

        if (name && name.startsWith("image:"))
            return name

        if (name) {
            const path = Quickshell.iconPath(
                name,
                true
            )

            if (path)
                return path
        }

        return Quickshell.iconPath(
            "dialog-information"
        )
    }

    Item {
        id: keyboardArea

        anchors.fill: parent

        focus: true

        Keys.onEscapePressed: {
            root.opened = false
        }

        Rectangle {
            id: panel

            anchors.fill: parent

            radius:
                root.palette.centreRadius

            color:
                root.palette.centreBackground

            border.width: 1

            border.color:
                root.palette.translucentBorder

            clip: true

            ColumnLayout {
                anchors.fill: parent

                anchors.margins:
                    root.palette.padding

                spacing: 12

                RowLayout {
                    Layout.fillWidth: true

                    spacing: 6

                    Text {
                        Layout.fillWidth: true

                        text: "Notifications"

                        color:
                            root.palette.foreground

                        font.family:
                            root.palette.fontFamily

                        font.pixelSize: 15

                        font.weight:
                            Font.DemiBold
                    }

                    ControlButton {
                        glyph:
                            root.engine.doNotDisturb
                            ? "bell-off"
                            : "bell"

                        active:
                            root.engine.doNotDisturb

                        onClicked:
                            root.engine.toggleDnd()
                    }

                    ControlButton {
                        glyph: "trash"

                        onClicked: {
                            root.engine.dismissAll()

                            root.engine.clearHistory()
                        }
                    }

                    ControlButton {
                        glyph: "close"

                        onClicked:
                            root.opened = false
                    }
                }

                Rectangle {
                    Layout.fillWidth: true

                    Layout.preferredHeight: 1

                    color: Qt.alpha(AdaptiveColors.AdaptiveTheme.divider, 0.53)
                }

                Item {
                    Layout.fillWidth: true
                    Layout.fillHeight: true

                    Column {
                        anchors.centerIn: parent

                        spacing: 12

                        visible:
                            root.engine.history.length
                            === 0

                        Canvas {
                            anchors.horizontalCenter:
                                parent.horizontalCenter

                            width: 38
                            height: 38

                            onPaint: {
                                const ctx =
                                    getContext("2d")

                                ctx.clearRect(
                                    0,
                                    0,
                                    width,
                                    height
                                )

                                ctx.strokeStyle =
                                    root.palette.subtle

                                ctx.lineWidth = 1.8

                                ctx.lineCap =
                                    "round"

                                ctx.lineJoin =
                                    "round"

                                ctx.beginPath()

                                ctx.moveTo(10, 16)

                                ctx.bezierCurveTo(
                                    10, 3,
                                    28, 3,
                                    28, 16
                                )

                                ctx.lineTo(28, 23)

                                ctx.lineTo(33, 28)

                                ctx.lineTo(5, 28)

                                ctx.lineTo(10, 23)

                                ctx.closePath()

                                ctx.moveTo(15, 32)

                                ctx.quadraticCurveTo(
                                    19, 38,
                                    23, 32
                                )

                                ctx.stroke()
                            }
                        }

                        Text {
                            anchors.horizontalCenter:
                                parent.horizontalCenter

                            text:
                                "No notifications"

                            color:
                                root.palette.muted

                            font.family:
                                root.palette.fontFamily

                            font.pixelSize: 12
                        }
                    }

                    ListView {
                        id: historyView

                        anchors.fill: parent

                        model:
                            root.engine.history

                        visible: count > 0

                        spacing: 5

                        clip: true

                        boundsBehavior:
                            Flickable.StopAtBounds

                        maximumFlickVelocity: 1800

                        flickDeceleration: 2200

                        ScrollBar.vertical: ScrollBar {
                            policy:
                                ScrollBar.AsNeeded

                            width: 4

                            padding: 0

                            background: Item {}

                            contentItem: Rectangle {
                                radius: 2

                                color: Qt.alpha(AdaptiveColors.AdaptiveTheme.accent, 0.60)

                                opacity:
                                    parent.active
                                    ? 1
                                    : 0.3

                                Behavior on opacity {
                                    NumberAnimation {
                                        duration: 150
                                    }
                                }
                            }
                        }

                        delegate: Rectangle {
                            id: historyCard

                            required property var modelData

                            required property int index

                            width:
                                historyView.width - 6

                            height:
                                cardContent.implicitHeight
                                + 18

                            radius: 10

                            color:
                                cardHover.hovered
                                ? root.palette.historyHover
                                : root.palette.historyBackground

                            border.width: 1

                            border.color:
                                Qt.alpha(AdaptiveColors.AdaptiveTheme.surface, 0.33)

                            HoverHandler {
                                id: cardHover
                            }

                            Behavior on color {
                                ColorAnimation {
                                    duration: 120
                                }
                            }

                            ColumnLayout {
                                id: cardContent

                                anchors {
                                    top: parent.top

                                    left: parent.left

                                    right: parent.right

                                    margins: 9
                                    leftMargin: 11
                                }

                                spacing: 3

                                RowLayout {
                                    Layout.fillWidth:
                                        true

                                    spacing: 7

                                    Image {
                                        Layout.preferredWidth:
                                            17

                                        Layout.preferredHeight:
                                            17

                                        source:
                                            root.resolveIcon(
                                                historyCard.modelData.appIcon
                                            )

                                        fillMode:
                                            Image.PreserveAspectFit

                                        smooth: true
                                        mipmap: true
                                    }

                                    Text {
                                        Layout.fillWidth:
                                            true

                                        text:
                                            historyCard.modelData.appName
                                            || "System"

                                        color:
                                            root.palette.muted

                                        font.family:
                                            root.palette.fontFamily

                                        font.pixelSize:
                                            10

                                        textFormat:
                                            Text.PlainText

                                        elide:
                                            Text.ElideRight
                                    }

                                    Text {
                                        text:
                                            root.formatTime(
                                                historyCard.modelData.timestamp,
                                                root.currentTime
                                            )

                                        color:
                                            root.palette.muted

                                        font.family:
                                            root.palette.fontFamily

                                        font.pixelSize:
                                            10
                                    }

                                    ControlButton {
                                        glyph: "close"

                                        size: 18

                                        opacity: cardHover.hovered ? 1 : 0

                                        Behavior on opacity {
                                            NumberAnimation {
                                                duration: 120
                                            }
                                        }

                                        onClicked: {
                                            root.engine.removeHistory(
                                                historyCard.index
                                            )
                                        }
                                    }
                                }

                                Text {
                                    Layout.fillWidth:
                                        true

                                    visible:
                                        text.length > 0

                                    text:
                                        historyCard.modelData.summary
                                        || ""

                                    color:
                                        root.palette.foreground

                                    font.family:
                                        root.palette.fontFamily

                                    font.pixelSize: 12

                                    font.weight:
                                        Font.DemiBold

                                    textFormat:
                                        Text.PlainText

                                    wrapMode:
                                        Text.Wrap

                                    maximumLineCount: 2

                                    elide:
                                        Text.ElideRight
                                }

                                Text {
                                    Layout.fillWidth:
                                        true

                                    visible:
                                        text.length > 0

                                    text:
                                        historyCard.modelData.body
                                        || ""

                                    color:
                                        root.palette.secondary

                                    font.family:
                                        root.palette.fontFamily

                                    font.pixelSize: 12

                                    textFormat:
                                        Text.PlainText

                                    wrapMode:
                                        Text.Wrap

                                    maximumLineCount: 3

                                    elide:
                                        Text.ElideRight
                                }
                            }
                        }

                        add: Transition {
                            NumberAnimation {
                                property: "opacity"

                                from: 0
                                to: 1

                                duration: 150
                            }
                        }

                        displaced: Transition {
                            NumberAnimation {
                                property: "y"

                                duration: 160

                                easing.type:
                                    Easing.OutCubic
                            }
                        }
                    }
                }
            }
        }
    }

    component ControlButton: Rectangle {
        id: button

        property string glyph: "close"

        property bool active: false

        property int size: 30

        signal clicked()

        implicitWidth: size

        implicitHeight: size

        radius: 7

        color: active
               ? Qt.alpha(AdaptiveColors.AdaptiveTheme.hover, 0.40)
               : buttonMouse.containsMouse
                 ? Qt.alpha(AdaptiveColors.AdaptiveTheme.hover, 0.60)
                 : "transparent"

        Canvas {
            id: iconCanvas

            anchors.centerIn: parent

            width: 15
            height: 15

            onPaint: {
                const ctx = getContext("2d")

                ctx.clearRect(
                    0,
                    0,
                    width,
                    height
                )

                ctx.strokeStyle =
                    button.active
                    ? AdaptiveColors.AdaptiveTheme.accent
                    : AdaptiveColors.AdaptiveTheme.secondary

                ctx.lineWidth = 1.4

                ctx.lineCap = "round"

                ctx.lineJoin = "round"

                ctx.beginPath()

                if (button.glyph === "close") {
                    ctx.moveTo(3, 3)

                    ctx.lineTo(12, 12)

                    ctx.moveTo(12, 3)

                    ctx.lineTo(3, 12)

                } else if (
                    button.glyph === "trash"
                ) {
                    ctx.moveTo(2, 4)

                    ctx.lineTo(13, 4)

                    ctx.moveTo(5, 4)

                    ctx.lineTo(5, 2)

                    ctx.lineTo(10, 2)

                    ctx.lineTo(10, 4)

                    ctx.moveTo(4, 4)

                    ctx.lineTo(5, 13)

                    ctx.lineTo(10, 13)

                    ctx.lineTo(11, 4)

                    ctx.moveTo(7, 6)

                    ctx.lineTo(7, 11)

                    ctx.moveTo(9, 6)

                    ctx.lineTo(9, 11)

                } else {
                    ctx.moveTo(3, 6)

                    ctx.bezierCurveTo(
                        3, 0,
                        12, 0,
                        12, 6
                    )

                    ctx.lineTo(12, 9)

                    ctx.lineTo(14, 11)

                    ctx.lineTo(1, 11)

                    ctx.lineTo(3, 9)

                    ctx.closePath()

                    ctx.moveTo(6, 13)

                    ctx.quadraticCurveTo(
                        7.5, 15,
                        9, 13
                    )

                    if (
                        button.glyph === "bell-off"
                    ) {
                        ctx.moveTo(1, 1)

                        ctx.lineTo(14, 14)
                    }
                }

                ctx.stroke()
            }

            Connections {
                target: button

                function onGlyphChanged() {
                    iconCanvas.requestPaint()
                }

                function onActiveChanged() {
                    iconCanvas.requestPaint()
                }
            }
        }

        MouseArea {
            id: buttonMouse

            anchors.fill: parent

            hoverEnabled: true

            cursorShape:
                Qt.PointingHandCursor

            onClicked: button.clicked()
        }

        Behavior on color {
            ColorAnimation {
                duration: 100
            }
        }
    }

    ParallelAnimation {
        id: entrance

        NumberAnimation {
            target: panel

            property: "opacity"

            from: 0
            to: 1

            duration: 120

            easing.type:
                Easing.OutCubic
        }

        NumberAnimation {
            target: panel

            property: "scale"

            from: 0.98
            to: 1

            duration: 180

            easing.type:
                Easing.OutCubic
        }
    }
}