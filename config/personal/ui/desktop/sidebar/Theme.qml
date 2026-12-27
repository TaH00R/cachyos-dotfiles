import QtQuick
import "../shared" as Shared

QtObject {
    readonly property color background: Shared.AdaptiveTheme.background ?? "#141416"
    readonly property color surface: Shared.AdaptiveTheme.surface ?? "#202023"
    readonly property color elevated: Shared.AdaptiveTheme.elevated ?? "#29292d"
    readonly property color hover: Shared.AdaptiveTheme.hover ?? "#343439"
    readonly property color pressed: Shared.AdaptiveTheme.pressed ?? "#414146"

    readonly property color foreground: Shared.AdaptiveTheme.foreground ?? "#e8e8ec"
    readonly property color muted: Shared.AdaptiveTheme.muted ?? "#909097"
    readonly property color accent: Shared.AdaptiveTheme.accent ?? "#AD96B5"
    readonly property color accentForeground: Shared.AdaptiveTheme.accentForeground ?? "#141416"
    readonly property color secondary: Shared.AdaptiveTheme.secondary ?? "#c4c4cc"

    readonly property color success: Shared.AdaptiveTheme.success ?? "#a4c7ae"
    readonly property color danger: Shared.AdaptiveTheme.danger ?? "#de9999"
    readonly property color warning: Shared.AdaptiveTheme.warning ?? "#d9c29c"
    readonly property color divider: Shared.AdaptiveTheme.divider ?? "#343439"

    readonly property color crust: Shared.AdaptiveTheme.crust ?? "#0c0c0e"
    readonly property color mantle: Shared.AdaptiveTheme.mantle ?? "#101012"
    readonly property color subtle: Shared.AdaptiveTheme.subtle ?? "#65656d"

    readonly property color calendarBackground: Shared.AdaptiveTheme.calendarBackground ?? "#db141416"
    readonly property color calendarSurface: Shared.AdaptiveTheme.calendarSurface ?? "#b3202023"
    readonly property color translucentBorder: Shared.AdaptiveTheme.translucentBorder ?? "#88414146"

    readonly property color popupBackground: Shared.AdaptiveTheme.popupBackground ?? "#e6141416"
    readonly property color cardBackground: Shared.AdaptiveTheme.cardBackground ?? "#c2202023"
    readonly property color cardBorder: Shared.AdaptiveTheme.cardBorder ?? "#66343439"

    readonly property string fontFamily: Shared.AdaptiveTheme.fontFamily ?? "Inter"

    readonly property int barWidth: 40
    readonly property int cornerSize: 12
    readonly property int padding: 4
    readonly property int spacing: 8
    readonly property int capsuleWidth: 32

    readonly property int iconSize: 16
    readonly property real strokeWidth: 1.3

    readonly property int popupRadius: 14
    readonly property int popupPadding: 16

    readonly property int animationFast: 120
    readonly property int animationNormal: 220
    readonly property int animationSlow: 300
}