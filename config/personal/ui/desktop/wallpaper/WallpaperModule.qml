import QtQuick
import Quickshell
import Quickshell.Io

Scope {
    id: root

    property bool opened: false

    function open() {
        opened = true
    }

    function close() {
        if (opened && windowLoader.item)
            windowLoader.item.close()
    }

    function toggle() {
        if (opened)
            close()
        else
            open()
    }

    LazyLoader {
        id: windowLoader

        active: root.opened

        WallpaperWindow {
            visible: true

            onCloseRequested: {
                Qt.callLater(() => root.opened = false)
            }
        }
    }

    IpcHandler {
        target: "wallpaper"

        function open(): void {
            root.open()
        }

        function close(): void {
            root.close()
        }

        function toggle(): void {
            root.toggle()
        }

        function status(): string {
            return root.opened
                ? "visible"
                : "hidden"
        }
    }
}