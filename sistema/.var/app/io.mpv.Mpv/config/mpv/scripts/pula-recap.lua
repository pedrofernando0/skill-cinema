-- pula-recap.lua — skips the "previously on" recap at the start of an episode, once.
-- Reads "recap": [start, end] from .vinhetas.json in the episode's folder (written by
-- scripts/recap.py); does nothing when the file or the key is absent.
local utils = require "mp.utils"
local recap, done

local function load()
    recap, done = nil, false
    local dir, name = utils.split_path(mp.get_property("path", ""))
    local f = io.open(utils.join_path(dir, ".vinhetas.json"), "r")
    if not f then return end
    local data = utils.parse_json(f:read("*a")); f:close()
    local key = name:match("[Ss]%d+[Ee]%d+") or name:match("[ ._]([Ee]%d%d)[ ._]")
    local ep = data and key and data[key:upper()]
    recap = ep and ep.recap
end
mp.register_event("file-loaded", load)
if mp.get_property("path") then load() end  -- loaded mid-file via load-script

mp.observe_property("time-pos", "number", function(_, pos)
    if not recap or done or not pos then return end
    if pos >= recap[1] and pos < recap[2] - 2 then
        done = true
        mp.osd_message("Recapitulação pulada", 2)
        mp.commandv("seek", tostring(recap[2]), "absolute+exact")
    elseif pos >= recap[2] then
        done = true
    end
end)
