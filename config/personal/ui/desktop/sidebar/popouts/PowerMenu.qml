import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import Quickshell
import "../services" as Services
import "../../shared" as AdaptiveColors

PopupWindow {
    id: root

    required property var theme
    required property Item targetItem

    property string pendingAction: ""

    readonly property color blue: AdaptiveColors.AdaptiveTheme.accent
    readonly property color green: AdaptiveColors.AdaptiveTheme.success
    readonly property color yellow: AdaptiveColors.AdaptiveTheme.warning
    readonly property color purple: AdaptiveColors.AdaptiveTheme.secondary
    readonly property color red: AdaptiveColors.AdaptiveTheme.danger

    anchor.item: targetItem

    anchor.edges: Edges.Right | Edges.Top
    anchor.gravity: Edges.Right | Edges.Top

    implicitWidth: 420

    implicitHeight: Math.max(
        1,
        Math.min(
            760,
            (targetItem.Window.window?.screen?.height || 864)
            - 32
        )
    )

    visible: false

    grabFocus: true

    color: "transparent"

    Services.SystemMonitor {
        id: monitor

        active: root.visible
    }

    function toggle() {
        visible = !visible

        if (visible)
            entrance.restart()
    }

    onVisibleChanged: {
        pendingAction = ""

        if (visible) {
            viewport.contentY = 0
            keyboardArea.forceActiveFocus()
        }
    }

    function valid(value) {
        return value !== undefined
            && value !== null
            && Number.isFinite(Number(value))
    }

    function format(value, precision) {
        if (!valid(value))
            return "—"

        return Number(value).toFixed(
            precision || 0
        )
    }

    function metric(value, suffix, precision) {
        if (!valid(value))
            return "Unavailable"

        return format(value, precision)
               + suffix
    }

    function formatSpeed(value) {
        if (!valid(value))
            return "—"

        if (value >= 1073741824)
            return format(
                value / 1073741824,
                2
            ) + " GiB/s"

        if (value >= 1048576)
            return format(
                value / 1048576,
                2
            ) + " MiB/s"

        if (value >= 1024)
            return format(
                value / 1024,
                1
            ) + " KiB/s"

        return format(value, 0) + " B/s"
    }

    function formatDuration(seconds) {
        if (!valid(seconds))
            return "—"

        const minutes = Math.floor(
            seconds / 60
        )

        const hours = Math.floor(
            minutes / 60
        )

        const days = Math.floor(
            hours / 24
        )

        return (
            days > 0
            ? days + "d "
            : ""
        ) + hours % 24 + "h "
          + minutes % 60 + "m"
    }

    function openMonitor() {
        visible = false

        Quickshell.execDetached([
            "kitty",
            "-e",
            "btop"
        ])
    }

    function requestAction(action) {
        if (action === "Lock"
            || action === "Sleep") {
            executeAction(action)
            return
        }

        pendingAction = action
    }

    function executeAction(action) {
        pendingAction = ""
        visible = false

        if (action === "Lock") {
            Quickshell.execDetached([
                Quickshell.env("HOME")
                + "/.config/personal/scripts/lock"
            ])
        } else if (action === "Sleep") {
            Quickshell.execDetached([
                "systemctl",
                "suspend"
            ])
        } else if (action === "Logout") {
            Quickshell.execDetached([
                "bash",
                "-c",
                // The shell runs as a user service, so it has no "self"
                // session for loginctl to end.
                "if uwsm check is-active >/dev/null 2>&1; "
                + "then exec uwsm stop; "
                + "else exec loginctl terminate-session "
                + "\"$XDG_SESSION_ID\"; fi"
            ])
        } else if (action === "Restart") {
            Quickshell.execDetached([
                "systemctl",
                "reboot"
            ])
        } else if (action === "Shutdown") {
            Quickshell.execDetached([
                "systemctl",
                "poweroff"
            ])
        }
    }

    Item {
        id: keyboardArea

        anchors.fill: parent

        focus: true

        Keys.onEscapePressed: {
            if (root.pendingAction)
                root.pendingAction = ""
            else
                root.visible = false
        }

        Rectangle {
            id: panel

            anchors.fill: parent

            radius: 16

            color: AdaptiveColors.AdaptiveTheme.popupBackground

            border.width: 1
            border.color: Qt.alpha(AdaptiveColors.AdaptiveTheme.divider, 0.60)

            clip: true

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 14

                spacing: 12

                RowLayout {
                    Layout.fillWidth: true

                    ColumnLayout {
                        Layout.fillWidth: true

                        spacing: 4

                        Text {
                            text: "System"

                            color: root.theme.foreground

                            font.family: root.theme.fontFamily
                            font.pixelSize: 19
                            font.weight: Font.DemiBold
                        }

                        Text {
                            Layout.fillWidth: true

                            text: monitor.ready
                                  ? monitor.system.manufacturer
                                    + " "
                                    + monitor.system.model
                                  : "CachyOS"

                            color: root.theme.muted

                            font.family: root.theme.fontFamily
                            font.pixelSize: 11

                            elide: Text.ElideRight
                        }
                    }

                    SmallButton {
                        label: "×"

                        onClicked: root.visible = false
                    }
                }

                Text {
                    Layout.fillWidth: true

                    visible: !monitor.ready

                    text: monitor.errorMessage
                          || "Reading system information…"

                    color: monitor.errorMessage
                           ? root.red
                           : root.theme.muted

                    font.pixelSize: 11
                    wrapMode: Text.Wrap
                }

                Flickable {
                    id: viewport

                    Layout.fillWidth: true
                    Layout.fillHeight: true

                    contentWidth: width

                    contentHeight:
                        dashboard.implicitHeight

                    clip: true

                    boundsBehavior:
                        Flickable.StopAtBounds

                    ScrollBar.vertical: ScrollBar {
                        policy: ScrollBar.AsNeeded

                        width: 4
                        padding: 0

                        background: Item {}

                        contentItem: Rectangle {
                            radius: 2
                            color: Qt.alpha(AdaptiveColors.AdaptiveTheme.muted, 0.60)
                        }
                    }

                    ColumnLayout {
                        id: dashboard

                        width: viewport.width - 7

                        spacing: 12

                        Rectangle {
                            Layout.fillWidth: true

                            Layout.preferredHeight:
                                batteryContent.implicitHeight
                                + 24

                            visible:
                                monitor.battery.present === true

                            radius: 10

                            color: AdaptiveColors.AdaptiveTheme.cardBackground

                            ColumnLayout {
                                id: batteryContent

                                anchors {
                                    top: parent.top
                                    left: parent.left
                                    right: parent.right

                                    margins: 12
                                }

                                spacing: 10

                                RowLayout {
                                    Layout.fillWidth: true

                                    Canvas {
                                        Layout.preferredWidth: 30
                                        Layout.preferredHeight: 22

                                        readonly property color ink:
                                            root.green

                                        onInkChanged: requestPaint()

                                        onPaint: {
                                            const ctx =
                                                getContext("2d")

                                            ctx.clearRect(
                                                0, 0,
                                                width, height
                                            )

                                            ctx.strokeStyle =
                                                root.green

                                            ctx.fillStyle =
                                                root.green

                                            ctx.lineWidth = 1.5

                                            ctx.strokeRect(
                                                1, 4,
                                                25, 14
                                            )

                                            ctx.fillRect(
                                                27, 8,
                                                2, 6
                                            )

                                            ctx.fillRect(
                                                4, 7,
                                                19, 8
                                            )
                                        }
                                    }

                                    Text {
                                        text: root.format(
                                            monitor.battery.percentage,
                                            0
                                        ) + "%"

                                        color: root.theme.foreground

                                        font.family:
                                            root.theme.fontFamily

                                        font.pixelSize: 27
                                        font.weight: Font.DemiBold
                                    }

                                    Item {
                                        Layout.fillWidth: true
                                    }

                                    Column {
                                        spacing: 3

                                        Text {
                                            text:
                                                monitor.battery.plugged
                                                ? "Plugged in"
                                                : monitor.battery.status
                                                  || "Unknown"

                                            color:
                                                root.green

                                            font.pixelSize: 11
                                            font.weight: Font.Medium
                                        }

                                        Text {
                                            text:
                                                root.valid(
                                                    monitor.battery.remainingMinutes
                                                )
                                                ? root.formatDuration(
                                                    monitor.battery.remainingMinutes
                                                    * 60
                                                ) + " remaining"
                                                : root.valid(
                                                    monitor.battery.power
                                                )
                                                  ? root.format(
                                                      monitor.battery.power,
                                                      1
                                                  ) + " W"
                                                  : monitor.battery.status
                                                    || ""

                                            color: root.theme.muted

                                            font.pixelSize: 10
                                        }
                                    }
                                }

                                Meter {
                                    Layout.fillWidth: true

                                    amount:
                                        monitor.battery.percentage || 0

                                    meterColor: root.green
                                }

                                GridLayout {
                                    Layout.fillWidth: true

                                    columns: 3

                                    InfoValue {
                                        label: "Health"

                                        value: root.metric(
                                            monitor.battery.health,
                                            "%",
                                            1
                                        )
                                    }

                                    InfoValue {
                                        label: "Cycles"

                                        value: root.format(
                                            monitor.battery.cycles,
                                            0
                                        )
                                    }

                                    InfoValue {
                                        label: "Power"

                                        value: root.metric(
                                            monitor.battery.power,
                                            " W",
                                            1
                                        )
                                    }
                                }
                            }
                        }

                        SectionTitle {
                            text: "Power profile"
                        }

                        RowLayout {
                            Layout.fillWidth: true

                            spacing: 7

                            Repeater {
                                model: [
                                    {
                                        name: "Saver",
                                        profile: "power-saver",
                                        symbol: "saver"
                                    },
                                    {
                                        name: "Balanced",
                                        profile: "balanced",
                                        symbol: "balanced"
                                    },
                                    {
                                        name: "Performance",
                                        profile: "performance",
                                        symbol: "performance"
                                    }
                                ]

                                delegate: Rectangle {
                                    id: profileButton

                                    required property var modelData

                                    readonly property bool selected:
                                        monitor.currentProfile
                                        === modelData.profile

                                    Layout.fillWidth: true

                                    Layout.preferredHeight: 65

                                    radius: 9

                                    color: selected
                                           ? root.theme.hover
                                           : profileMouse.containsMouse
                                             ? root.theme.elevated
                                             : AdaptiveColors.AdaptiveTheme.cardBackground

                                    border.width: 1

                                    border.color: selected
                                                  ? root.blue
                                                  : root.theme.divider

                                    opacity:
                                        monitor.changingProfile
                                        ? 0.6
                                        : 1

                                    Column {
                                        anchors.centerIn: parent

                                        spacing: 7

                                        Symbol {
                                            anchors.horizontalCenter:
                                                parent.horizontalCenter

                                            name:
                                                profileButton.modelData.symbol

                                            tint:
                                                profileButton.selected
                                                ? root.blue
                                                : root.theme.muted
                                        }

                                        Text {
                                            anchors.horizontalCenter:
                                                parent.horizontalCenter

                                            text:
                                                profileButton.modelData.name

                                            color:
                                                profileButton.selected
                                                ? root.theme.foreground
                                                : root.theme.muted

                                            font.family:
                                                root.theme.fontFamily

                                            font.pixelSize: 10

                                            font.weight: Font.Medium
                                        }
                                    }

                                    MouseArea {
                                        id: profileMouse

                                        anchors.fill: parent

                                        hoverEnabled: true

                                        enabled:
                                            !monitor.changingProfile

                                        cursorShape:
                                            Qt.PointingHandCursor

                                        onClicked:
                                            monitor.changeProfile(
                                                profileButton.modelData.profile
                                            )
                                    }

                                    Behavior on color {
                                        ColorAnimation {
                                            duration: 120
                                        }
                                    }
                                }
                            }
                        }

                        Text {
                            Layout.fillWidth: true

                            visible:
                                monitor.errorMessage.length > 0

                            text: monitor.errorMessage

                            color: root.red

                            font.pixelSize: 11

                            wrapMode: Text.Wrap
                        }

                        SectionTitle {
                            text: "Resources"
                        }

                        GridLayout {
                            Layout.fillWidth: true

                            columns: 2

                            columnSpacing: 8
                            rowSpacing: 8

                            ResourceCard {
                                Layout.fillWidth: true

                                Layout.preferredWidth: 1

                                theme: root.theme

                                heading: "CPU"

                                value: root.format(
                                    monitor.cpu.usage,
                                    1
                                )

                                unit: "%"

                                accentColor: root.blue

                                samples: monitor.cpuHistory

                                usage:
                                    monitor.cpu.usage ?? -1

                                detail:
                                    root.metric(
                                        monitor.cpu.temperature,
                                        "°C",
                                        0
                                    ) + " · "
                                      + root.metric(
                                          monitor.cpu.frequency,
                                          " GHz",
                                          2
                                      )

                                onClicked: root.openMonitor()
                            }

                            ResourceCard {
                                Layout.fillWidth: true

                                Layout.preferredWidth: 1

                                theme: root.theme

                                heading: "Memory"

                                value: root.format(
                                    monitor.memory.used,
                                    1
                                )

                                unit: "GiB"

                                accentColor: root.purple

                                samples: monitor.memoryHistory

                                usage:
                                    monitor.memory.usage ?? -1

                                detail:
                                    root.metric(
                                        monitor.memory.available,
                                        " GiB available",
                                        1
                                    ) + "\n"
                                      + root.metric(
                                          monitor.memory.total,
                                          " GiB total",
                                          1
                                      )

                                onClicked: root.openMonitor()
                            }

                            ResourceCard {
                                Layout.fillWidth: true

                                Layout.preferredWidth: 1

                                theme: root.theme

                                heading: "RTX 4050"

                                value:
                                    monitor.dedicatedGpu.state
                                    === "suspended"
                                    ? "Sleep"
                                    : root.format(
                                        monitor.dedicatedGpu.usage,
                                        0
                                    )

                                unit:
                                    root.valid(
                                        monitor.dedicatedGpu.usage
                                    )
                                    ? "%"
                                    : ""

                                accentColor: root.green

                                samples: monitor.gpuHistory

                                usage:
                                    monitor.dedicatedGpu.usage
                                    ?? -1

                                detail:
                                    monitor.dedicatedGpu.state
                                    === "suspended"
                                    ? "Runtime suspended"
                                    : root.metric(
                                        monitor.dedicatedGpu.temperature,
                                        "°C",
                                        0
                                    ) + " · "
                                      + root.metric(
                                          monitor.dedicatedGpu.power,
                                          " W",
                                          1
                                      )

                                onClicked: root.openMonitor()
                            }

                            ResourceCard {
                                Layout.fillWidth: true

                                Layout.preferredWidth: 1

                                theme: root.theme

                                heading: "VRAM"

                                value: root.valid(
                                    monitor.dedicatedGpu.memoryUsed
                                )
                                ? root.format(
                                    monitor.dedicatedGpu.memoryUsed
                                    / 1024,
                                    2
                                )
                                : "—"

                                unit: "GiB"

                                accentColor: root.yellow

                                showGraph: false

                                usage: root.valid(
                                    monitor.dedicatedGpu.memoryTotal
                                ) && monitor.dedicatedGpu.memoryTotal > 0
                                ? monitor.dedicatedGpu.memoryUsed
                                  / monitor.dedicatedGpu.memoryTotal
                                  * 100
                                : -1

                                detail: root.valid(
                                    monitor.dedicatedGpu.memoryTotal
                                )
                                ? root.format(
                                    monitor.dedicatedGpu.memoryTotal
                                    / 1024,
                                    2
                                ) + " GiB total"
                                : "Unavailable"

                                onClicked: root.openMonitor()
                            }
                        }

                        Rectangle {
                            Layout.fillWidth: true

                            Layout.preferredHeight:
                                intelContent.implicitHeight + 24

                            radius: 10

                            color: AdaptiveColors.AdaptiveTheme.cardBackground

                            ColumnLayout {
                                id: intelContent

                                anchors {
                                    top: parent.top
                                    left: parent.left
                                    right: parent.right

                                    margins: 12
                                }

                                spacing: 8

                                RowLayout {
                                    Layout.fillWidth: true

                                    Text {
                                        Layout.fillWidth: true

                                        text: "Intel UHD Graphics"

                                        color: root.theme.foreground

                                        font.pixelSize: 12
                                        font.weight: Font.Medium
                                    }

                                    Text {
                                        text:
                                            monitor.integratedGpu.state
                                            || "Unknown"

                                        color: root.green

                                        font.pixelSize: 10
                                    }
                                }

                                RowLayout {
                                    Layout.fillWidth: true

                                    InfoValue {
                                        label: "Frequency"

                                        value: root.metric(
                                            monitor.integratedGpu.frequency,
                                            " MHz",
                                            0
                                        )
                                    }

                                    InfoValue {
                                        label: "Utilization"

                                        value: root.metric(
                                            monitor.integratedGpu.usage,
                                            "%",
                                            1
                                        )
                                    }
                                }
                            }
                        }

                        SectionTitle {
                            text: "Storage"
                        }

                        Repeater {
                            model: monitor.storage

                            delegate: Rectangle {
                                id: drive

                                required property var modelData

                                Layout.fillWidth: true

                                Layout.preferredHeight:
                                    driveContent.implicitHeight
                                    + 24

                                radius: 10

                                color: AdaptiveColors.AdaptiveTheme.cardBackground

                                ColumnLayout {
                                    id: driveContent

                                    anchors {
                                        top: parent.top
                                        left: parent.left
                                        right: parent.right

                                        margins: 12
                                    }

                                    spacing: 9

                                    RowLayout {
                                        Layout.fillWidth: true

                                        Text {
                                            Layout.fillWidth: true

                                            text:
                                                drive.modelData.mount === "/"
                                                ? "CachyOS"
                                                : drive.modelData.mount

                                            color: root.theme.foreground

                                            font.pixelSize: 12
                                            font.weight: Font.Medium
                                        }

                                        Text {
                                            text: root.format(
                                                drive.modelData.usage,
                                                1
                                            ) + "%"

                                            color: root.theme.muted

                                            font.pixelSize: 11
                                        }
                                    }

                                    Meter {
                                        Layout.fillWidth: true

                                        amount:
                                            drive.modelData.usage

                                        meterColor:
                                            drive.modelData.usage >= 90
                                            ? root.red
                                            : root.green
                                    }

                                    RowLayout {
                                        Layout.fillWidth: true

                                        Text {
                                            Layout.fillWidth: true

                                            text: root.format(
                                                drive.modelData.available,
                                                1
                                            ) + " GiB free"

                                            color: root.theme.foreground

                                            font.pixelSize: 11
                                        }

                                        Text {
                                            text: root.format(
                                                drive.modelData.total,
                                                1
                                            ) + " GiB total"

                                            color: root.theme.muted

                                            font.pixelSize: 10
                                        }
                                    }

                                    Text {
                                        Layout.fillWidth: true

                                        text:
                                            drive.modelData.device
                                            + " · "
                                            + drive.modelData.filesystem

                                        color: root.theme.muted

                                        font.pixelSize: 9

                                        elide: Text.ElideRight
                                    }
                                }
                            }
                        }

                        Rectangle {
                            Layout.fillWidth: true

                            Layout.preferredHeight:
                                disksContent.implicitHeight + 24

                            radius: 10

                            color: AdaptiveColors.AdaptiveTheme.cardBackground

                            ColumnLayout {
                                id: disksContent

                                anchors {
                                    top: parent.top
                                    left: parent.left
                                    right: parent.right

                                    margins: 12
                                }

                                spacing: 8

                                Text {
                                    text: "Physical drives"

                                    color: root.theme.muted

                                    font.pixelSize: 11
                                }

                                Repeater {
                                    model:
                                        monitor.system.disks || []

                                    delegate: RowLayout {
                                        required property var modelData

                                        Layout.fillWidth: true

                                        Text {
                                            Layout.fillWidth: true

                                            text:
                                                modelData.name
                                                + " · "
                                                + modelData.model

                                            color: root.theme.foreground

                                            font.pixelSize: 10

                                            elide: Text.ElideRight
                                        }

                                        Text {
                                            text: root.format(
                                                modelData.capacity,
                                                1
                                            ) + " GiB"

                                            color: root.theme.muted

                                            font.pixelSize: 10
                                        }
                                    }
                                }
                            }
                        }

                        SectionTitle {
                            text: "Network"
                        }

                        Rectangle {
                            Layout.fillWidth: true

                            Layout.preferredHeight:
                                networkContent.implicitHeight
                                + 24

                            radius: 10

                            color: AdaptiveColors.AdaptiveTheme.cardBackground

                            RowLayout {
                                id: networkContent

                                anchors {
                                    top: parent.top
                                    left: parent.left
                                    right: parent.right

                                    margins: 12
                                }

                                spacing: 16

                                ColumnLayout {
                                    Layout.fillWidth: true

                                    Layout.preferredWidth: 1

                                    spacing: 6

                                    Text {
                                        text: "↓ Download"

                                        color: root.green

                                        font.pixelSize: 10
                                    }

                                    Text {
                                        text: root.formatSpeed(
                                            monitor.network.download
                                        )

                                        color: root.theme.foreground

                                        font.pixelSize: 14
                                        font.weight: Font.DemiBold
                                    }

                                    Sparkline {
                                        Layout.fillWidth: true

                                        Layout.preferredHeight: 32

                                        samples:
                                            monitor.downloadHistory

                                        autoScale: true

                                        lineColor: root.green
                                        gridColor: root.theme.divider
                                    }
                                }

                                ColumnLayout {
                                    Layout.fillWidth: true

                                    Layout.preferredWidth: 1

                                    spacing: 6

                                    Text {
                                        text: "↑ Upload"

                                        color: root.blue

                                        font.pixelSize: 10
                                    }

                                    Text {
                                        text: root.formatSpeed(
                                            monitor.network.upload
                                        )

                                        color: root.theme.foreground

                                        font.pixelSize: 14
                                        font.weight: Font.DemiBold
                                    }

                                    Sparkline {
                                        Layout.fillWidth: true

                                        Layout.preferredHeight: 32

                                        samples:
                                            monitor.uploadHistory

                                        autoScale: true

                                        lineColor: root.blue
                                        gridColor: root.theme.divider
                                    }
                                }
                            }
                        }

                        SectionTitle {
                            text: "System information"
                        }

                        Rectangle {
                            Layout.fillWidth: true

                            Layout.preferredHeight:
                                systemContent.implicitHeight + 24

                            radius: 10

                            color: AdaptiveColors.AdaptiveTheme.cardBackground

                            ColumnLayout {
                                id: systemContent

                                anchors {
                                    top: parent.top
                                    left: parent.left
                                    right: parent.right

                                    margins: 12
                                }

                                spacing: 10

                                InfoRow {
                                    label: "Processor"

                                    value: "Intel i5-13420H"
                                }

                                InfoRow {
                                    label: "Threads"

                                    value: root.format(
                                        monitor.system.threads,
                                        0
                                    )
                                }

                                InfoRow {
                                    label: "Uptime"

                                    value: root.formatDuration(
                                        monitor.data.uptime
                                    )
                                }

                                InfoRow {
                                    label: "Swap"

                                    value:
                                        root.format(
                                            monitor.memory.swapUsed,
                                            2
                                        ) + " / "
                                          + root.format(
                                              monitor.memory.swapTotal,
                                              1
                                          ) + " GiB"
                                }

                                InfoRow {
                                    label: "Hostname"

                                    value:
                                        monitor.system.hostname || "—"
                                }

                                InfoRow {
                                    label: "Kernel"

                                    value:
                                        monitor.system.kernel || "—"
                                }
                            }
                        }
                    }
                }

                Rectangle {
                    Layout.fillWidth: true

                    Layout.preferredHeight: 1

                    color: root.theme.divider
                }

                RowLayout {
                    Layout.fillWidth: true

                    spacing: 6

                    Repeater {
                        model: [
                            {
                                label: "Lock",
                                symbol: "lock"
                            },
                            {
                                label: "Sleep",
                                symbol: "sleep"
                            },
                            {
                                label: "Logout",
                                symbol: "logout"
                            },
                            {
                                label: "Restart",
                                symbol: "restart"
                            },
                            {
                                label: "Shutdown",
                                symbol: "power"
                            }
                        ]

                        delegate: Rectangle {
                            id: sessionButton

                            required property var modelData

                            Layout.fillWidth: true

                            Layout.preferredWidth: 1

                            Layout.preferredHeight: 55

                            radius: 8

                            color: sessionMouse.containsMouse
                                   ? root.theme.hover
                                   : AdaptiveColors.AdaptiveTheme.cardBackground

                            Column {
                                anchors.centerIn: parent

                                spacing: 6

                                Symbol {
                                    anchors.horizontalCenter:
                                        parent.horizontalCenter

                                    name:
                                        sessionButton.modelData.symbol

                                    tint:
                                        sessionButton.modelData.label
                                        === "Shutdown"
                                        ? root.red
                                        : sessionButton.modelData.label
                                          === "Restart"
                                          ? root.yellow
                                          : root.theme.secondary
                                }

                                Text {
                                    anchors.horizontalCenter:
                                        parent.horizontalCenter

                                    text:
                                        sessionButton.modelData.label

                                    color: root.theme.muted

                                    font.pixelSize: 9
                                }
                            }

                            MouseArea {
                                id: sessionMouse

                                anchors.fill: parent

                                hoverEnabled: true

                                cursorShape:
                                    Qt.PointingHandCursor

                                onClicked: root.requestAction(
                                    sessionButton.modelData.label
                                )
                            }

                            Behavior on color {
                                ColorAnimation {
                                    duration: 120
                                }
                            }
                        }
                    }
                }
            }

            Rectangle {
                anchors.fill: parent

                visible: root.pendingAction.length > 0

                color: Qt.alpha(AdaptiveColors.AdaptiveTheme.mantle, 0.73)

                MouseArea {
                    anchors.fill: parent
                }

                Rectangle {
                    anchors.centerIn: parent

                    width: parent.width - 54

                    height:
                        confirmContent.implicitHeight + 36

                    radius: 14

                    color: root.theme.background

                    border.width: 1
                    border.color: root.theme.divider

                    ColumnLayout {
                        id: confirmContent

                        anchors {
                            top: parent.top
                            left: parent.left
                            right: parent.right

                            margins: 18
                        }

                        spacing: 16

                        Text {
                            Layout.fillWidth: true

                            text: root.pendingAction + "?"

                            color: root.theme.foreground

                            font.pixelSize: 18
                            font.weight: Font.DemiBold
                        }

                        Text {
                            Layout.fillWidth: true

                            text:
                                "Save your work before continuing."

                            color: root.theme.muted

                            font.pixelSize: 12

                            wrapMode: Text.Wrap
                        }

                        RowLayout {
                            Layout.fillWidth: true

                            Item {
                                Layout.fillWidth: true
                            }

                            SmallButton {
                                label: "Cancel"

                                onClicked:
                                    root.pendingAction = ""
                            }

                            SmallButton {
                                label: root.pendingAction

                                dangerous: true

                                onClicked:
                                    root.executeAction(
                                        root.pendingAction
                                    )
                            }
                        }
                    }
                }
            }
        }
    }

    component SectionTitle: Text {
        Layout.fillWidth: true

        color: root.theme.foreground

        font.family: root.theme.fontFamily
        font.pixelSize: 12
        font.weight: Font.DemiBold
    }

    component Meter: Rectangle {
        id: meter

        property real amount: 0
        property color meterColor: root.blue

        implicitHeight: 5

        radius: 3

        color: root.theme.divider

        Rectangle {
            height: parent.height

            width: parent.width * Math.max(
                0,
                Math.min(
                    1,
                    meter.amount / 100
                )
            )

            radius: 3

            color: meter.meterColor

            Behavior on width {
                NumberAnimation {
                    duration: 250
                    easing.type: Easing.OutCubic
                }
            }
        }
    }

    component InfoValue: ColumnLayout {
        property string label: ""
        property string value: ""

        Layout.fillWidth: true

        spacing: 4

        Text {
            text: parent.label

            color: root.theme.muted

            font.pixelSize: 10
        }

        Text {
            text: parent.value

            color: root.theme.foreground

            font.pixelSize: 12
            font.weight: Font.Medium
        }
    }

    component InfoRow: RowLayout {
        id: info

        property string label: ""
        property string value: ""

        Layout.fillWidth: true

        Text {
            text: info.label

            color: root.theme.muted

            font.pixelSize: 11
        }

        Item {
            Layout.fillWidth: true
        }

        Text {
            text: info.value

            color: root.theme.foreground

            font.pixelSize: 11

            elide: Text.ElideRight
        }
    }

    component SmallButton: Rectangle {
        id: small

        property string label: ""
        property bool dangerous: false

        signal clicked()

        implicitWidth:
            Math.max(28, buttonLabel.implicitWidth + 22)

        implicitHeight: 30

        radius: 7

        color: dangerous
               ? root.red
               : smallMouse.containsMouse
                 ? root.theme.hover
                 : root.theme.surface

        Text {
            id: buttonLabel

            anchors.centerIn: parent

            text: small.label

            color: small.dangerous
                   ? root.theme.background
                   : root.theme.foreground

            font.pixelSize: 11
            font.weight: Font.Medium
        }

        MouseArea {
            id: smallMouse

            anchors.fill: parent

            hoverEnabled: true

            cursorShape: Qt.PointingHandCursor

            onClicked: small.clicked()
        }
    }

    component Symbol: Canvas {
        id: symbol

        property string name: "power"

        property color tint:
            root.theme.foreground

        width: 20
        height: 20

        onNameChanged: requestPaint()
        onTintChanged: requestPaint()

        onPaint: {
            const ctx = getContext("2d")

            ctx.clearRect(
                0, 0,
                width, height
            )

            ctx.strokeStyle = symbol.tint

            ctx.lineWidth = 1.5
            ctx.lineCap = "round"
            ctx.lineJoin = "round"

            ctx.beginPath()

            switch (symbol.name) {
            case "power":
                ctx.arc(
                    10, 11,
                    6.5,
                    -Math.PI / 3,
                    Math.PI * 4 / 3
                )

                ctx.moveTo(10, 2)
                ctx.lineTo(10, 10)
                break

            case "lock":
                ctx.rect(4, 9, 12, 9)

                ctx.moveTo(7, 9)
                ctx.lineTo(7, 6)

                ctx.bezierCurveTo(
                    7, 1,
                    13, 1,
                    13, 6
                )

                ctx.lineTo(13, 9)

                ctx.moveTo(10, 12)
                ctx.lineTo(10, 15)
                break

            case "sleep":
                ctx.moveTo(13, 3)

                ctx.bezierCurveTo(
                    2, 0,
                    0, 15,
                    10, 17
                )

                ctx.bezierCurveTo(
                    14, 18,
                    17, 15,
                    18, 12
                )

                ctx.bezierCurveTo(
                    10, 14,
                    7, 6,
                    13, 3
                )
                break

            case "restart":
    ctx.arc(
        9.5, 10,
        6.5,
        Math.PI / 2,
        Math.PI * 2,
        false
    )

    ctx.moveTo(12, 6.5)
    ctx.lineTo(16, 10)
    ctx.lineTo(20, 5.5)
    break

            case "logout":
                ctx.moveTo(8, 3)
                ctx.lineTo(3, 3)
                ctx.lineTo(3, 17)
                ctx.lineTo(8, 17)

                ctx.moveTo(8, 10)
                ctx.lineTo(17, 10)

                ctx.moveTo(13, 6)
                ctx.lineTo(17, 10)
                ctx.lineTo(13, 14)
                break

            case "performance":
                ctx.moveTo(11, 2)
                ctx.lineTo(4, 11)
                ctx.lineTo(9, 11)
                ctx.lineTo(8, 18)
                ctx.lineTo(16, 8)
                ctx.lineTo(11, 8)
                ctx.closePath()
                break

            case "balanced":
                ctx.moveTo(10, 3)
                ctx.lineTo(10, 17)

                ctx.moveTo(5, 17)
                ctx.lineTo(15, 17)

                ctx.moveTo(3, 6)
                ctx.lineTo(17, 6)

                ctx.moveTo(5, 6)
                ctx.lineTo(2, 12)
                ctx.lineTo(8, 12)
                ctx.closePath()

                ctx.moveTo(15, 6)
                ctx.lineTo(12, 12)
                ctx.lineTo(18, 12)
                ctx.closePath()
                break

            case "saver":
                ctx.moveTo(4, 16)

                ctx.bezierCurveTo(
                    0, 4,
                    13, 2,
                    17, 3
                )

                ctx.bezierCurveTo(
                    17, 16,
                    7, 19,
                    4, 16
                )

                ctx.moveTo(3, 18)
                ctx.lineTo(13, 7)
                break
            }

            ctx.stroke()
        }
    }

    NumberAnimation {
        id: entrance

        target: panel
        property: "opacity"

        from: 0
        to: 1

        duration: 180

        easing.type: Easing.OutCubic
    }
}