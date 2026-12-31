-- Runs the Hyprland config with a stand-in for its API, and prints the window rules
-- and shortcuts it sets as JSON. Nothing is applied. Usage: lua read_hypr.lua FOLDER
local folder = arg[1]
package.path = folder .. "/?.lua;" .. package.path

local rules, binds = {}, {}

local function json(value, depth)
    depth = depth or 0
    local kind = type(value)
    if kind == "boolean" then return tostring(value) end
    if kind == "number" then return value == math.floor(value) and string.format("%d", value) or tostring(value) end
    if kind == "string" then
        return '"' .. value:gsub('[%c"\\\127]', function(c) return string.format("\\u%04x", c:byte()) end) .. '"'
    end
    if kind ~= "table" or depth > 8 then return "null" end
    local parts = {}
    if value[1] ~= nil then
        for _, item in ipairs(value) do parts[#parts + 1] = json(item, depth + 1) end
        return "[" .. table.concat(parts, ",") .. "]"
    end
    for key, item in pairs(value) do parts[#parts + 1] = json(tostring(key)) .. ":" .. json(item, depth + 1) end
    return "{" .. table.concat(parts, ",") .. "}"
end

local function where()
    for level = 3, 12 do
        local info = debug.getinfo(level, "Sl")
        if info and info.what == "main" and info.source:sub(1, 1) == "@" then
            return info.source:sub(2):gsub("^" .. folder:gsub("%p", "%%%0") .. "/", ""), info.currentline
        end
    end
    return "", 0
end

-- hl.dsp.window.move(...) becomes { call = "window.move", args = { ... } }.
local function dispatcher(path)
    return setmetatable({}, {
        __index = function(_, key) return dispatcher(path == "" and key or path .. "." .. key) end,
        __call = function(_, ...) return { call = path, args = { ... } } end,
    })
end

local nothing
nothing = setmetatable({}, { __index = function() return nothing end, __call = function() return nothing end })

hl = setmetatable({
    dsp = dispatcher(""),
    window_rule = function(rule)
        local file, line = where()
        rules[#rules + 1] = { rule = rule, file = file, line = line }
        return nothing
    end,
    bind = function(keys, action, options)
        local file, line = where()
        binds[#binds + 1] = { keys = keys, action = type(action) == "table" and action or { call = "function" },
            options = options or {}, file = file, line = line }
        return nothing
    end,
    unbind = function(keys)
        binds[#binds + 1] = { keys = keys, remove = true }
    end,
}, { __index = function() return nothing end })

-- The generated file is left out: what it holds is known already.
package.preload["config.desktop-tools"] = function() return true end
dofile(folder .. "/hyprland.lua")

local function list(items)
    local parts = {}
    for _, item in ipairs(items) do parts[#parts + 1] = json(item) end
    return "[" .. table.concat(parts, ",") .. "]"
end
print('{"rules":' .. list(rules) .. ',"binds":' .. list(binds) .. "}")
