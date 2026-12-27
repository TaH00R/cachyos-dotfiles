import "../notificationstate" as State
import "../shared" as Shared
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Notifications

Scope {
    id: root

    Theme {
        id: colors
    }

    property bool doNotDisturb: false
    property bool storageReady: false

    property int unreadCount: 0
    property int totalReceived: 0
    property int countdownRevision: 0

    property var history: []
    property var activeNotifications: []

    property double previousTick: 0

    readonly property var visibleNotifications:
        activeNotifications.filter(
            item => !doNotDisturb || item.critical
        )

    FileView {
        id: historyFile

        path: Quickshell.env("HOME")
              + "/.local/state/personal/notifications/history.json"

        blockLoading: true
        atomicWrites: true
    }

    Component.onCompleted: {
        try {
            const data = JSON.parse(
                historyFile.text()
            )

            if (Array.isArray(data.history)) {
                root.history = data.history.slice(
                    0,
                    colors.maxHistory
                )
            }

            root.doNotDisturb =
                data.doNotDisturb === true

            root.updateUnread()
        } catch (error) {
            console.warn(
                "Failed to load notification history:",
                error
            )
        }

        root.storageReady = true
    }

    onHistoryChanged: {
        if (storageReady)
            saveHistory()
    }

    onDoNotDisturbChanged: {
        if (storageReady)
            saveHistory()
    }

    function saveHistory() {
        if (!storageReady)
            return

        historyFile.setText(
            JSON.stringify({
                history: root.history,
                doNotDisturb: root.doNotDisturb
            })
        )
    }

    function getTimeout(notification) {
        const timeout = Number(
            notification.expireTimeout
        )

        if (timeout === 0)
            return 0

        if (Number.isFinite(timeout)
            && timeout > 0) {
            return Math.max(
                1,
                Math.round(timeout)
            )
        }

        if (notification.urgency
            === NotificationUrgency.Critical)
            return colors.criticalTimeout

        if (notification.urgency
            === NotificationUrgency.Low)
            return colors.lowTimeout

        return colors.normalTimeout
    }

    function receive(notification) {
        if (!notification)
            return

        notification.tracked = true

        const id = notification.id

        const timeout =
            getTimeout(notification)

        const critical =
            notification.urgency
            === NotificationUrgency.Critical

        const existing =
            activeNotifications.find(
                item => item.id === id
            )

        if (!existing) {
            notification.closed.connect(
                function() {
                    root.removeActive(id)
                }
            )
        }

        const timestamp = Date.now()

        const entry = {
            id: id,
            notification: notification,
            critical: critical,
            duration: timeout,
            remaining: timeout,
            hovered: false,
            timestamp: timestamp
        }

        activeNotifications = [
            entry,
            ...activeNotifications.filter(
                item => item.id !== id
            )
        ]

        if (!notification.lastGeneration) {
            totalReceived++

            if (!notification.transient) {
                const record = {
                    id: id,
                    appName: notification.appName,
                    summary: notification.summary,
                    body: notification.body,
                    appIcon: notification.appIcon,
                    urgency: String(
                        notification.urgency
                    ),
                    timestamp: timestamp,
                    unread: !centre.opened
                }

                history = [
                    record,
                    ...history.filter(
                        item => !existing
                            || item.id !== existing.id
                            || item.timestamp
                               !== existing.timestamp
                    )
                ].slice(0, colors.maxHistory)

                updateUnread()
            }
        }
    }

    function updateUnread() {
        unreadCount = history.filter(
            item => item.unread
        ).length
    }

    function removeActive(id) {
        activeNotifications =
            activeNotifications.filter(
                item => item.id !== id
            )
    }

    function setHovered(id, hovered) {
        const entry =
            activeNotifications.find(
                item => item.id === id
            )

        if (!entry)
            return

        entry.hovered = hovered
    }

    function dismiss(id) {
        const entry =
            activeNotifications.find(
                item => item.id === id
            )

        if (!entry)
            return

        removeActive(id)

        if (entry.notification)
            entry.notification.dismiss()
    }

    // Clicking a card runs the app's own action and brings its window up.
    function activate(id) {
        const notification = activeNotifications.find(
            item => item.id === id
        )?.notification

        if (!notification)
            return

        const window = Shared.Windows.find([
            notification.desktopEntry,
            notification.appName
        ])

        runAction(id, "default")

        if (window)
            Shared.Windows.focus(window)
    }

    function runAction(id, identifier) {
        const notification = activeNotifications.find(
            item => item.id === id
        )?.notification

        const action = notification?.actions.find(
            item => item.identifier === identifier
        )

        if (action)
            action.invoke()

        // Most apps close the notification themselves; this covers the rest.
        dismiss(id)
    }

    function expire(id) {
        const entry =
            activeNotifications.find(
                item => item.id === id
            )

        if (!entry)
            return

        removeActive(id)

        if (entry.notification)
            entry.notification.expire()
    }

    function dismissAll() {
        const ids = activeNotifications.map(
            item => item.id
        )

        for (const id of ids)
            dismiss(id)
    }

    function markRead() {
        const updated = []

        for (const item of history) {
            updated.push({
                id: item.id,
                appName: item.appName,
                summary: item.summary,
                body: item.body,
                appIcon: item.appIcon,
                urgency: item.urgency,
                timestamp: item.timestamp,
                unread: false
            })
        }

        history = updated

        updateUnread()
    }

    function removeHistory(index) {
        if (index < 0 || index >= history.length)
            return

        const updated = history.slice()
        const record = updated[index]

        updated.splice(index, 1)

        history = updated

        updateUnread()

        const active =
            activeNotifications.find(
                item => item.id === record.id
                    && item.timestamp
                       === record.timestamp
            )

        if (active)
            dismiss(active.id)
    }

    function clearHistory() {
        history = []
        unreadCount = 0
    }

    function toggleDnd() {
        doNotDisturb = !doNotDisturb

        if (doNotDisturb) {
            for (const item of activeNotifications)
                item.hovered = false
        }
    }

    function toggleCentre() {
        centre.opened = !centre.opened
    }

    function updateCountdowns() {
        const now = Date.now()

        const elapsed = previousTick > 0
                        ? Math.max(
                            0,
                            now - previousTick
                        )
                        : 50

        previousTick = now

        const expired = []

        for (const item of activeNotifications) {
            if (!item.notification) {
                expired.push(item.id)
                continue
            }

            if (item.duration <= 0)
                continue

            if (item.hovered)
                continue

            item.remaining = Math.max(
                0,
                item.remaining - elapsed
            )

            if (item.remaining <= 0)
                expired.push(item.id)
        }

        for (const id of expired)
            expire(id)

        countdownRevision++
    }

    Timer {
        id: lifecycleTimer

        interval: 50
        repeat: true

        running: root.activeNotifications.some(
            item => item.duration > 0
        )

        onRunningChanged: {
            root.previousTick = Date.now()
        }

        onTriggered: root.updateCountdowns()
    }

    Binding {
        target: State.NotificationState
        property: "unread"
        value: root.unreadCount
    }

    Binding {
        target: State.NotificationState
        property: "doNotDisturb"
        value: root.doNotDisturb
    }

    Binding {
        target: State.NotificationState
        property: "centreOpened"
        value: centre.opened
    }

    Connections {
        target: State.NotificationState

        function onToggleCentre() {
            root.toggleCentre()
        }

        function onToggleDnd() {
            root.toggleDnd()
        }
    }

    NotificationServer {
        id: server

        keepOnReload: false

        bodySupported: true
        bodyMarkupSupported: false

        actionsSupported: true
        imageSupported: true
        persistenceSupported: false

        onNotification: notification => {
            root.receive(notification)
        }
    }

    NotificationPopup {
        palette: colors
        engine: root

        entries: root.visibleNotifications

        countdownRevision:
            root.countdownRevision
    }

    NotificationCentre {
        id: centre

        palette: colors
        engine: root
    }

    IpcHandler {
        target: "notifications"

        function status(): string {
            return JSON.stringify({
                doNotDisturb:
                    root.doNotDisturb,

                centreOpened:
                    centre.opened,

                unread:
                    root.unreadCount,

                received:
                    root.totalReceived,

                active:
                    root.activeNotifications.length,

                visible:
                    root.visibleNotifications.length,

                history:
                    root.history.length,

                notifications:
                    root.activeNotifications.map(
                        item => ({
                            id: item.id,
                            duration: item.duration,
                            remaining: item.remaining,
                            hovered: item.hovered,
                            critical: item.critical
                        })
                    )
            }, null, 2)
        }

        function list(): string {
            return JSON.stringify(
                root.history,
                null,
                2
            )
        }

        function toggleDnd(): string {
            root.toggleDnd()

            return root.doNotDisturb
                   ? "Do not disturb enabled"
                   : "Do not disturb disabled"
        }

        function toggleCentre(): void {
            root.toggleCentre()
        }

        function openCentre(): void {
            centre.opened = true
        }

        function closeCentre(): void {
            centre.opened = false
        }

        function markRead(): void {
            root.markRead()
        }

        function dismissAll(): void {
            root.dismissAll()
        }

        function clearHistory(): void {
            root.clearHistory()
        }

        function clear(): void {
            root.dismissAll()
            root.clearHistory()
        }
    }
}