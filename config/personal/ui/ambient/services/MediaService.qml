import QtQuick
import Quickshell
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

    readonly property bool canShuffle:
        (player?.canControl && player?.shuffleSupported) ?? false

    readonly property bool shuffled:
        player?.shuffle ?? false

    readonly property bool canRepeat:
        (player?.canControl && player?.loopSupported) ?? false

    readonly property bool repeating:
        canRepeat && player.loopState !== MprisLoopState.None

    readonly property bool repeatTrack:
        canRepeat && player.loopState === MprisLoopState.Track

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
        if (canShuffle)
            player.shuffle = !player.shuffle
    }

    function toggleRepeat() {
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