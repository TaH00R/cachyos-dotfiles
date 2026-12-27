import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Mpris

Item {
    id: root

    property bool active: true

    readonly property var players: Mpris.players.values

    readonly property var player: {
        const spotify = players.find(
            p => p.dbusName.toLowerCase().includes("spotify")
        )

        if (spotify)
            return spotify

        return players.find(p => p.isPlaying)
            || players[0]
            || null
    }

    readonly property bool available: player !== null
    readonly property bool playing: player?.isPlaying ?? false

    readonly property string identity: player?.identity || "Spotify"
    readonly property string title: player?.trackTitle || "Nothing playing"
    readonly property string artist: player?.trackArtist || ""
    readonly property string album: player?.trackAlbum || ""
    readonly property string artwork: player?.trackArtUrl || ""

    readonly property real position: player?.position ?? 0
    readonly property real duration: player?.length ?? 0

    readonly property real progress:
        duration > 0
        ? Math.max(0, Math.min(1, position / duration))
        : 0

    readonly property bool canSeek:
        available
        && player.canSeek
        && player.positionSupported
        && player.lengthSupported
        && duration > 0

    // spotify-player leaves shuffle and repeat out of the shared media
    // controls, so those two go through its own command.
    readonly property bool usesCommand:
        (player?.dbusName ?? "").toLowerCase().includes("spotify_player")

    readonly property string musicScript:
        Quickshell.env("HOME") + "/.config/personal/scripts/music"

    property bool commandShuffle: false
    property string commandRepeat: "off"

    function runCommand(name) {
        if (command.running)
            return

        command.command = [musicScript, name]
        command.running = true
    }

    function readState() {
        if (usesCommand && !stateReader.running)
            stateReader.running = true
    }

    onUsesCommandChanged: readState()
    onTitleChanged: readState()

    Process {
        id: command

        onExited: settle.restart()
    }

    // The player needs a moment to hear back from Spotify.
    Timer {
        id: settle
        interval: 600
        onTriggered: root.readState()
    }

    // Catches changes made in the player or on another device. This reads
    // what the player already knows; it does not ask Spotify.
    Timer {
        interval: 5000
        repeat: true
        running: root.active && root.usesCommand
        triggeredOnStart: true
        onTriggered: root.readState()
    }

    // Past its end, the song has changed on another device without the
    // player noticing, so have it ask Spotify.
    Timer {
        interval: 10000
        repeat: true
        running: root.active && root.usesCommand && root.playing
        onTriggered: {
            if (root.duration > 0 && root.position > root.duration + 2)
                syncer.running = true
        }
    }

    Process {
        id: syncer
        command: [root.musicScript, "sync"]
    }

    Process {
        id: stateReader

        command: [root.musicScript, "state"]

        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    const state = JSON.parse(text)

                    root.commandShuffle = state?.shuffle_state === true
                    root.commandRepeat = state?.repeat_state || "off"
                } catch (error) {
                    // Nothing is playing, or the player is still starting.
                }
            }
        }
    }

    readonly property bool canShuffle:
        usesCommand || (player?.canControl && player?.shuffleSupported) === true

    readonly property bool shuffled:
        usesCommand ? commandShuffle : player?.shuffle ?? false

    readonly property bool canRepeat:
        usesCommand || (player?.canControl && player?.loopSupported) === true

    readonly property bool repeating:
        usesCommand
        ? commandRepeat !== "off"
        : canRepeat && player.loopState !== MprisLoopState.None

    readonly property bool repeatTrack:
        usesCommand
        ? commandRepeat === "track"
        : canRepeat && player.loopState === MprisLoopState.Track

    function toggle() {
        if (player?.canTogglePlaying)
            player.togglePlaying()
    }

    function next() {
        if (player?.canGoNext)
            player.next()
    }

    function previous() {
        if (player?.canGoPrevious)
            player.previous()
    }

    function seekTo(fraction) {
        if (canSeek)
            player.position =
                Math.max(0, Math.min(1, fraction)) * duration
    }

    function toggleShuffle() {
        if (usesCommand)
            runCommand("shuffle")
        else if (canShuffle)
            player.shuffle = !player.shuffle
    }

    function toggleRepeat() {
        if (usesCommand) {
            runCommand("repeat")
            return
        }

        if (!canRepeat)
            return

        switch (player.loopState) {
        case MprisLoopState.None:
            player.loopState = MprisLoopState.Playlist
            break

        case MprisLoopState.Playlist:
            player.loopState = MprisLoopState.Track
            break

        default:
            player.loopState = MprisLoopState.None
            break
        }
    }

    function formatTime(seconds) {
        const total = Math.max(0, Math.floor(seconds))
        const minutes = Math.floor(total / 60)
        const remainder = total % 60

        return minutes + ":"
            + String(remainder).padStart(2, "0")
    }

    onActiveChanged: {
        if (active && player)
            player.positionChanged()
    }

    Timer {
        interval: 500

        repeat: true

        running:
            root.active
            && root.playing
            && root.available

        onTriggered: {
            if (root.player)
                root.player.positionChanged()
        }
    }
}