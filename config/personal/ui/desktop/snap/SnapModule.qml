import QtQuick
import Quickshell
import Quickshell.Io

// The screenshot area selector. scripts/snap captures the screen first and
// hands the picture over; this shows it frozen and returns the chosen area.
Scope {
    id: root

    property string frame: ""

    // Open windows when the picture was taken, topmost first.
    property var windows: []

    readonly property bool active: frame.length > 0

    readonly property string script:
        Quickshell.env("HOME") + "/.config/personal/scripts/snap"

    // The selector must not be destroyed inside its own mouse handler, so it
    // is hidden at once and removed a moment later.
    property bool closing: false

    function close() {
        const path = frame

        closing = true

        Qt.callLater(() => {
            root.frame = ""
            root.closing = false
        })

        return path
    }

    function finish(x, y, width, height) {
        if (!active || closing)
            return

        Quickshell.execDetached([
            script, "crop", close(),
            Math.round(x) + "," + Math.round(y) + " "
                + Math.round(width) + "x" + Math.round(height)
        ])
    }

    function cancel() {
        if (!active || closing)
            return

        Quickshell.execDetached(["rm", "-f", "--", close()])
    }

    LazyLoader {
        active: root.active

        Variants {
            model: Quickshell.screens

            SnapSelector {
                required property var modelData

                screen: modelData
                frame: root.frame
                visible: !root.closing
                windows: root.windows

                onChosen: (x, y, width, height) =>
                    root.finish(x, y, width, height)

                onCancelled: root.cancel()
            }
        }
    }

    IpcHandler {
        target: "snap"

        function select(path: string, windows: string): string {
            if (root.active)
                return "busy"

            try {
                root.windows = JSON.parse(windows).windows || []
            } catch (error) {
                root.windows = []
            }

            root.frame = path
            return "ok"
        }

        function cancel(): void {
            root.cancel()
        }
    }
}
