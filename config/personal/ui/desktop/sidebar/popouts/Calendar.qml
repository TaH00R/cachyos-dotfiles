import QtQuick
import QtQuick.Layouts
import Quickshell

PopupWindow {
    id: root

    required property var theme
    required property Item targetItem

    property int displayYear: 2026
    property int displayMonth: 0
    property date selectedDate: new Date()

    readonly property date today: clock.date

    readonly property int firstDayOffset:
        (new Date(displayYear, displayMonth, 1).getDay() + 6) % 7

    readonly property bool showingCurrentMonth:
        displayYear === today.getFullYear()
        && displayMonth === today.getMonth()

    readonly property string timeZoneLabel: {
        const offset = -today.getTimezoneOffset()
        const sign = offset >= 0 ? "+" : "-"
        const absolute = Math.abs(offset)
        const hours = String(Math.floor(absolute / 60)).padStart(2, "0")
        const minutes = String(absolute % 60).padStart(2, "0")
        return "UTC" + sign + hours + ":" + minutes
    }

    anchor.item: targetItem
    anchor.edges: Edges.Right | Edges.Top
    anchor.gravity: Edges.Right | Edges.Bottom

    implicitWidth: 350
    implicitHeight: calendarContent.implicitHeight + 32

    visible: false
    grabFocus: true

    color: "transparent"

    SystemClock {
        id: clock

        precision: root.visible
                   ? SystemClock.Seconds
                   : SystemClock.Minutes
    }

    function resetToToday() {
        displayYear = today.getFullYear()
        displayMonth = today.getMonth()
        selectedDate = new Date(today)
    }

    function toggle() {
        if (visible) {
            visible = false
            return
        }

        resetToToday()
        visible = true
        keyboardArea.forceActiveFocus()
        entrance.restart()
    }

    function navigateMonth(amount) {
        const next = new Date(displayYear, displayMonth + amount, 1)
        displayYear = next.getFullYear()
        displayMonth = next.getMonth()
    }

    function navigateYear(amount) {
        displayYear += amount
    }

    function dateAt(index) {
        return new Date(displayYear, displayMonth, index - firstDayOffset + 1)
    }

    function sameDate(a, b) {
        return a.getFullYear() === b.getFullYear()
            && a.getMonth() === b.getMonth()
            && a.getDate() === b.getDate()
    }

    Item {
        id: keyboardArea

        anchors.fill: parent
        focus: true

        Keys.onEscapePressed: root.visible = false
        Keys.onLeftPressed: root.navigateMonth(-1)
        Keys.onRightPressed: root.navigateMonth(1)
        Keys.onUpPressed: root.navigateYear(-1)
        Keys.onDownPressed: root.navigateYear(1)

        Rectangle {
            id: panel

            anchors.fill: parent

            radius: 16
            color: root.theme.calendarBackground

            border.width: 1
            border.color: root.theme.translucentBorder

            clip: true

            ColumnLayout {
                id: calendarContent

                anchors {
                    top: parent.top
                    left: parent.left
                    right: parent.right
                    margins: 16
                }

                spacing: 14

                RowLayout {
                    Layout.fillWidth: true

                    spacing: 12

                    ColumnLayout {
                        Layout.fillWidth: true

                        spacing: 5

                        RowLayout {
                            spacing: 4

                            Text {
                                text: Qt.formatDateTime(root.today, "hh:mm")

                                color: root.theme.foreground

                                font.family: root.theme.fontFamily
                                font.pixelSize: 32
                                font.weight: Font.DemiBold
                            }

                            Text {
                                Layout.alignment: Qt.AlignBottom
                                Layout.bottomMargin: 5

                                text: Qt.formatDateTime(root.today, "ss")

                                color: root.theme.muted

                                font.family: root.theme.fontFamily
                                font.pixelSize: 14
                                font.weight: Font.Medium
                            }
                        }

                        Text {
                            text: Qt.formatDateTime(root.today, "dddd")

                            color: root.theme.accent

                            font.family: root.theme.fontFamily
                            font.pixelSize: 12
                            font.weight: Font.Medium
                        }

                        Text {
                            text: Qt.formatDateTime(root.today, "d MMMM yyyy")

                            color: root.theme.muted

                            font.family: root.theme.fontFamily
                            font.pixelSize: 11
                        }
                    }

                    // Keeps the clock on the right edge, clear of the time.

                    Item {

                        Layout.fillWidth: true

                        Layout.minimumWidth: 24

                    }


                    AnalogClock {
                        Layout.preferredWidth: 86
                        Layout.preferredHeight: 86

                        theme: root.theme
                        time: root.today
                    }
                }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 1
                    color: root.theme.translucentBorder
                }

                RowLayout {
                    Layout.fillWidth: true

                    spacing: 6

                    Text {
                        Layout.fillWidth: true

                        text: Qt.formatDateTime(
                            new Date(root.displayYear, root.displayMonth, 1),
                            "MMMM yyyy"
                        )

                        color: root.theme.foreground

                        font.family: root.theme.fontFamily
                        font.pixelSize: 14
                        font.weight: Font.DemiBold
                    }

                    NavigationButton {
                        direction: -1
                        doubleArrow: true
                        onClicked: root.navigateYear(-1)
                    }

                    NavigationButton {
                        direction: -1
                        onClicked: root.navigateMonth(-1)
                    }

                    NavigationButton {
                        direction: 1
                        onClicked: root.navigateMonth(1)
                    }

                    NavigationButton {
                        direction: 1
                        doubleArrow: true
                        onClicked: root.navigateYear(1)
                    }
                }

                GridLayout {
                    Layout.fillWidth: true

                    columns: 7
                    rowSpacing: 4
                    columnSpacing: 4

                    Repeater {
                        model: ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]

                        delegate: Text {
                            required property string modelData

                            Layout.fillWidth: true
                            Layout.preferredWidth: 40
                            Layout.preferredHeight: 24

                            text: modelData

                            color: root.theme.muted

                            font.family: root.theme.fontFamily
                            font.pixelSize: 10
                            font.weight: Font.Medium

                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }
                    }

                    Repeater {
                        model: 42

                        delegate: Rectangle {
                            id: dayCell

                            required property int index

                            readonly property date dateValue: root.dateAt(index)
                            readonly property bool currentMonth: dateValue.getMonth() === root.displayMonth
                            readonly property bool isToday: root.sameDate(dateValue, root.today)
                            readonly property bool isSelected: root.sameDate(dateValue, root.selectedDate)

                            Layout.fillWidth: true
                            Layout.preferredWidth: 40
                            Layout.preferredHeight: 34

                            radius: 8

                            color: isToday
                                   ? root.theme.accent
                                   : dayMouse.pressed
                                     ? root.theme.pressed
                                     : isSelected
                                       ? root.theme.surface
                                       : dayMouse.containsMouse
                                         ? root.theme.hover
                                         : "transparent"

                            border.width: isSelected && !isToday ? 1 : 0
                            border.color: root.theme.accent

                            Text {
                                anchors.centerIn: parent

                                text: dayCell.dateValue.getDate()

                                color: dayCell.isToday
                                       ? root.theme.accentForeground
                                       : dayCell.isSelected
                                         ? root.theme.accent
                                         : dayCell.currentMonth
                                           ? root.theme.foreground
                                           : root.theme.subtle

                                font.family: root.theme.fontFamily
                                font.pixelSize: 12
                                font.weight: dayCell.isToday || dayCell.isSelected
                                             ? Font.DemiBold
                                             : Font.Normal
                            }

                            MouseArea {
                                id: dayMouse

                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor

                                onClicked: {
                                    root.selectedDate = new Date(dayCell.dateValue)

                                    if (!dayCell.currentMonth) {
                                        root.displayYear = dayCell.dateValue.getFullYear()
                                        root.displayMonth = dayCell.dateValue.getMonth()
                                    }
                                }
                            }

                            Behavior on color {
                                ColorAnimation {
                                    duration: root.theme.animationFast
                                }
                            }
                        }
                    }

                    WheelHandler {
                        target: null

                        acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad

                        onWheel: event => {
                            const delta = event.pixelDelta.y || event.angleDelta.y

                            if (delta === 0)
                                return

                            event.accepted = true

                            if (wheelCooldown.running)
                                return

                            root.navigateMonth(delta < 0 ? 1 : -1)
                            wheelCooldown.restart()
                        }
                    }
                }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 1
                    color: root.theme.translucentBorder
                }

                RowLayout {
                    Layout.fillWidth: true

                    Text {
                        Layout.fillWidth: true

                        text: root.timeZoneLabel

                        color: root.theme.muted

                        font.family: root.theme.fontFamily
                        font.pixelSize: 10
                    }

                    Rectangle {
                        Layout.preferredWidth: 60
                        Layout.preferredHeight: 28

                        radius: 7

                        color: todayMouse.pressed
                               ? root.theme.pressed
                               : todayMouse.containsMouse
                                 ? root.theme.hover
                                 : root.theme.calendarSurface

                        Text {
                            anchors.centerIn: parent

                            text: "Today"

                            color: root.theme.accent

                            font.family: root.theme.fontFamily
                            font.pixelSize: 11
                            font.weight: Font.Medium
                        }

                        MouseArea {
                            id: todayMouse

                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor

                            onClicked: root.resetToToday()
                        }

                        Behavior on color {
                            ColorAnimation {
                                duration: root.theme.animationFast
                            }
                        }
                    }
                }
            }
        }
    }

    component NavigationButton: Rectangle {
        id: button

        property int direction: 1
        property bool doubleArrow: false

        signal clicked()

        implicitWidth: 26
        implicitHeight: 28

        radius: 7

        color: buttonMouse.pressed
               ? root.theme.pressed
               : buttonMouse.containsMouse
                 ? root.theme.hover
                 : "transparent"

        Canvas {
            anchors.centerIn: parent

            width: 15
            height: 15

            readonly property color ink: root.theme.secondary

            onInkChanged: requestPaint()

            onPaint: {
                const ctx = getContext("2d")

                ctx.clearRect(0, 0, width, height)

                ctx.strokeStyle = root.theme.secondary
                ctx.lineWidth = 1.5
                ctx.lineCap = "round"
                ctx.lineJoin = "round"

                function arrow(offset) {
                    const center = width / 2 + offset

                    ctx.beginPath()
                    ctx.moveTo(center - 2.5 * button.direction, 3)
                    ctx.lineTo(center + 2.5 * button.direction, height / 2)
                    ctx.lineTo(center - 2.5 * button.direction, height - 3)
                    ctx.stroke()
                }

                if (button.doubleArrow) {
                    arrow(-3)
                    arrow(3)
                } else {
                    arrow(0)
                }
            }
        }

        MouseArea {
            id: buttonMouse

            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor

            onClicked: button.clicked()
        }

        Behavior on color {
            ColorAnimation {
                duration: root.theme.animationFast
            }
        }
    }

    Timer {
        id: wheelCooldown

        interval: 180
        repeat: false
    }

    ParallelAnimation {
        id: entrance

        NumberAnimation {
            target: panel
            property: "opacity"

            from: 0
            to: 1

            duration: 120
            easing.type: Easing.OutCubic
        }

        NumberAnimation {
            target: panel
            property: "scale"

            from: 0.97
            to: 1

            duration: root.theme.animationNormal
            easing.type: Easing.OutCubic
        }
    }
}