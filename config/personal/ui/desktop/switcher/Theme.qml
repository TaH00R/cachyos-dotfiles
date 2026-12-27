import QtQuick
import "../shared" as Shared

QtObject {
    readonly property color crust: Shared.AdaptiveTheme.crust ?? "#11111b"
    readonly property color mantle: Shared.AdaptiveTheme.mantle ?? "#181825"
    readonly property color background: Shared.AdaptiveTheme.background ?? "#1e1e2e"

    readonly property color surface: Shared.AdaptiveTheme.surface ?? "#313244"
    readonly property color hover: Shared.AdaptiveTheme.hover ?? "#45475a"
    readonly property color pressed: Shared.AdaptiveTheme.pressed ?? "#585b70"

    readonly property color foreground: Shared.AdaptiveTheme.foreground ?? "#cdd6f4"
    readonly property color muted: Shared.AdaptiveTheme.muted ?? "#a6adc8"
    readonly property color subtle: Shared.AdaptiveTheme.subtle ?? "#6c7086"

    readonly property color accent: Shared.AdaptiveTheme.accent ?? "#cba6f7"
    readonly property color accentForeground: Shared.AdaptiveTheme.accentForeground ?? "#11111b"
    readonly property color secondary: Shared.AdaptiveTheme.secondary ?? "#b4befe"

    readonly property color success: Shared.AdaptiveTheme.success ?? "#a6e3a1"
    readonly property color danger: Shared.AdaptiveTheme.danger ?? "#f38ba8"

    readonly property color divider: Shared.AdaptiveTheme.divider ?? "#45475a"
    readonly property color selectedSurface: Shared.AdaptiveTheme.selectedSurface ?? "#353146"
    readonly property color overlay: Shared.AdaptiveTheme.overlay ?? "#9911111b"

    readonly property string fontFamily: Shared.AdaptiveTheme.fontFamily ?? "Inter"

    readonly property int cardWidth: 244
    readonly property int cardHeight: 174

    readonly property int cardRadius: 12
    readonly property int previewRadius: 7
    readonly property int panelRadius: 16

    readonly property int panelPadding: 14
    readonly property int cardSpacing: 10

    readonly property int animationFast: 90
    readonly property int animationNormal: 150
    readonly property int animationSlow: 220
}