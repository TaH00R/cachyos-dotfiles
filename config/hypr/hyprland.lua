require("config.defaults")
require("config.layers")
require("config.session-startup")

require("config.animations")
require("config.autostart")
require("config.colors")
require("config.decorations")
require("config.variables")
require("config.environment")
require("config.inputs")
require("config.binds")
require("config.misc")
require("config.monitors")
require("config.windowrules")
require("config.workspaces")

local snap = os.getenv("HOME") .. "/.config/personal/scripts/snap"

hl.unbind("Print")
hl.unbind("SUPER + Print")

hl.bind("Print", hl.dsp.exec_cmd(snap .. " region"), {
    description = "[Snap] Capture region"
})

hl.bind("SUPER + Print", hl.dsp.exec_cmd(snap .. " fullscreen"), {
    description = "[Snap] Capture fullscreen"
})

hl.on("hyprland.start", function()
    hl.exec_cmd("quickshell -d -p ~/.config/personal/ui/desktop/shell.qml")
end)


hl.config({
    input = {
        follow_mouse = 0,
        sensitivity = 0.0,
        accel_profile = "adaptive",
        natural_scroll = false,
        left_handed = false,
        touchpad = {
            natural_scroll = true,
            tap_to_click = true,
            clickfinger_behavior = false,
            tap_button_map = "lrm",
            middle_button_emulation = false,
            disable_while_typing = true,
            drag_lock = false,
            scroll_factor = 0.8,
        },
    },
})

hl.env("XCURSOR_THEME", "Win11Concept-Light")
hl.env("XCURSOR_SIZE", "24")

hl.config({
    cursor = {
        enable_hyprcursor = false,
    },
})

hl.on("hyprland.start", function()
    hl.exec_cmd("hyprctl setcursor Bibata-Modern-Ice 24")
end)

local switcher = "quickshell -p " ..
    os.getenv("HOME") ..
    "/.config/personal/ui/desktop/shell.qml ipc call switcher "

hl.unbind("ALT + Tab")
hl.unbind("ALT + SHIFT + Tab")
hl.unbind("ALT + ALT_L")
hl.unbind("ALT + Alt_L")
hl.unbind("Alt_L")
hl.unbind("ALT + ALT_R")
hl.unbind("Alt_R")
hl.unbind("ALT + Escape")
hl.unbind("ALT + Right")
hl.unbind("ALT + Left")

hl.bind(
    "ALT + Tab",
    hl.dsp.exec_cmd(switcher .. "next")
)

hl.bind(
    "ALT + SHIFT + Tab",
    hl.dsp.exec_cmd(switcher .. "previous")
)

hl.bind(
    "ALT + Alt_L",
    hl.dsp.exec_cmd(switcher .. "commit"),
    {
        release = true,
        ignore_mods = true,
        non_consuming = true,
    }
)

hl.bind(
    "ALT + Escape",
    hl.dsp.exec_cmd(switcher .. "cancel")
)

require("config.adaptive")

hl.config({
    input = {
        follow_mouse = 1,
        mouse_refocus = true,
        numlock_by_default = true,
    },

    decoration = {
        active_opacity = 0.95,
        inactive_opacity = 0.90,
        fullscreen_opacity = 1.0,

        blur = {
            enabled = true,
            size = 6,
            passes = 2,
            new_optimizations = true,
            ignore_opacity = false,
        },
    },
})

require("config.personal-gestures")
require("config.hardware")
require("config.workspace-binds")
require("config.extras")

-- What is set in Desktop tools. Last, so it wins.
require("config.desktop-tools")
