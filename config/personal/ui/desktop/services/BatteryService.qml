import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.UPower

Scope {
    id: root

    readonly property var battery: UPower.displayDevice

    readonly property bool ready:
        (battery?.ready ?? false)
        && (battery?.isPresent ?? false)

    readonly property int percentage:
        Math.round((battery?.percentage ?? 0) * 100)

    readonly property bool onBattery:
        UPower.onBattery

    property bool initialized: false
    property bool previousOnBattery: false
    property bool lowNotified: false
    property bool criticalNotified: false

    function notify(title, message, urgency) {
        Quickshell.execDetached([
            "notify-send",
            "--app-name=Power",
            "--urgency=" + urgency,
            "--icon=battery",
            title,
            message
        ])
    }

    function evaluate() {
        if (!ready) {
            criticalTimer.stop()
            return
        }

        if (!initialized) {
            initialized = true
            previousOnBattery = onBattery
        }

        if (previousOnBattery !== onBattery) {
            notify(
                onBattery
                    ? "Charger disconnected"
                    : "Charger connected",
                "Battery at " + percentage + "%",
                "normal"
            )

            previousOnBattery = onBattery
        }

        if (!onBattery || percentage > 20)
            lowNotified = false

        if (!onBattery || percentage > 5) {
            criticalNotified = false
            criticalTimer.stop()
        }

        if (onBattery && percentage <= 5) {
            if (!criticalNotified) {
                criticalNotified = true
                lowNotified = true

                notify(
                    "Critical battery",
                    "Connect the charger. Suspending in two minutes.",
                    "critical"
                )

                criticalTimer.start()
            }

            return
        }

        if (onBattery && percentage <= 20 && !lowNotified) {
            lowNotified = true

            notify(
                "Low battery",
                "Battery remaining: " + percentage + "%",
                "normal"
            )
        }
    }

    onReadyChanged: evaluate()
    onPercentageChanged: evaluate()
    onOnBatteryChanged: evaluate()

    Component.onCompleted: evaluate()

    Timer {
        id: criticalTimer

        interval: 120000
        repeat: false

        onTriggered: {
            if (root.ready
                && root.onBattery
                && root.percentage <= 5) {
                suspendProcess.running = true
            }
        }
    }

    Process {
        id: suspendProcess

        command: [
            "systemctl",
            "suspend"
        ]

        onExited: code => {
            if (code !== 0) {
                root.notify(
                    "Suspend failed",
                    "Connect the charger immediately.",
                    "critical"
                )
            }
        }
    }
}
