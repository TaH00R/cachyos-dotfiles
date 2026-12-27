import QtQuick
import Quickshell
import Quickshell.Io

Item {
    id: root

    property bool active: false
    property string kind: "text"
    property string query: ""

    property var entries: []
    property var stats: ({})

    property bool privateMode: false
    property bool loading: false

    property string errorMessage: ""
    property string pendingAction: ""

    property int generation: 0
    property int requestGeneration: -1
    property int revision: -1

    readonly property string backend:
        Quickshell.env("HOME")
        + "/.config/personal/scripts/clipboard-store"

    readonly property bool busy: actionProcess.running

    signal copied()

    function refresh() {
        if (!active || listProcess.running)
            return

        requestGeneration = generation

        loading = true

        listProcess.command = [
            backend,
            "list",
            kind,
            query
        ]

        listProcess.running = true
    }

    function refreshStatus() {
        if (!active || statusProcess.running)
            return

        statusProcess.running = true
    }

    function invalidate() {
        generation += 1
        entries = []
        loading = true

        searchTimer.restart()
    }

    function execute(args) {
        if (actionProcess.running)
            return

        errorMessage = ""
        pendingAction = args[0]

        actionProcess.command = [
            backend
        ].concat(args)

        actionProcess.running = true
    }

    function copy(id) {
        execute(["copy", String(id)])
    }

    function pin(id) {
        execute(["pin", String(id)])
    }

    function remove(id) {
        execute(["delete", String(id)])
    }

    function clear() {
        execute(["clear", kind])
    }

    function togglePrivate() {
        execute(["private", "toggle"])
    }

    onKindChanged: {
        if (active)
            invalidate()
    }

    onQueryChanged: {
        if (active)
            invalidate()
    }

    onActiveChanged: {
        if (active) {
            errorMessage = ""

            refresh()
            refreshStatus()
        } else {
            generation += 1

            searchTimer.stop()

            entries = []
            loading = false
        }
    }

    Process {
        id: listProcess

        stdout: StdioCollector {
            id: listOutput
        }

        stderr: StdioCollector {
            id: listError
        }

        onExited: (code, status) => {
            if (!root.active)
                return

            if (root.requestGeneration !== root.generation) {
                root.refresh()
                return
            }

            root.loading = false

            if (code !== 0) {
                root.errorMessage =
                    listError.text
                    || "Unable to load clipboard history"

                return
            }

            try {
                root.entries = JSON.parse(
                    listOutput.text
                )
            } catch (error) {
                root.errorMessage =
                    "Invalid clipboard response"
            }
        }
    }

    Process {
        id: statusProcess

        command: [
            root.backend,
            "status"
        ]

        stdout: StdioCollector {
            id: statusOutput
        }

        onExited: (code, status) => {
            if (code !== 0 || !root.active)
                return

            try {
                const result = JSON.parse(
                    statusOutput.text
                )

                root.stats = result
                root.privateMode = result.private

                if (result.revision !== root.revision) {
                    root.revision = result.revision

                    root.refresh()
                }
            } catch (error) {
                root.errorMessage =
                    "Unable to read clipboard status"
            }
        }
    }

    Process {
        id: actionProcess

        stdout: StdioCollector {
            id: actionOutput
        }

        stderr: StdioCollector {
            id: actionError
        }

        onExited: (code, status) => {
            const action = root.pendingAction

            root.pendingAction = ""

            if (code !== 0) {
                root.errorMessage =
                    actionError.text
                    || "Clipboard action failed"

                return
            }

            try {
                const result = JSON.parse(
                    actionOutput.text
                )

                if (result.success === false) {
                    root.errorMessage =
                        "Clipboard action failed"

                    return
                }

                if (action === "private")
                    root.privateMode = result.private

                if (action === "copy") {
                    root.copied()
                    return
                }

                root.generation += 1

                root.refresh()
                root.refreshStatus()

            } catch (error) {
                root.errorMessage =
                    "Invalid clipboard action response"
            }
        }
    }

    Timer {
        id: searchTimer

        interval: 120
        repeat: false

        onTriggered: root.refresh()
    }

    Timer {
        interval: 1500

        running: root.active

        repeat: true

        onTriggered: root.refreshStatus()
    }
}