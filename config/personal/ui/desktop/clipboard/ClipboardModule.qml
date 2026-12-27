import QtQuick
import Quickshell
import Quickshell.Io

Scope {
    Theme {
        id: theme
    }

    ClipboardWindow {
        id: clipboard

        theme: theme
    }

    IpcHandler {
        target: "clipboard"

        function toggle(): void {
            clipboard.toggle()
        }

        function open(): void {
            clipboard.open()
        }

        function close(): void {
            clipboard.close()
        }

        function status(): string {
            return clipboard.visible
                   ? "visible"
                   : "hidden"
        }
    }
}