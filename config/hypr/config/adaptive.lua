local home = os.getenv("HOME")
local restore = home .. "/.config/personal/theme/restore.py"

hl.on("hyprland.start", function()
    hl.exec_cmd("python3 " .. restore)
end)

hl.on("config.reloaded", function()
    hl.exec_cmd("python3 " .. restore .. " --borders-only")
end)