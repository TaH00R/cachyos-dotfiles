import QtQuick
import Quickshell
import Quickshell.Io

// Reduced motion, set with `ambient motion reduced|full`.
Item {
    id: root

    property bool reduced: false

    FileView {
        path: Quickshell.env("HOME")
            + "/.local/state/personal/ambient/settings.json"

        printErrors: false

        onLoaded: {
            try {
                root.reduced = JSON.parse(text()).reducedMotion === true
            } catch (error) {
                console.warn("Ambient settings:", error)
            }
        }
    }
}
