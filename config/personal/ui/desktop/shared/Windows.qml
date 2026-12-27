pragma Singleton

import Quickshell
import Quickshell.Hyprland

// Finds and shows an app's open window.
Singleton {
    // Matches on the first word, so "spotify-client" finds Spotify and
    // "Discord" finds discord. Generic names such as "electron" are skipped.
    function find(names) {
        const words = names
            .map(name => String(name || "").toLowerCase().split(/[^a-z0-9]/)[0])
            .filter(word => word.length > 2 && word !== "electron" && word !== "org")

        return Hyprland.toplevels.values.find(window =>
            words.includes(
                String(window.lastIpcObject?.class
                       || window.wayland?.appId
                       || "").toLowerCase().split(/[^a-z0-9]/)[0]
            )
        ) || null
    }

    function focus(window) {
        const address = window.address.replace(/^0x/, "")

        Quickshell.execDetached([
            "hyprctl", "dispatch",
            `hl.dsp.focus({ window = "address:0x${address}" })`
        ])
    }
}
