import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import "shared" as Shared

// The window shared by System, File, Network, Desktop and Sound and screen tools. Each is a program of its own,
// so it uses nothing while closed and can't take the desktop shell down with it.
ShellRoot {
    id: root

    readonly property var theme: Shared.AdaptiveTheme

    required property string title
    required property var pages

    property string page: ""
    readonly property var current: pages.find(p => p.id === page) || pages[0]

    property var data: null
    property var options: ({})
    property string filter: ""
    property var order: ["", false]
    property string selected: ""
    property var details: null
    property bool loading: false
    property bool busy: false
    property string problem: ""
    property string toast: ""
    property bool toastBad: false

    // The filtered and sorted rows. The model only holds their number, so a
    // refresh changes the text in place and never moves the scroll position.
    property var shown: []
    ListModel { id: slots }

    readonly property var selectedRow: data?.rows.find(r => r.id === selected) ?? null

    property int loadId: 0
    property int actId: 0
    property string progress: ""

    function open(id, wanted, filled) {
        if (!pages.some(p => p.id === id))
            return

        // Moving inside a page keeps what is on screen until the answer comes.
        if (id !== page || !filled)
            data = null

        page = id
        options = filled ?? {}
        selected = ""
        details = null
        problem = ""
        search.text = ""
        order = ["", false]
        filter = wanted ?? ""
        load(wanted === undefined)
    }

    function step(by) {
        const index = pages.findIndex(p => p.id === page)
        open(pages[(index + by + pages.length) % pages.length].id)
    }

    property int request: 0

    function load(first, fresh) {
        const mine = ++request
        const moved = first === true
        loading = true
        progress = ""
        backend.cancel(loadId)

        loadId = backend.ask({
            kind: "load", page: page,
            options: fresh ? Object.assign({ fresh: true }, options) : options
        }, (answer, error) => {
            if (mine !== request)
                return

            loading = false
            problem = error

            if (!answer) {
                arrange()
                return
            }

            const fresh = data === null
            data = answer

            if (moved) {
                order = answer.order ?? ["", false]
                if (!filter)
                    filter = answer.filters?.[0]?.[0] ?? ""
            }

            arrange()

            if (fresh || moved)
                list.positionViewAtBeginning()
            if (selected && !selectedRow) {
                selected = ""
                details = null
            }
            if (answer.refresh)
                refresher.interval = answer.refresh
        }, text => {
            if (mine === request)
                progress = text
        })
    }

    function arrange() {
        if (!data || problem) {
            shown = []
            slots.clear()
            return
        }

        const words = search.text.toLowerCase().split(/\s+/).filter(w => w)
        const rows = data.rows.filter(row => {
            if (filter && !row.tags.includes(filter))
                return false
            const text = Object.values(row.cells).join(" ").toLowerCase()
            return words.every(word => text.includes(word))
        })
        const [key, down] = order

        if (key) {
            const value = row => row.sort[key] ?? row.cells[key] ?? ""
            rows.sort((a, b) => {
                const x = value(a), y = value(b)
                const by = typeof x === "number" && typeof y === "number"
                           ? x - y : String(x).localeCompare(String(y))
                return down ? -by : by
            })
        }

        shown = rows
        while (slots.count > rows.length)
            slots.remove(slots.count - 1)
        while (slots.count < rows.length)
            slots.append({})
    }

    function sortBy(key) {
        const numeric = data.rows.some(r => typeof r.sort[key] === "number")
        order = order[0] === key ? [key, !order[1]] : [key, numeric]
        arrange()
    }

    function select(id) {
        if (data?.plain)
            return

        selected = id
        details = null
        const from = page

        backend.ask({ kind: "detail", page: from, row: id, options: options }, (answer, error) => {
            if (page === from && selected === id)
                details = answer ?? { lines: [], text: error }
        })
    }

    function move(by) {
        if (!shown.length || data?.plain)
            return

        const index = shown.findIndex(r => r.id === selected)
        const next = index < 0 ? 0 : Math.max(0, Math.min(shown.length - 1, index + by))
        select(shown[next].id)
        list.positionViewAtIndex(next, ListView.Contain)
    }

    function say(text, bad) {
        toast = text
        toastBad = bad === true
        toastTimer.interval = bad ? 9000 : 5000
        toastTimer.restart()
    }

    function activate(row) {
        const name = data?.activate?.find(a => row.actions.includes(a))

        if (name && !loading)
            start(name, row)
    }

    function stop() {
        backend.cancel(loading ? loadId : actId)
    }

    // Everything needed is captured here, so a refresh or another page can't
    // change what a confirmation applies to.
    function start(name, row) {
        const info = data?.actions[name]

        if (!info || busy)
            return

        if (name === "goto") {
            const [target, wanted] = row.values.goto.split(":")
            open(target, wanted || undefined)
            return
        }

        const from = page
        const title = (row?.cells.name ?? "").trim()
        const filled = Object.assign({}, options)
        const go = form => perform(from, name, row?.id ?? "", form, filled)
        const fill = text => text.replace("{name}", title).replace("{short}", row?.values.short ?? "")

        if (!info.confirm && !info.form.length) {
            go({})
            return
        }

        dialog.then = go
        dialog.open({
            title: row ? info.label + ": " + title : info.label,
            message: fill(info.confirm),
            warn: info.confirm ? row?.warn ?? "" : "",
            form: info.form.map(f => f.must
                ? Object.assign({}, f, { label: fill(f.label), must: fill(f.must) }) : f),
            values: row?.values,
            confirm: info.form.length && !info.confirm ? "Save" : info.label,
            danger: info.danger
        })
    }

    function perform(from, name, id, form, filled) {
        busy = true
        progress = ""

        actId = backend.ask({
            kind: "act", page: from, action: name, row: id, form: form, options: filled
        }, (answer, error) => {
            busy = false

            if (answer?.open) {
                if (page === from)
                    open(answer.open.page, undefined, answer.open.options)
                return
            }

            if (error) {
                say(error, true)
            } else {
                say(answer.message)

                if (answer.output) {
                    const next = answer.next
                    dialog.then = next ? () => perform(from, next, "", {}, filled) : null
                    dialog.open({
                        title: answer.title, output: answer.output,
                        confirm: next ? data?.actions[next]?.label ?? "" : ""
                    })
                }
            }

            if (page === from) {
                load()
                if (id && id === selected)
                    select(id)
            }
        }, text => progress = text)
    }

    // For sliders: no button is blocked and nothing pops up unless it fails.
    function nudge(name, id, form, done) {
        const from = page
        backend.ask({ kind: "act", page: from, action: name, row: id, form: form, options: options }, (answer, error) => {
            if (error)
                say(error, true)
            done()
        })
    }

    Backend { id: backend }

    Timer {
        id: refresher
        interval: 2500
        repeat: true
        running: !!root.data?.refresh && window.visible
        onTriggered: {
            if (!root.loading && !root.busy)
                root.load()
        }
    }

    Timer {
        id: typing
        interval: 250
        onTriggered: root.load()
    }

    Timer {
        id: toastTimer
        onTriggered: root.toast = ""
    }

    IpcHandler {
        target: "tools"

        function open(page: string): void {
            if (page && page !== root.page)
                root.open(page)
        }

        function status(): string {
            return JSON.stringify({
                page: root.page, rows: root.shown.length, loading: root.loading,
                problem: root.problem, selected: root.selected, toast: root.toast
            })
        }
    }

    Component.onCompleted: open(Quickshell.env("TOOLS_PAGE") || pages[0].id)

    FloatingWindow {
        id: window

        title: root.title
        implicitWidth: 1180
        implicitHeight: 700
        minimumSize: Qt.size(860, 480)
        color: root.theme.background

        onVisibleChanged: {
            if (!visible)
                Qt.quit()
        }

        Item {
            anchors.fill: parent
            focus: true

            Shortcut { sequence: "Ctrl+F"; onActivated: search.input.forceActiveFocus() }
            Shortcut { sequences: ["F5", "Ctrl+R"]; onActivated: root.load(false, true) }
            Shortcut { sequences: ["Ctrl+Tab", "Ctrl+PgDown"]; enabled: !dialog.visible; onActivated: root.step(1) }
            Shortcut { sequences: ["Ctrl+Shift+Tab", "Ctrl+PgUp"]; enabled: !dialog.visible; onActivated: root.step(-1) }
            Shortcut { sequence: "Down"; enabled: !dialog.visible; onActivated: root.move(1) }
            Shortcut { sequence: "Up"; enabled: !dialog.visible; onActivated: root.move(-1) }
            Shortcut {
                sequence: "Escape"
                onActivated: {
                    if (dialog.visible) dialog.close()
                    else if (search.text) search.text = ""
                    else if (root.selected) { root.selected = ""; root.details = null }
                    else Qt.quit()
                }
            }

            RowLayout {
                anchors.fill: parent
                spacing: 0

                Rectangle {
                    Layout.preferredWidth: 184
                    Layout.fillHeight: true
                    color: root.theme.mantle

                    Column {
                        anchors.fill: parent
                        anchors.topMargin: 14

                        Repeater {
                            model: root.pages

                            Rectangle {
                                id: tab

                                required property var modelData
                                readonly property bool active: root.page === modelData.id

                                width: parent.width
                                height: 36
                                color: active ? root.theme.selectedSurface
                                       : tabMouse.containsMouse ? root.theme.surface : "transparent"

                                Rectangle {
                                    width: 2
                                    height: parent.height
                                    visible: tab.active
                                    color: root.theme.accent
                                }

                                Label {
                                    x: 16
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: tab.modelData.icon
                                    font.pixelSize: 16
                                    color: tab.active ? root.theme.accent : root.theme.muted
                                }

                                Label {
                                    x: 42
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: tab.modelData.name
                                    color: tab.active ? root.theme.foreground : root.theme.secondary
                                }

                                MouseArea {
                                    id: tabMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: root.open(tab.modelData.id)
                                }
                            }
                        }
                    }
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.margins: 18
                    spacing: 12

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8

                        Label {
                            text: root.current.name
                            font.pixelSize: 18
                            font.weight: Font.DemiBold
                        }

                        Label {
                            Layout.fillWidth: true
                            Layout.leftMargin: 8
                            text: root.busy ? root.progress || "Working…"
                                  : root.loading && root.progress ? root.progress
                                  : root.loading && root.data && !root.data.refresh ? "Loading…"
                                  : root.data ? root.data.summary ?? "" : root.loading ? "Loading…" : ""
                            color: root.theme.muted
                        }

                        Repeater {
                            model: root.data?.toolbar ?? []

                            Pill {
                                required property string modelData
                                label: root.data?.actions[modelData]?.label ?? ""
                                enabled: !root.busy && (!root.loading || !!root.data?.refresh)
                                onClicked: root.start(modelData, null)
                            }
                        }

                        Pill {
                            // Only for work long enough to report how far it is.
                            visible: root.progress !== "" && (root.loading || root.busy)
                            label: "Stop"
                            danger: true
                            onClicked: root.stop()
                        }

                        Pill {
                            visible: !root.data?.refresh
                            label: "Refresh"
                            enabled: !root.loading
                            onClicked: root.load(false, true)
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        visible: !!root.data?.cards
                        spacing: 8

                        Repeater {
                            // A number, so the graphs stay and only their data changes.
                            model: root.data?.cards?.length ?? 0

                            Graph {
                                required property int index
                                info: root.data?.cards?.[index] ?? {}
                                Layout.fillWidth: true
                                Layout.preferredWidth: 1
                                Layout.preferredHeight: 118
                            }
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        visible: (root.data?.inputs?.length ?? 0) > 0
                        spacing: 10

                        Repeater {
                            model: root.data?.inputs?.length ?? 0

                            RowLayout {
                                id: entry

                                required property int index
                                readonly property var info: root.data?.inputs?.[index] ?? null

                                Layout.fillWidth: true
                                spacing: 6

                                function sync() {
                                    if (info && !(info.live && box.input.activeFocus))
                                        box.text = info.value
                                }

                                onInfoChanged: sync()
                                Component.onCompleted: sync()

                                Label {
                                    text: entry.info?.label ?? ""
                                    color: root.theme.muted
                                }

                                Field {
                                    id: box
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 28
                                    onTextChanged: {
                                        if (!entry.info || (root.options[entry.info.id] ?? entry.info.value) === text)
                                            return
                                        root.options = Object.assign({}, root.options, { [entry.info.id]: text })
                                        if (entry.info.live)
                                            typing.restart()
                                    }
                                    onAccepted: {
                                        root.options = Object.assign({}, root.options, { [entry.info.id]: text })
                                        root.load(true)
                                    }
                                }

                                Pill {
                                    visible: entry.info?.browse ?? false
                                    label: "Browse"
                                    onClicked: backend.ask({ kind: "browse" }, answer => {
                                        if (answer?.path) {
                                            box.text = answer.path
                                            box.accepted()
                                        }
                                    })
                                }
                            }
                        }
                    }

                    Flow {
                        Layout.fillWidth: true
                        spacing: 4

                        Field {
                            id: search
                            width: 220
                            height: 28
                            placeholder: "Search (Ctrl+F)"
                            onTextChanged: root.arrange()
                        }

                        Repeater {
                            model: root.data?.filters ?? []

                            Pill {
                                required property var modelData
                                label: modelData[1]
                                lit: root.filter === modelData[0]
                                onClicked: {
                                    root.filter = modelData[0]
                                    root.arrange()
                                    list.positionViewAtBeginning()
                                }
                            }
                        }

                        Repeater {
                            model: root.data?.selects ?? []

                            Pill {
                                required property var modelData
                                // Each click moves on to the next choice.
                                label: modelData.value + " \uf0dc"
                                onClicked: {
                                    const all = modelData.options
                                    const next = all[(all.indexOf(modelData.value) + 1) % all.length]
                                    root.options = Object.assign({}, root.options, { [modelData.id]: next })
                                    root.load()
                                }
                            }
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        spacing: 14

                        ColumnLayout {
                            id: table

                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            spacing: 0

                            readonly property var columns: root.data?.columns ?? []
                            readonly property int free: columns.filter(c => !c.width).length

                            // Fixed columns shrink together when the details are open.
                            readonly property real fixed: columns.reduce((sum, c) => sum + c.width, 0)
                            readonly property real room: Math.max(0, width - 20 - Math.max(0, columns.length - 1) * 10)
                            readonly property real squeeze: fixed ? Math.min(1, room * 0.68 / fixed) : 1

                            function span(column) {
                                return column.width ? column.width * squeeze
                                                    : (room - fixed * squeeze) / free
                            }

                            Row {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 28
                                leftPadding: 10
                                spacing: 10

                                Repeater {
                                    model: table.columns

                                    Label {
                                        required property var modelData
                                        width: table.span(modelData)
                                        height: 28
                                        verticalAlignment: Text.AlignVCenter
                                        horizontalAlignment: modelData.right ? Text.AlignRight : Text.AlignLeft
                                        color: root.order[0] === modelData.key ? root.theme.accent : root.theme.muted
                                        text: modelData.title + (root.order[0] === modelData.key
                                                                 ? root.order[1] ? " ↓" : " ↑" : "")

                                        MouseArea {
                                            anchors.fill: parent
                                            cursorShape: Qt.PointingHandCursor
                                            onClicked: root.sortBy(parent.modelData.key)
                                        }
                                    }
                                }
                            }

                            Rectangle {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 1
                                color: root.theme.divider
                            }

                            ListView {
                                id: list

                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                clip: true
                                model: slots
                                boundsBehavior: Flickable.StopAtBounds
                                reuseItems: true

                                delegate: Rectangle {
                                    id: line

                                    required property int index
                                    readonly property var row: root.shown[index] ?? null
                                    readonly property bool active: row !== null && row.id === root.selected

                                    width: ListView.view.width
                                    height: 28
                                    color: active ? root.theme.selectedSurface
                                           : lineMouse.containsMouse ? root.theme.surface : "transparent"

                                    Row {
                                        anchors.fill: parent
                                        leftPadding: 10
                                        spacing: 10

                                        Repeater {
                                            model: table.columns

                                            Item {
                                                id: cell

                                                required property var modelData
                                                required property int index
                                                readonly property real part: modelData.bar
                                                    ? line.row?.sort[modelData.key] ?? -1 : -1

                                                width: table.span(modelData)
                                                height: 28

                                                Label {
                                                    anchors.fill: parent
                                                    visible: !cell.modelData.bar
                                                    verticalAlignment: Text.AlignVCenter
                                                    horizontalAlignment: cell.modelData.right
                                                                         ? Text.AlignRight : Text.AlignLeft
                                                    text: line.row?.cells[cell.modelData.key] ?? ""
                                                    color: {
                                                        const tone = line.row?.tone
                                                        const mark = ["state", "status", "level", "cpu", "value"]
                                                            .includes(cell.modelData.key)
                                                        if (mark && tone === "bad") return root.theme.danger
                                                        if (mark && tone === "warn") return root.theme.warning
                                                        if (mark && tone === "ok") return root.theme.success
                                                        if (tone === "muted") return root.theme.muted
                                                        return cell.index === 0 ? root.theme.foreground
                                                                                : root.theme.secondary
                                                    }
                                                }

                                                Rectangle {
                                                    visible: cell.part >= 0
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    width: parent.width
                                                    height: 6
                                                    color: root.theme.elevated

                                                    Rectangle {
                                                        id: fill
                                                        width: parent.width * Math.max(0, Math.min(100, slider.held >= 0 ? slider.held : cell.part)) / 100
                                                        height: parent.height
                                                        color: line.row?.tone === "bad" ? root.theme.danger
                                                               : line.row?.tone === "warn" ? root.theme.warning
                                                               : root.theme.accent
                                                    }

                                                    Rectangle {
                                                        visible: slider.visible
                                                        x: Math.max(0, Math.min(parent.width - width, fill.width - width / 2))
                                                        anchors.verticalCenter: parent.verticalCenter
                                                        width: 6; height: 16
                                                        color: slider.containsMouse || slider.pressed ? root.theme.foreground : root.theme.accent
                                                    }
                                                }

                                                // Columns with "slide" name the action that takes the new value.
                                                MouseArea {
                                                    id: slider

                                                    property real held: -1
                                                    property bool sending: false
                                                    property real sent: -1
                                                    property string target: ""

                                                    anchors.fill: parent
                                                    visible: !!cell.modelData.slide && cell.part >= 0
                                                    hoverEnabled: true
                                                    preventStealing: true
                                                    cursorShape: Qt.PointingHandCursor

                                                    function follow(x) {
                                                        held = Math.round(Math.max(0, Math.min(1, x / width)) * 1000) / 10
                                                        push()
                                                    }

                                                    // One request at a time; the last position always arrives.
                                                    function push() {
                                                        if (sending)
                                                            return
                                                        if (held === sent) {
                                                            if (!pressed) {
                                                                settle.restart()
                                                                root.load()
                                                            }
                                                            return
                                                        }
                                                        sending = true
                                                        sent = held
                                                        root.nudge(cell.modelData.slide, target, { slide: String(held) }, () => {
                                                            sending = false
                                                            push()
                                                        })
                                                    }

                                                    onPressed: mouse => {
                                                        settle.stop()
                                                        target = line.row.id
                                                        sent = -1
                                                        follow(mouse.x)
                                                    }
                                                    onPositionChanged: mouse => { if (pressed) follow(mouse.x) }
                                                    onReleased: push()

                                                    // Show the chosen place until the refreshed page has it too.
                                                    Timer { id: settle; interval: 700; onTriggered: slider.held = -1 }
                                                }
                                            }
                                        }
                                    }

                                    MouseArea {
                                        id: lineMouse
                                        z: -1  // Sliders come first.
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        onDoubleClicked: {
                                            if (line.row)
                                                root.activate(line.row)
                                        }
                                        onClicked: {
                                            if (line.row?.values.goto)
                                                root.start("goto", line.row)
                                            else if (line.row)
                                                root.select(line.row.id)
                                        }
                                    }
                                }

                                Rectangle {
                                    anchors.right: parent.right
                                    visible: list.visibleArea.heightRatio < 1
                                    y: list.visibleArea.yPosition * list.height
                                    width: 3
                                    height: Math.max(20, list.visibleArea.heightRatio * list.height)
                                    color: root.theme.pressed
                                }

                                Label {
                                    anchors.centerIn: parent
                                    width: Math.min(implicitWidth, parent.width - 40)
                                    wrapMode: Text.Wrap
                                    horizontalAlignment: Text.AlignHCenter
                                    visible: root.problem !== "" || root.data !== null && !root.shown.length
                                    text: root.problem || root.data?.empty || "Nothing here"
                                    color: root.problem ? root.theme.danger : root.theme.muted
                                }
                            }
                        }

                        Rectangle {
                            Layout.preferredWidth: 330
                            Layout.fillHeight: true
                            visible: root.selectedRow !== null
                            color: root.theme.surface

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 14
                                spacing: 10

                                Label {
                                    Layout.fillWidth: true
                                    text: (root.selectedRow?.cells.name ?? root.selectedRow?.cells.source ?? "").trim()
                                    font.pixelSize: 14
                                    font.weight: Font.DemiBold
                                    wrapMode: Text.WrapAnywhere
                                    maximumLineCount: 3
                                }

                                Flow {
                                    Layout.fillWidth: true
                                    visible: (root.selectedRow?.actions.length ?? 0) > 0
                                    spacing: 4

                                    Repeater {
                                        // Joined, so a refresh rebuilds the buttons only when they change.
                                        readonly property string names: root.selectedRow?.actions.join(" ") ?? ""
                                        model: names ? names.split(" ") : []

                                        Pill {
                                            required property string modelData
                                            label: root.data?.actions[modelData]?.label ?? ""
                                            danger: root.data?.actions[modelData]?.danger ?? false
                                            enabled: !root.busy
                                            onClicked: root.start(modelData, root.selectedRow)
                                        }
                                    }
                                }

                                Flickable {
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    contentHeight: info.implicitHeight
                                    boundsBehavior: Flickable.StopAtBounds
                                    clip: true

                                    Column {
                                        id: info
                                        width: parent.width
                                        spacing: 8

                                        Repeater {
                                            model: root.details?.lines ?? []

                                            Column {
                                                required property var modelData
                                                width: info.width

                                                Label {
                                                    text: parent.modelData[0]
                                                    color: root.theme.muted
                                                    font.pixelSize: 11
                                                }

                                                Label {
                                                    width: parent.width
                                                    text: parent.modelData[1]
                                                    wrapMode: Text.WrapAnywhere
                                                }
                                            }
                                        }

                                        TextEdit {
                                            width: parent.width
                                            text: root.details?.text ?? ""
                                            textFormat: TextEdit.PlainText
                                            readOnly: true
                                            selectByMouse: true
                                            wrapMode: TextEdit.WrapAnywhere
                                            color: root.theme.secondary
                                            selectionColor: root.theme.accent
                                            font.family: "CaskaydiaCove Nerd Font Mono"
                                            font.pixelSize: 11
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }

            Rectangle {
                visible: root.toast !== ""
                anchors.bottom: parent.bottom
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.bottomMargin: 18
                width: Math.min(toastText.implicitWidth + 32, parent.width - 80)
                height: toastText.height + 18
                color: root.theme.elevated
                border.width: 1
                border.color: root.toastBad ? root.theme.danger : root.theme.accent

                Label {
                    id: toastText
                    anchors.centerIn: parent
                    width: Math.min(implicitWidth, window.width - 112)
                    text: root.toast
                    wrapMode: Text.Wrap
                    maximumLineCount: 6
                }

                MouseArea { anchors.fill: parent; onClicked: root.toast = "" }
            }

            Dialog {
                id: dialog
                property var then: null
                onAccepted: values => {
                    if (then)
                        then(values)
                }
            }
        }
    }
}
