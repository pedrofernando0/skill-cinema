-- pula-vinhetas.lua — skips the opening once it starts and opens the next playlist
-- item when the closing credits start. Reads .vinhetas.json from the episode's folder
-- (written by scripts/vinhetas.py); re-reads if updated mid-playback.
local utils = require "mp.utils"
local cur, intro_done, credits_done
local last_check = -1

local function load()
    local dir, name = utils.split_path(mp.get_property("path", ""))
    local f = io.open(utils.join_path(dir, ".vinhetas.json"), "r")
    if not f then return end
    local data = utils.parse_json(f:read("*a")); f:close()
    local key = name:match("[Ss]%d+[Ee]%d+") or name:match("[ ._]([Ee]%d%d)[ ._]")
    cur = data and key and data[key:upper()]
end

mp.register_event("file-loaded", function()
    cur, intro_done, credits_done, last_check = nil, false, false, -1
    load()
end)
if mp.get_property("path") then
    intro_done, credits_done = false, false
    load()
end

mp.observe_property("time-pos", "number", function(_, pos)
    if not pos then return end
    local bucket = math.floor(pos / 15)
    if (not cur or not cur.creditos) and bucket ~= last_check then
        last_check = bucket
        load()
    end
    if not cur then return end
    local a = cur.abertura
    if a and not intro_done and pos >= a[1] and pos < a[2] - 2 then
        intro_done = true
        mp.osd_message("Abertura pulada", 2)
        mp.commandv("seek", tostring(a[2]), "absolute+exact")
    end
    if cur.creditos and not credits_done and pos >= cur.creditos then
        credits_done = true
        if mp.get_property_number("playlist-pos", 0) + 1 < mp.get_property_number("playlist-count", 0) then
            mp.osd_message("Créditos: abrindo o próximo episódio", 3)
            mp.commandv("playlist-next", "force")
        end
    end
end)
