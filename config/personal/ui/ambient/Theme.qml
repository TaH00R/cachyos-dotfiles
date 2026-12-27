import QtQuick
import "shared" as Shared

// DESIGN.md's token roles, filled from the global adaptive palette so the
// workspace follows the wallpaper like every other panel.
// ambient/terminal/fetch.py fills the same roles for the terminal.
QtObject {
    id: root

    // Logical px per design px. The spec is drawn at 1920x1080, scale 1.
    // Keep in step with unit() in ambient/geometry.py.
    property real unit: 1

    readonly property string sans: "Instrument Sans"
    readonly property string mono: "Sometype Mono"

    readonly property var palette: Shared.AdaptiveTheme

    readonly property color tile: palette.background
    readonly property color text: palette.foreground
    readonly property color textMuted: palette.muted
    readonly property color track: palette.pressed
    readonly property color selected: palette.selectedSurface
    readonly property color accent: palette.accent
    readonly property color onAccent: palette.accentForeground

    readonly property var levels: palette.contributions
    readonly property color accentDeep: levels[2]
    readonly property color idle: levels[1]

    // "Now": the streak and small live accents. Danger, unless the accent is
    // already that red and the streak would vanish into the city.
    readonly property color now: {
        const hue = accent.hslHue * 360
        const away = Math.abs((hue - 5 + 540) % 360 - 180)

        return away < 40 ? palette.warning : palette.danger
    }

    readonly property var streakLevels: [
        levels[0],
        mix(levels[0], now, 0.4),
        mix(levels[0], now, 0.6),
        mix(levels[0], now, 0.8),
        now
    ]

    readonly property color vinyl: palette.dark ? palette.crust : palette.foreground
    readonly property color groove: palette.dark ? palette.elevated : palette.secondary


    function mix(a, b, t) {
        const from = Qt.color(a)
        const to = Qt.color(b)

        return Qt.rgba(from.r + (to.r - from.r) * t,
                       from.g + (to.g - from.g) * t,
                       from.b + (to.b - from.b) * t, 1)
    }

    function fade(value, alpha) {
        const c = Qt.color(value)
        return Qt.rgba(c.r, c.g, c.b, alpha)
    }
}
