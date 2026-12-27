pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io

Singleton {
    id: root

    property var data: ({})

    readonly property var palette: data.palette || ({})

    readonly property string mode: data.mode || "dark"

    readonly property bool dark: mode === "dark"

    readonly property string wallpaper: data.wallpaper || ""

    readonly property var fallback: ({
        crust: "#0c0c0e",
        mantle: "#101012",
        background: "#141416",
        surface: "#202023",
        elevated: "#29292d",
        hover: "#343439",
        pressed: "#414146",
        foreground: "#e8e8ec",
        secondary: "#c4c4cc",
        muted: "#909097",
        subtle: "#65656d",
        accent: "#ad96b5",
        accentForeground: "#141416",
        success: "#a4c7ae",
        danger: "#de9999",
        warning: "#d9c29c",
        divider: "#343439",
        calendarBackground: "#db141416",
        calendarSurface: "#b3202023",
        translucentBorder: "#88414146",
        popupBackground: "#e6141416",
        cardBackground: "#c2202023",
        cardBorder: "#66343439",
        centreBackground: "#db141416",
        historyBackground: "#b3101012",
        historyHover: "#d9202023",
        selectedSurface: "#35313d",
        overlay: "#99000000"
    })

    function resolve(name) {
        return palette[name]
            || fallback[name]
            || "#808080"
    }

    readonly property color crust: resolve("crust")
    readonly property color mantle: resolve("mantle")
    readonly property color background: resolve("background")
    readonly property color surface: resolve("surface")
    readonly property color elevated: resolve("elevated")
    readonly property color hover: resolve("hover")
    readonly property color pressed: resolve("pressed")

    readonly property color foreground: resolve("foreground")
    readonly property color secondary: resolve("secondary")
    readonly property color muted: resolve("muted")
    readonly property color subtle: resolve("subtle")

    readonly property color accent: resolve("accent")
    readonly property color accentForeground: resolve("accentForeground")

    readonly property color success: resolve("success")
    readonly property color danger: resolve("danger")
    readonly property color warning: resolve("warning")

    readonly property color divider: resolve("divider")

    readonly property color calendarBackground:
        resolve("calendarBackground")

    readonly property color calendarSurface:
        resolve("calendarSurface")

    readonly property color translucentBorder:
        resolve("translucentBorder")

    readonly property color popupBackground:
        resolve("popupBackground")

    readonly property color cardBackground:
        resolve("cardBackground")

    readonly property color cardBorder:
        resolve("cardBorder")

    readonly property color centreBackground:
        resolve("centreBackground")

    readonly property color historyBackground:
        resolve("historyBackground")

    readonly property color historyHover:
        resolve("historyHover")

    readonly property color selectedSurface:
        resolve("selectedSurface")

    readonly property color overlay:
        resolve("overlay")

    readonly property var contributions:
        palette.contributions || [
            "#242428",
            "#263b30",
            "#3c624a",
            "#649672",
            "#a4c7ae"
        ]

    readonly property string fontFamily: "Inter"

    function loadPalette() {
        try {
            const result = JSON.parse(themeFile.text())

            if (result.version !== 1)
                return

            if (!result.palette)
                return

            if (!["light", "dark"].includes(result.mode))
                return

            for (const name of Object.keys(fallback)) {
                const value = result.palette[name]

                if (typeof value !== "string"
                    || !/^#([0-9a-f]{6}|[0-9a-f]{8})$/i.test(value))
                    return
            }

            root.data = result

            console.log(
                "Adaptive theme loaded:",
                result.mode,
                result.palette.accent
            )

        } catch (error) {
            console.warn("Adaptive theme:", error)
        }
    }

    FileView {
        id: themeFile

        path: Quickshell.env("HOME")
            + "/.local/state/personal/theme/theme.json"

        watchChanges: true
        printErrors: false

        onFileChanged: reload()

        onLoaded: root.loadPalette()
    }
}