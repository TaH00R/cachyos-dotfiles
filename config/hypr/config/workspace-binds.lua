local scripts = os.getenv("HOME") .. "/.config/personal/scripts/"

local function bind(key, dispatcher, description, repeating)
    hl.unbind(key)

    hl.bind(key, dispatcher, {
        description = description,
        repeating = repeating or false
    })
end

for i = 1, 10 do
    local code = "code:" .. (i == 10 and 19 or 9 + i)
    local digit = tostring(i % 10)

    hl.unbind("SUPER + " .. digit)
    hl.unbind("SUPER + SHIFT + " .. digit)
    hl.unbind("SUPER + ALT + " .. digit)

    bind(
        "SUPER + " .. code,
        hl.dsp.focus({ workspace = i }),
        "Workspace " .. i
    )

    bind(
        "SUPER + SHIFT + " .. code,
        hl.dsp.window.move({
            workspace = i,
            follow = true
        }),
        "Move to workspace " .. i
    )

    bind(
        "SUPER + ALT + " .. code,
        hl.dsp.window.move({
            workspace = i,
            follow = false
        }),
        "Send to workspace " .. i
    )
end

local directions = {
    Left = { direction = "left", short = "l", x = -40, y = 0 },
    Right = { direction = "right", short = "r", x = 40, y = 0 },
    Up = { direction = "up", short = "u", x = 0, y = -40 },
    Down = { direction = "down", short = "d", x = 0, y = 40 }
}

for key, value in pairs(directions) do
    bind(
        "SUPER + " .. key,
        hl.dsp.focus({ direction = value.direction }),
        "Focus " .. key
    )

    bind(
        "SUPER + SHIFT + " .. key,
        hl.dsp.window.move({ direction = value.short }),
        "Move window " .. key
    )

    bind(
        "SUPER + CTRL + " .. key,
        hl.dsp.window.resize({
            x = value.x,
            y = value.y,
            relative = true
        }),
        "Resize window " .. key,
        true
    )
end

bind(
    "SUPER + Q",
    hl.dsp.window.close(),
    "Close window"
)

bind(
    "SUPER + F",
    hl.dsp.window.fullscreen(),
    "Fullscreen"
)

bind(
    "SUPER + SHIFT + F",
    hl.dsp.window.float({ action = "toggle" }),
    "Toggle floating"
)

bind(
    "SUPER + ALT + G",
    hl.dsp.workspace.toggle_special(),
    "Special workspace"
)

bind(
    "SUPER + SHIFT + G",
    hl.dsp.window.move({ workspace = "special" }),
    "Move to special workspace"
)

bind(
    "SUPER + mouse_up",
    hl.dsp.focus({ workspace = "m+1" }),
    "Next workspace"
)

bind(
    "SUPER + mouse_down",
    hl.dsp.focus({ workspace = "m-1" }),
    "Previous workspace"
)

bind(
    "SUPER + slash",
    hl.dsp.exec_cmd(scripts .. "keybinds"),
    "Keyboard shortcuts"
)

bind(
    "SUPER + SHIFT + N",
    hl.dsp.exec_cmd(scripts .. "ambient new"),
    "Create AMBIENT workspace"
)
