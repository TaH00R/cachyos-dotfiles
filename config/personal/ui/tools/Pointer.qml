import QtQuick
import Quickshell
import Quickshell.Io

// Where the pointer is on one screen, kept up to date by deskctl.py.
Item {
    id: root

    property var screen
    property bool known: false
    property real globalX: 0
    property real globalY: 0
    readonly property bool inside: x >= 0 && y >= 0 && x < screen.width && y < screen.height

    x: globalX - screen.x
    y: globalY - screen.y

    Process {
        running: true
        command: [Quickshell.env("HOME") + "/.config/personal/tools/deskctl.py", "pointer"]
        stdout: SplitParser {
            onRead: line => {
                const [x, y] = line.trim().split(/\s+/).map(Number)
                if (!isNaN(y)) {
                    root.globalX = x
                    root.globalY = y
                    root.known = true
                }
            }
        }
    }
}
