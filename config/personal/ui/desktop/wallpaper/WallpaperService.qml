import QtQuick
import Quickshell
import Quickshell.Io

Item {
    id: root

    property var importQueue: []
    property bool importing: false
    property string lastImported: ""

    property var wallpapers: []

    property bool initialized: false

    property var thumbnails: ({})
    property var thumbnailQueue: []
    property var activeThumbnails: []

    function thumbnailFor(path, cached) {
        if (!path)
            return ""

        return cached || thumbnails[path] || ""
    }

    function requestThumbnail(path, cached, priority) {
        if (!path || cached)
            return

        if (Object.prototype.hasOwnProperty.call(thumbnails, path))
            return

        if (activeThumbnails.includes(path))
            return

        let queue = thumbnailQueue.filter(item => item !== path)

        if (priority)
            queue.unshift(path)
        else
            queue.push(path)

        thumbnailQueue = queue

        if (!thumbnailProcess.running)
            thumbnailTimer.restart()
    }

    function processThumbnails() {
        if (thumbnailProcess.running || !thumbnailQueue.length)
            return

        activeThumbnails = thumbnailQueue.slice(0, 8)
        thumbnailQueue = thumbnailQueue.slice(8)

        thumbnailProcess.command = [
            "python3",
            backend,
            "thumbnail-batch",
            ...activeThumbnails
        ]

        thumbnailProcess.running = true
    }

    Timer {
        id: thumbnailTimer

        interval: 25
        repeat: false

        onTriggered: root.processThumbnails()
    }

    Process {
        id: thumbnailProcess

        stdout: StdioCollector {
            id: thumbnailOutput
        }

        onExited: code => {
            if (code === 0) {
                try {
                    const results = JSON.parse(thumbnailOutput.text)

                    root.thumbnails = Object.assign(
                        {},
                        root.thumbnails,
                        results
                    )
                } catch (error) {
                    console.warn("Wallpaper thumbnails:", error)
                }
            }

            root.activeThumbnails = []

            if (root.thumbnailQueue.length)
                thumbnailTimer.restart()
        }
    }
    property var preview: ({})
    property var settings: ({})

    property string selectedPath: ""
    property string mode: "auto"
    property string transition: "fade"

    property string errorMessage: ""

    property bool loading: listProcess.running
    property bool previewing: previewProcess.running
    property bool applying: applyProcess.running
    property bool favouriteBusy: favouriteProcess.running

    property string requestedPath: ""
    property string requestedMode: ""

    signal applied()
    signal failed(string message)

    readonly property string backend:
        Quickshell.env("HOME")
        + "/.config/personal/wallpapers/manager.py"


    function importImages(urls) {
        if (importing || applying || loading)
            return

        const paths = []

        for (const url of urls) {
            const value = String(url)

            if (value.startsWith("file:///"))
                paths.push(decodeURIComponent(value.slice(7)))
        }

        if (!paths.length)
            return

        importQueue = paths
        importing = true
        errorMessage = ""

        importNext()
    }

    function importNext() {
        if (!importQueue.length) {
            importing = false

            if (lastImported)
                select(lastImported)

            refresh()
            return
        }

        const path = importQueue[0]

        importQueue = importQueue.slice(1)

        importProcess.command = [
            "python3",
            backend,
            "import",
            path
        ]

        importProcess.running = true
    }

    Process {
        id: importProcess

        stdout: StdioCollector {
            id: importOutput
        }

        stderr: StdioCollector {
            id: importError
        }

        onExited: code => {
            if (code === 0) {
                try {
                    root.lastImported =
                        JSON.parse(importOutput.text).path
                } catch (error) {
                    root.errorMessage = String(error)
                }
            } else {
                root.errorMessage = importError.text
            }

            Qt.callLater(root.importNext)
        }
    }

    function refresh() {
        if (listProcess.running)
            return

        errorMessage = ""

        listProcess.command = [
            "python3",
            backend,
            "library"
        ]

        listProcess.running = true
    }

    function select(path) {
        if (applying)
            return

        if (selectedPath !== path)
            preview = ({})

        selectedPath = path

        previewDebounce.restart()
    }

    function requestPreview() {
        if (!selectedPath || applying)
            return

        if (previewProcess.running) {
            previewDebounce.restart()
            return
        }

        requestedPath = selectedPath
        requestedMode = mode

        previewProcess.command = [
            "python3",
            backend,
            "preview",
            requestedPath,
            "--mode",
            requestedMode
        ]

        previewProcess.running = true
    }

    function randomSelect() {
        if (!wallpapers.length || applying)
            return

        const choices = wallpapers.filter(
            item => item.path !== selectedPath
        )

        const pool = choices.length
            ? choices
            : wallpapers

        select(
            pool[Math.floor(
                Math.random() * pool.length
            )].path
        )
    }

    function apply() {
        if (
            applying
            || previewing
            || !selectedPath
            || preview.wallpaper !== selectedPath
            || preview.preference !== mode
        )
            return

        errorMessage = ""

        applyProcess.command = [
            "python3",
            backend,
            "set",
            selectedPath,
            "--mode",
            mode,
            "--transition",
            transition
        ]

        applyProcess.running = true
    }

    function toggleFavourite() {
        if (!selectedPath || favouriteBusy || applying)
            return

        favouriteProcess.command = [
            "python3",
            backend,
            "favourite",
            selectedPath
        ]

        favouriteProcess.running = true
    }

    onModeChanged: {
        preview = ({})

        if (selectedPath)
            previewDebounce.restart()
    }

    Timer {
        id: previewDebounce

        interval: 150
        repeat: false

        onTriggered: root.requestPreview()
    }

    Process {
        id: listProcess

        stdout: StdioCollector {
            id: listOutput
        }

        stderr: StdioCollector {
            id: listError
        }

        onExited: code => {
            if (code !== 0) {
                root.errorMessage = listError.text
                return
            }

            try {
                const result = JSON.parse(listOutput.text)

                root.settings = result.settings

                if (!root.initialized) {
                    root.mode = result.settings.preference || "auto"
                    root.transition = result.settings.transition || "fade"
                    root.selectedPath = result.settings.wallpaper || ""
                    root.initialized = true
                }

                root.wallpapers = result.wallpapers

                if (
                    !root.selectedPath
                    && root.wallpapers.length
                ) {
                    root.selectedPath =
                        root.wallpapers[0].path
                }

                root.requestPreview()

            } catch (error) {
                root.errorMessage = String(error)
            }
        }
    }

    Process {
        id: previewProcess

        stdout: StdioCollector {
            id: previewOutput
        }

        stderr: StdioCollector {
            id: previewError
        }

        onExited: code => {
            if (
                root.requestedPath !== root.selectedPath
                || root.requestedMode !== root.mode
            ) {
                previewDebounce.restart()
                return
            }

            if (code !== 0) {
                root.errorMessage = previewError.text
                return
            }

            try {
                root.preview = JSON.parse(
                    previewOutput.text
                )

                root.errorMessage = ""
            } catch (error) {
                root.errorMessage = String(error)
            }
        }
    }

    Process {
        id: favouriteProcess

        stdout: StdioCollector {
            id: favouriteOutput
        }

        stderr: StdioCollector {
            id: favouriteError
        }

        onExited: code => {
            if (code !== 0) {
                root.errorMessage = favouriteError.text
                return
            }

            try {
                const result = JSON.parse(
                    favouriteOutput.text
                )

                root.wallpapers = root.wallpapers.map(
                    item => item.path === result.wallpaper
                        ? Object.assign({}, item, {
                            favourite: result.favourite
                        })
                        : item
                )

            } catch (error) {
                root.errorMessage = String(error)
            }
        }
    }

    Process {
        id: applyProcess

        stdout: StdioCollector {
            id: applyOutput
        }

        stderr: StdioCollector {
            id: applyError
        }

        onExited: code => {
            if (code !== 0) {
                root.errorMessage =
                    applyError.text
                    || "Unable to apply wallpaper"

                root.failed(root.errorMessage)
                return
            }

            try {
                const result = JSON.parse(
                    applyOutput.text
                )

                if (result.warnings?.length) {
                    root.errorMessage =
                        result.warnings.join("\n")

                    return
                }

                root.applied()

            } catch (error) {
                root.errorMessage = String(error)
            }
        }
    }

    Component.onCompleted: {
        root.refresh()
    }
}