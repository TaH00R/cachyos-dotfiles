local scripts = os.getenv("HOME") .. "/.config/personal/scripts/"

local function bind(key, command, description)
    hl.unbind(key)
    hl.bind(key, hl.dsp.exec_cmd(scripts .. command), { description = description })
end

bind("SUPER + O", "projects", "Open a project")
bind("SUPER + Z", "focus", "Focus session (25 min)")
bind("SUPER + SHIFT + C", "pick-colour", "Pick a colour")

bind("SUPER + SHIFT + P", "music library", "Music: playlists")
bind("SUPER + R", "music reshuffle", "Music: shuffle again")
bind("SUPER + SHIFT + Q", "music queue", "Music: queue")
bind("SUPER + SHIFT + L", "music lyrics", "Music: lyrics")
