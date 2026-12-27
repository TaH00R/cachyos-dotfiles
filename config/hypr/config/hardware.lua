for i = 1, 12 do
    hl.unbind("F" .. i)
end

local function bind(key, command, repeating, description)
    hl.unbind(key)

    hl.bind(key, hl.dsp.exec_cmd(command), {
        locked = true,
        repeating = repeating,
        description = description
    })
end

bind(
    "XF86AudioRaiseVolume",
    "wpctl set-volume -l 1.0 @DEFAULT_AUDIO_SINK@ 5%+",
    true,
    "Volume up"
)

bind(
    "XF86AudioLowerVolume",
    "wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-",
    true,
    "Volume down"
)

bind(
    "XF86AudioMute",
    "wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle",
    false,
    "Mute speakers"
)

bind(
    "XF86AudioMicMute",
    "wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle",
    false,
    "Mute microphone"
)

bind(
    "XF86MonBrightnessUp",
    "brightnessctl -c backlight set +5%",
    true,
    "Brightness up"
)

bind(
    "XF86MonBrightnessDown",
    "brightnessctl -c backlight -n 5 set 5%-",
    true,
    "Brightness down"
)

bind(
    "XF86AudioPlay",
    "playerctl play-pause",
    false,
    "Play or pause"
)

bind(
    "XF86AudioPause",
    "playerctl pause",
    false,
    "Pause"
)

bind(
    "XF86AudioNext",
    "playerctl next",
    false,
    "Next track"
)

bind(
    "XF86AudioPrev",
    "playerctl previous",
    false,
    "Previous track"
)

local snap = os.getenv("HOME") .. "/.config/personal/scripts/snap"

hl.unbind("SUPER + SHIFT + S")

hl.bind(
    "SUPER + SHIFT + S",
    hl.dsp.exec_cmd(snap .. " region"),
    { description = "Capture region" }
)