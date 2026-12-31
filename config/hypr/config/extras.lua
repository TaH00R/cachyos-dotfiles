local scripts = os.getenv("HOME") .. "/.config/personal/scripts/"

local function bind(key, command, description)
    hl.unbind(key)
    hl.bind(key, hl.dsp.exec_cmd(scripts .. command), { description = description })
end

bind("SUPER + O", "projects", "Open a project")
bind("SUPER + Z", "focus", "Focus session (25 min)")
bind("SUPER + SHIFT + C", "pick-colour", "Pick a colour")
bind("SUPER + X", "tools", "System tools")
bind("SUPER + SHIFT + X", "file-tools", "File tools")
bind("SUPER + ALT + X", "network-tools", "Network tools")
bind("SUPER + CTRL + X", "desktop-tools", "Desktop tools")
bind("SUPER + CTRL + SHIFT + X", "media-tools", "Sound and screen tools")

bind("SUPER + SHIFT + P", "music library", "Music: playlists")
bind("SUPER + R", "music reshuffle", "Music: shuffle again")
bind("SUPER + SHIFT + Q", "music queue", "Music: queue")
bind("SUPER + SHIFT + L", "music lyrics", "Music: lyrics")
