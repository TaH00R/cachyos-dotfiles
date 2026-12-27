local scripts = os.getenv("HOME") .. "/.config/personal/scripts/"

local function bind(key, command, description)
    hl.unbind(key)
    hl.bind(key, hl.dsp.exec_cmd(scripts .. command), { description = description })
end

bind("SUPER + O", "projects", "Open a project")
bind("SUPER + Z", "focus", "Focus session (25 min)")
bind("SUPER + SHIFT + C", "pick-colour", "Pick a colour")
