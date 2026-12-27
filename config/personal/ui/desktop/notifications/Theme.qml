import QtQuick
import "../shared" as Shared

QtObject {
    readonly property color crust: Shared.AdaptiveTheme.crust ?? "#11111b"
    readonly property color mantle: Shared.AdaptiveTheme.mantle ?? "#181825"
    readonly property color background: Shared.AdaptiveTheme.background ?? "#1e1e2e"

    readonly property color surface: Shared.AdaptiveTheme.surface ?? "#313244"
    readonly property color hover: Shared.AdaptiveTheme.hover ?? "#45475a"

    readonly property color foreground: Shared.AdaptiveTheme.foreground ?? "#cdd6f4"
    readonly property color secondary: Shared.AdaptiveTheme.secondary ?? "#bac2de"
    readonly property color muted: Shared.AdaptiveTheme.muted ?? "#a6adc8"
    readonly property color subtle: Shared.AdaptiveTheme.subtle ?? "#6c7086"

    readonly property color accent: Shared.AdaptiveTheme.accent ?? "#cba6f7"
    readonly property color danger: Shared.AdaptiveTheme.danger ?? "#f38ba8"
    readonly property color success: Shared.AdaptiveTheme.success ?? "#a6e3a1"
    readonly property color divider: Shared.AdaptiveTheme.divider ?? "#45475a"

    readonly property color popupBackground: Shared.AdaptiveTheme.popupBackground ?? "#ed1e1e2e"
    readonly property color centreBackground: Shared.AdaptiveTheme.centreBackground ?? "#db1e1e2e"
    readonly property color historyBackground: Shared.AdaptiveTheme.historyBackground ?? "#b3181825"
    readonly property color historyHover: Shared.AdaptiveTheme.historyHover ?? "#d9313244"
    readonly property color translucentBorder: Shared.AdaptiveTheme.translucentBorder ?? "#88585b70"

    readonly property string fontFamily: Shared.AdaptiveTheme.fontFamily ?? "Inter"

    readonly property int popupWidth: 316
    readonly property int popupRadius: 12
    readonly property int popupSpacing: 6

    readonly property int centreWidth: 344
    readonly property int centreHeight: 580
    readonly property int centreRadius: 16

    readonly property int padding: 14
    readonly property int screenMargin: 14

    readonly property int animationFast: 100
    readonly property int animationNormal: 220
    readonly property int animationSlow: 250

    readonly property int normalTimeout: 5000
    readonly property int lowTimeout: 3000
    readonly property int criticalTimeout: 10000

    readonly property int maxHistory: 100
}