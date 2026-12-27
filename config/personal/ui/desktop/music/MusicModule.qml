import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Mpris

// The music panel. It only exists while it is open.
Scope {
    id: root

    property bool opened: false

    readonly property string script:
        Quickshell.env("HOME") + "/.config/personal/scripts/music"

    readonly property var player: Mpris.players.values.find(
        p => p.dbusName.toLowerCase().includes("spotify")
    ) || null

    property var state: null
    property var queue: []
    property var playlists: []
    property var lyrics: []
    property bool lyricsSynced: false

    property bool queueLoading: false
    property bool lyricsLoading: false

    // Where the song is, in seconds. The position the player shares with the
    // desktop moves in whole seconds and runs over a second late, too late
    // for lyrics, so this counts on from the player's own answer instead.
    property real position: 0
    property real clockStart: 0
    property real clockSet: 0

    // How early a line lights up, in seconds. Raise it if lyrics feel late.
    readonly property real lyricLead: 0.3

    function setClock(seconds) {
        clockStart = seconds
        clockSet = Date.now()
        tick()
    }

    function tick() {
        if (!player)
            position = 0
        else if (state?.item?.name !== player.trackTitle)
            position = player.position
        else
            position = clockStart + (player.isPlaying
                                     ? (Date.now() - clockSet) / 1000
                                     : 0)
    }

    function seek(seconds) {
        player.position = seconds
        setClock(seconds)
        actionSettle.restart()
    }

    readonly property bool playing: player?.isPlaying ?? false

    onPlayingChanged: {
        if (opened)
            readState()
    }

    Timer {
        interval: 100
        repeat: true
        running: root.opened
        triggeredOnStart: true
        onTriggered: root.tick()
    }

    // Notices skips and jumps made on another device.
    Timer {
        interval: 10000
        repeat: true
        running: root.opened
        onTriggered: root.sync()
    }

    // Closing from a click inside the panel must wait for the click to end.
    function close() {
        Qt.callLater(() => root.opened = false)
    }

    function open() {
        opened = true
        sync()
        refresh()

        if (!playlistReader.running)
            playlistReader.running = true
    }

    function refresh() {
        readState()

        lyrics = []
        lyricsLoading = true
        lyricsReader.running = false
        lyricsReader.running = true

        readQueue()
    }

    function sync() {
        if (!syncer.running)
            syncer.running = true
    }

    Process {
        id: syncer
        command: [root.script, "sync"]
    }

    // Past its end, the song has changed without the player noticing.
    Timer {
        interval: 5000
        repeat: true
        running: root.opened && (root.player?.isPlaying ?? false)
        onTriggered: {
            if (root.player.length > 0
                && root.position > root.player.length + 2)
                root.sync()
        }
    }

    function readState() {
        if (!stateReader.running)
            stateReader.running = true
    }

    function readQueue() {
        queueLoading = true
        queueReader.running = false
        queueReader.running = true
    }

    // The queued song being skipped to.
    property string wanted: ""

    function playQueued(id, place) {
        if (action.running)
            return

        run("skip-to", id, place)
        wanted = id
    }

    function run(...args) {
        if (action.running)
            return

        action.command = [script, ...args]
        action.running = true
    }

    readonly property bool busy: action.running

    readonly property string trackKey:
        player ? player.trackTitle + "\n" + player.trackArtist : ""

    onTrackKeyChanged: {
        if (!opened)
            return

        lyrics = []
        lyricsLoading = true
        readState()
        trackSettle.restart()
    }

    // Spotify needs a moment before the queue matches the new song.
    Timer {
        id: trackSettle
        interval: 900
        onTriggered: {
            if (root.opened)
                root.refresh()
        }
    }

    Timer {
        id: actionSettle
        interval: 800
        onTriggered: {
            if (root.opened) {
                root.readState()
                root.readQueue()
            }
        }
    }

    // Keeps the shuffle and repeat buttons right if they change elsewhere.
    Timer {
        interval: 4000
        repeat: true
        running: root.opened
        onTriggered: root.readState()
    }

    Process {
        id: action
        onExited: {
            root.wanted = ""
            actionSettle.restart()
        }
    }

    Process {
        id: stateReader
        command: [root.script, "state"]

        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    root.state = JSON.parse(text)
                    root.setClock((root.state?.progress_ms ?? 0) / 1000)
                } catch (error) {
                    root.state = null
                }
            }
        }
    }

    Process {
        id: queueReader
        command: [root.script, "queue-list"]

        stdout: StdioCollector {
            onStreamFinished: {
                // Empty when a newer request replaced this one, or it failed.
                try {
                    root.queue = JSON.parse(text)
                } catch (error) {}

                root.queueLoading = queueReader.running
            }
        }
    }

    Process {
        id: lyricsReader
        command: [root.script, "words"]

        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    const answer = JSON.parse(text)
                    root.lyricsSynced = answer.synced
                    root.lyrics = answer.lines
                } catch (error) {}

                root.lyricsLoading = lyricsReader.running
            }
        }
    }

    Process {
        id: playlistReader
        command: [root.script, "playlists"]

        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    root.playlists = JSON.parse(text)
                } catch (error) {}
            }
        }
    }

    LazyLoader {
        active: root.opened

        MusicPanel {
            music: root
        }
    }

    IpcHandler {
        target: "music"

        function toggle(): void {
            if (root.opened)
                root.close()
            else
                root.open()
        }

        function close(): void {
            root.close()
        }

        function status(): string {
            return JSON.stringify({
                opened: root.opened,
                queue: root.queue.length,
                playlists: root.playlists.length,
                lyrics: root.lyrics.length
            })
        }
    }
}
