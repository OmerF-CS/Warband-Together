-- Warband Co-op Campaign — WSE2 Lua giris noktasi
-- Kurallar (Bolum 13): ust duzey local sayisi minimal, tum giris noktalari pcall ile sarili.

coop = coop or {}

local function load_mod(name_a, name_b)
  local ok, m = pcall(require, name_a)
  if ok and m then return m end
  ok, m = pcall(require, name_b)
  if ok and m then return m end
  print("[COOP-LUA] Modul yuklenemedi: " .. tostring(name_a) .. " (" .. tostring(m) .. ")")
  return nil
end

coop.ipc = load_mod("coop.battle_ipc", "lua.coop.battle_ipc")
coop.text = load_mod("coop.text", "lua.coop.text")

local function safe_call(fn, ...)
  if not fn then return 0, 0, 0, 0, 0, 0 end
  local ok, r1, r2, r3, r4, r5, r6 = pcall(fn, ...)
  if not ok then
    print("[COOP-LUA] HATA: " .. tostring(r1))
    return 0, 0, 0, 0, 0, 0
  end
  return r1, r2, r3, r4, (r5 or 0), (r6 or 0)
end

-- Module System lua_call giris noktalari (Kampanya Sunucusu)
function coop_ipc_campaign_init()
  return safe_call(coop.ipc and coop.ipc.campaign_init)
end

function coop_ipc_campaign_poll()
  return safe_call(coop.ipc and coop.ipc.campaign_poll)
end

function coop_ipc_campaign_find_free(want_scene, keep_scene)
  if not (coop.ipc and coop.ipc.campaign_find_free) then return -1 end
  local ok, r = pcall(coop.ipc.campaign_find_free, want_scene, keep_scene)
  if not ok then
    print("[COOP-LUA] HATA: " .. tostring(r))
    return -1
  end
  return r
end

function coop_ipc_campaign_warm(scene, keep_scene)
  if not (coop.ipc and coop.ipc.campaign_warm) then return -1 end
  local ok, r = pcall(coop.ipc.campaign_warm, scene, keep_scene)
  if not ok then
    print("[COOP-LUA] HATA: " .. tostring(r))
    return -1
  end
  return r
end

function coop_ipc_campaign_count_ready()
  return safe_call(coop.ipc and coop.ipc.campaign_count_ready)
end

function coop_ipc_campaign_reserve(slot, battle_id, world_id)
  return safe_call(coop.ipc and coop.ipc.campaign_reserve, slot, battle_id, world_id)
end

function coop_ipc_campaign_send_start(slot, battle_id, generation)
  return safe_call(coop.ipc and coop.ipc.campaign_send_start, slot, battle_id, generation)
end

function coop_ipc_campaign_send_reinforce(slot, battle_id, party_id, side, generation)
  return safe_call(coop.ipc and coop.ipc.campaign_send_reinforce, slot, battle_id, party_id, side, generation)
end

function coop_ipc_campaign_is_ready(slot, battle_id, generation)
  return safe_call(coop.ipc and coop.ipc.campaign_is_ready, slot, battle_id, generation)
end

function coop_ipc_campaign_cancel(slot, battle_id, generation)
  return safe_call(coop.ipc and coop.ipc.campaign_cancel, slot, battle_id, generation)
end

function coop_ipc_campaign_recover(slot, battle_id, generation, world_id)
  if not (coop.ipc and coop.ipc.campaign_recover) then return -1 end
  local ok, result = pcall(coop.ipc.campaign_recover, slot, battle_id, generation, world_id)
  if not ok then
    print("[COOP-LUA] HATA: " .. tostring(result))
    return -1
  end
  return result
end

function coop_ipc_campaign_ack(id, slot, battle_id, generation)
  return safe_call(coop.ipc and coop.ipc.campaign_ack, id, slot, battle_id, generation)
end

function coop_ipc_campaign_promote_result(id, slot, battle_id, generation, winner)
  return safe_call(coop.ipc and coop.ipc.campaign_promote_result, id, slot, battle_id, generation, winner)
end

-- Module System lua_call giris noktalari (Savas Sunucusu)
function coop_ipc_battle_init(slot)
  return safe_call(coop.ipc and coop.ipc.battle_init, slot)
end

function coop_ipc_battle_poll()
  return safe_call(coop.ipc and coop.ipc.battle_poll)
end

function coop_ipc_battle_send_ready(battle_id, generation)
  return safe_call(coop.ipc and coop.ipc.battle_send_ready, battle_id, generation)
end

function coop_ipc_battle_send_end(battle_id, winner_side, generation)
  return safe_call(coop.ipc and coop.ipc.battle_send_end, battle_id, winner_side, generation)
end

function coop_ipc_battle_send_withdraw(battle_id, party_idx, generation)
  return safe_call(coop.ipc and coop.ipc.battle_send_withdraw, battle_id, party_idx, generation)
end

function coop_ipc_campaign_send_withdraw(slot, battle_id, party_idx, generation)
  return safe_call(coop.ipc and coop.ipc.campaign_send_withdraw, slot, battle_id, party_idx, generation)
end

function coop_ipc_battle_send_social(uid, packed, center)
  return safe_call(coop.ipc and coop.ipc.battle_send_social, uid, packed, center)
end

function coop_ipc_campaign_send_social_res(slot, uid, code, value)
  return safe_call(coop.ipc and coop.ipc.campaign_send_social_res, slot, uid, code, value)
end

function coop_ipc_battle_idle(scene_id)
  return safe_call(coop.ipc and coop.ipc.battle_idle, scene_id)
end

-- ===== v14 Native diyalog koprusu =====
-- Only transient dialogue registers. A fresh start clears the registers
-- before reading any choices. No handles go into a Warband save.
local dialog_strings = {}
local unpack_strings = table.unpack or unpack
function coop_dlg_save_strings(actor, base, ...)
  if base == 0 then dialog_strings[actor] = {} end
  dialog_strings[actor][base] = {...}
end

function coop_dlg_load_strings(actor, base)
  local page = dialog_strings[actor] and dialog_strings[actor][base]
  if page then return unpack_strings(page, 1, base == 64 and 4 or 8) end
  return "", "", "", "", "", "", "", ""
end

function coop_dlg_clear()
  return safe_call(coop.ipc and coop.ipc.dlg_clear)
end

function coop_dlg_add_line(s)
  return safe_call(coop.ipc and coop.ipc.dlg_add_line, s)
end

function coop_dlg_add_opt(s)
  return safe_call(coop.ipc and coop.ipc.dlg_add_opt, s)
end

function coop_dlg_add_note(s)
  return safe_call(coop.ipc and coop.ipc.dlg_add_note, s)
end

function coop_ipc_campaign_send_dlg(slot, uid, b, c)
  return safe_call(coop.ipc and coop.ipc.campaign_send_dlg, slot, uid, b, c)
end

function coop_ipc_battle_send_dlg_start(uid, troop, packed)
  return safe_call(coop.ipc and coop.ipc.battle_send_dlg_start, uid, troop, packed)
end

function coop_ipc_battle_send_dlg_choose(uid, idx)
  return safe_call(coop.ipc and coop.ipc.battle_send_dlg_choose, uid, idx)
end

function coop_ipc_battle_dlg_count()
  return safe_call(coop.ipc and coop.ipc.battle_dlg_count)
end

function coop_ipc_battle_dlg_code(k)
  return safe_call(coop.ipc and coop.ipc.battle_dlg_code, k)
end

function coop_ipc_battle_dlg_text(k)
  local ok, r = pcall(function()
    if not coop.ipc then return "" end
    return coop.ipc.battle_dlg_text(k)
  end)
  if ok and type(r) == "string" then return r end
  if not ok then print("[COOP-LUA] HATA: " .. tostring(r)) end
  return ""
end

-- ===== v19: Taktik emir, dunya/dirlik senkron ve parali asker/krallik koprusu =====
function coop_ipc_battle_send_tactical_order(battle_id, side, grp, ord)
  return safe_call(coop.ipc and coop.ipc.battle_send_tactical_order, battle_id, side, grp, ord)
end

function coop_ipc_campaign_send_world_sync(slot, uid, code, val)
  return safe_call(coop.ipc and coop.ipc.campaign_send_world_sync, slot, uid, code, val)
end

function coop_ipc_battle_send_kingdom_req(uid, req_type, arg1, arg2)
  return safe_call(coop.ipc and coop.ipc.battle_send_kingdom_req, uid, req_type, arg1, arg2)
end

-- ===== v20: Kampanya haritasi uzerinde dogrudan Native diyalog parcalayici =====
function coop_dlg_map_build()
  return safe_call(coop.ipc and coop.ipc.dlg_map_build)
end

function coop_dlg_map_count()
  return safe_call(coop.ipc and coop.ipc.dlg_map_count)
end

function coop_dlg_map_code(k)
  return safe_call(coop.ipc and coop.ipc.dlg_map_code, k)
end

function coop_dlg_map_text(k)
  local ok, r = pcall(function()
    if not coop.ipc then return "" end
    return coop.ipc.dlg_map_text(k)
  end)
  if ok and type(r) == "string" then return r end
  if not ok then print("[COOP-LUA] HATA: " .. tostring(r)) end
  return ""
end

-- ===== Paket A: Native menu koprusu =====
function coop_mnu_note_count()
  return safe_call(coop.ipc and coop.ipc.mnu_note_count)
end

function coop_mnu_note(k)
  if not coop.ipc then return "" end
  local ok, r = pcall(coop.ipc.mnu_note, k)
  if ok and type(r) == "string" then return r end
  if not ok then print("[COOP-LUA] HATA: " .. tostring(r)) end
  return ""
end

function coop_mnu_note_clear()
  return safe_call(coop.ipc and coop.ipc.mnu_note_clear)
end

print("[COOP-LUA] main.lua yuklendi (ipc=" .. tostring(coop.ipc ~= nil) .. ")")

function coop_ipc_tx_record(uid, req_id, kind)
  return safe_call(coop.ipc and coop.ipc.tx_record, uid, req_id, kind)
end


-- Session-only grants from the local dedicated console. No save or packet data.
local test_uids, test_all = {}, false
function coop_test_grant(command)
  local uid = tonumber(string.match(command or "", "^wt_test_uid_(%d+)$"))
  if not uid or uid <= 0 or uid > 2147483647 then return 0 end
  test_uids[uid] = true
  return 1
end

-- Read only the dedicated campaign's launcher-generated local INI value.
-- "all" = everybody in this test world. The launcher writes it when no players are named.
function coop_test_config(list)
  test_uids = {}
  test_all = list == "all"
  for field in string.gmatch(tostring(list or ""), "[^,]+") do
    if string.match(field, "^%d+$") then coop_test_grant("wt_test_uid_" .. field) end
  end
  return 1
end

function coop_test_allowed(uid)
  return (test_uids[uid] or (test_all and uid > 0)) and 1 or 0
end

-- ===== Paket 3A: gorev metni <-> kayit slotlari (slot basina 3 bayt) =====
-- Lua yalniz cevirir, kalici kopya Warband kaydindaki gorev slotlarindadir.
local quest_text, quest_parts = "", {}
function coop_quest_text_pack(s, max_slots)
  s = tostring(s or ""):gsub("%z", "")
  local limit = max_slots * 3
  if #s > limit then
    -- UTF-8 harfini ortadan bolme
    while limit > 0 and s:byte(limit + 1) >= 128 and s:byte(limit + 1) < 192 do limit = limit - 1 end
    s = s:sub(1, limit)
  end
  quest_text = s
  return math.ceil(#s / 3)
end

function coop_quest_text_chunk(i)
  local a, b, c = quest_text:byte(i * 3 + 1, i * 3 + 3)
  return (a or 0) + (b or 0) * 256 + (c or 0) * 65536
end

function coop_quest_text_begin()
  quest_parts = {}
  return 0
end

function coop_quest_text_add(v)
  local a, b, c = v % 256, math.floor(v / 256) % 256, math.floor(v / 65536) % 256
  quest_parts[#quest_parts + 1] = string.char(a) .. (b > 0 and string.char(b) or "") .. (c > 0 and string.char(c) or "")
  return 0
end

function coop_quest_text_end()
  return table.concat(quest_parts)
end

-- Size of a world file in bytes, -1 when WSE2 does not let Lua open it.
function coop_save_size(slot)
  if type(slot) ~= "number" or slot < 0 then return -1 end
  for _, digits in ipairs({string.format("%02d", slot), tostring(slot)}) do
    local path = "%storage%/Savegames/sg" .. digits .. ".sav"
    local ok, size = pcall(function()
      local file = io.open(path, "rb")
      if not file then return nil end
      local bytes = file:seek("end")
      file:close()
      return bytes
    end)
    if ok and size then return size end
  end
  return -1
end

-- Dedicated servers do not consistently forward Module System display/log operations.
-- Use one file per server process under WSE's own module storage. Only numeric markers pass.
local metric_files = {}
function coop_metric_write(source, line)
  if type(source) ~= "number" or source < -1 or source > 12 or source ~= math.floor(source) then return 0 end
  if type(line) ~= "string" or #line > 220 then return 0 end
  local link = "^%[COOP%-LINK%] stage=%d+ conn=%-?%d+ slot=%-?%d+ bid=%d+ gen=%d+ kind=%-?%d+ t[ _]ms=%d+ code=%-?%d+$"
  local perf = "^%[COOP%-PERF%] stage=%d+ slot=%-?%d+ bid=%d+ gen=%d+ t[ _]ms=%d+$"
  if not line:match(link) and not line:match(perf) then return 0 end
  local ok, result = pcall(function()
    local path = metric_files[source]
    if not path then
      if source == -1 then
        path = "%storage%/coop_metrics_client.log"
      else
        local kind = source == 0 and "campaign" or ("worker_" .. tostring(source - 1))
        local base = "%storage%/coop_metrics_" .. kind .. "_" .. os.date("%Y%m%d%H%M%S") .. "_"
        for i = 0, 99 do
          local candidate = base .. tostring(i) .. ".log"
          local existing = io.open(candidate, "rb")
          if existing then existing:close() else path = candidate; break end
        end
      end
      if not path then return 0 end
      metric_files[source] = path
    end
    local file = io.open(path, "ab")
    if not file then return 0 end
    local written = file:write("[" .. os.date("%Y-%m-%d %H:%M:%S") .. "] " .. line:gsub("t ms=", "t_ms=") .. "\n")
    file:close()
    return written and 1 or 0
  end)
  return ok and result or 0
end

-- v65: who stands where in this scene, for the voice of the launchers (golauncher/voice.go). Numbers only: the key of a
-- launcher, centimetres, degrees, alive. Nothing is written while the launcher of the host has not put coop_voice_on.txt there.
local voice = {lines = {}, on = 0, looked = -10, number = 0}
function coop_voice_wanted()
  local now = os.time()
  if now - voice.looked >= 3 or now < voice.looked then
    voice.looked = now
    local ok, file = pcall(io.open, "%storage%/coop_voice_on.txt", "rb")
    voice.on = 0
    if ok and file then file:close(); voice.on = 1 end
  end
  voice.lines = {}
  return voice.on
end

function coop_voice_body(key, x, y, z, turn, alive)
  if #voice.lines < 64 then voice.lines[#voice.lines + 1] = string.format("%d %d %d %d %d %d", key, x, y, z, turn, alive) end
  return 0
end

function coop_voice_flush(slot, scene)
  if type(slot) ~= "number" or slot < 0 or slot > 63 then return 0 end
  voice.number = voice.number + 1
  local ok = pcall(function()
    local file = assert(io.open(string.format("%%storage%%/coop_voice_%d.txt", slot), "wb"))
    file:write(string.format("V1 %d %d\n", voice.number, tonumber(scene) or 0) .. table.concat(voice.lines, "\n") .. "\nEND\n")
    file:close()
  end)
  return ok and 1 or 0
end

function coop_ipc_campaign_scene_presence(slot, bid, generation, uid)
  return safe_call(coop.ipc and coop.ipc.campaign_scene_presence, slot, bid, generation, uid)
end

function coop_ipc_battle_scene_presence(bid, generation, uid)
  return safe_call(coop.ipc and coop.ipc.battle_scene_presence, bid, generation, uid)
end

function coop_chat_put(src, kind, who, body)
  return safe_call(coop.ipc and coop.ipc.chat_put, src, kind, who, body)
end

function coop_chat_next(src)
  if not (coop.ipc and coop.ipc.chat_next) then return 0, "", "" end
  local ok, kind, who, body = pcall(coop.ipc.chat_next, src)
  if not ok then
    print("[COOP-LUA] HATA: " .. tostring(kind))
    return 0, "", ""
  end
  return kind, who, body
end

-- Client: lines of a server that runs in another language (lua/coop/text.lua)
function coop_text_start(host, own)
  if not coop.text then return 0 end
  local ok, on = pcall(coop.text.start, host, own)
  if not ok then print("[COOP-LUA] HATA: " .. tostring(on)); return 0 end
  print("[COOP-LUA] Dil: sunucu " .. tostring(host) .. ", oyun " .. tostring(own) .. ", ceviri " .. tostring(on))
  return on
end

function coop_text_on()
  return coop.text and coop.text.on() or 0
end

function coop_text_story(line)
  if not coop.text then return 0, 0, "" end
  return coop.text.story(line)
end

function coop_text_say(line)
  return coop.text and coop.text.say(line) or line
end

-- The name of a party on the map: 1 and the new name when it has to change. A name that was made here is left alone.
local own_names = {}
function coop_text_name(line)
  if type(line) ~= "string" or own_names[line] then return 0, "" end
  local said = coop_text_say(line)
  if said == line then return 0, "" end
  own_names[said] = true
  return 1, said
end

-- Campaign server: is the world (seen by the name of one place) made in another language than this one? 1 = names have to be changed
function coop_text_world(place, own)
  if not (coop.text and coop.text.world) then return 0 end
  local ok, on = pcall(coop.text.world, place, own)
  if not ok then print("[COOP-LUA] HATA: " .. tostring(on)); return 0 end
  return on
end

function coop_text_world_done()
  if coop.text and coop.text.stop then coop.text.stop() end
  own_names = {}
end

-- ===== v55: Satranc. Sahne sunucusu taslari ve kurallari tutar, istemciler yalniz gosterir. =====
-- Kare = sutun + 8 * satir (a1 = 0). Tas: 0 bos, 1..6 beyaz piyon at fil kale vezir sah, 7..12 siyah.
coop.chess = (function()
  local C, games = {}, {}
  local KNIGHT = {{1, 2}, {2, 1}, {2, -1}, {1, -2}, {-1, -2}, {-2, -1}, {-2, 1}, {-1, 2}}
  local ROOK = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}}
  local BISHOP = {{1, 1}, {1, -1}, {-1, 1}, {-1, -1}}
  local ALL = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}, {1, 1}, {1, -1}, {-1, 1}, {-1, -1}}
  local floor = math.floor

  local function at(b, x, y) if x >= 0 and x < 8 and y >= 0 and y < 8 then return b[x + 8 * y] end end
  -- side 0 white, 1 black
  local function mine(p, side) return p > 0 and floor((p - 1) / 6) == side end

  local function attacked(b, sq, by)
    local x, y, base = sq % 8, floor(sq / 8), 6 * by
    local back = by == 0 and -1 or 1
    if at(b, x - 1, y + back) == base + 1 or at(b, x + 1, y + back) == base + 1 then return true end
    for _, d in ipairs(KNIGHT) do if at(b, x + d[1], y + d[2]) == base + 2 then return true end end
    for _, d in ipairs(ALL) do if at(b, x + d[1], y + d[2]) == base + 6 then return true end end
    local function line(dirs, piece)
      for _, d in ipairs(dirs) do
        local i, j = x + d[1], y + d[2]
        local p = at(b, i, j)
        while p == 0 do i, j = i + d[1], j + d[2]; p = at(b, i, j) end
        if p == base + piece or p == base + 5 then return true end
      end
    end
    return line(ROOK, 4) or line(BISHOP, 3) or false
  end

  local function in_check(g, side)
    for sq = 0, 63 do if g.b[sq] == 6 + 6 * side then return attacked(g.b, sq, 1 - side) end end
    return false
  end

  -- Plays without asking. Returns what is needed to take it back.
  local function play(g, from, to, promo)
    local b, side = g.b, g.turn
    local p, taken, base = b[from], b[to], 6 * side
    local undo = {from = from, to = to, p = p, taken = taken, ep = g.ep, castle = {g.castle[1], g.castle[2], g.castle[3], g.castle[4]}, half = g.half}
    b[from], b[to] = 0, p
    g.half = g.half + 1
    if taken > 0 then g.half = 0 end
    local ep = g.ep
    g.ep = nil
    if p == base + 1 then
      g.half = 0
      if to == ep then
        undo.ep_at = side == 0 and to - 8 or to + 8
        undo.ep_p = b[undo.ep_at]
        b[undo.ep_at] = 0
      end
      if to - from == 16 then g.ep = from + 8 elseif from - to == 16 then g.ep = from - 8 end
      if to >= 56 or to < 8 then b[to] = base + promo end
    elseif p == base + 6 then
      if to - from == 2 then b[to + 1], b[to - 1], undo.rook = 0, base + 4, {to + 1, to - 1}
      elseif from - to == 2 then b[to - 2], b[to + 1], undo.rook = 0, base + 4, {to - 2, to + 1} end
      g.castle[1 + 2 * side], g.castle[2 + 2 * side] = false, false
    end
    for corner, right in pairs({[7] = 1, [0] = 2, [63] = 3, [56] = 4}) do
      if from == corner or to == corner then g.castle[right] = false end
    end
    g.turn = 1 - side
    return undo
  end

  local function take_back(g, u)
    local b = g.b
    g.turn = 1 - g.turn
    b[u.from], b[u.to] = u.p, u.taken
    if u.ep_at then b[u.ep_at] = u.ep_p end
    if u.rook then b[u.rook[1]], b[u.rook[2]] = 4 + 6 * g.turn, 0 end
    g.ep, g.castle, g.half = u.ep, u.castle, u.half
  end

  local function legal(g)
    local b, side, list = g.b, g.turn, {}
    local base = 6 * side
    local function try(from, to)
      local u = play(g, from, to, 5)
      if not in_check(g, side) then list[#list + 1] = {from, to} end
      take_back(g, u)
    end
    for from = 0, 63 do
      local p = b[from]
      if mine(p, side) then
        local kind, x, y = p - base, from % 8, floor(from / 8)
        if kind == 1 then
          local up = side == 0 and 1 or -1
          if at(b, x, y + up) == 0 then
            try(from, from + 8 * up)
            if y == (side == 0 and 1 or 6) and b[from + 16 * up] == 0 then try(from, from + 16 * up) end
          end
          for dx = -1, 1, 2 do
            local q = at(b, x + dx, y + up)
            if q then
              local to = x + dx + 8 * (y + up)
              if mine(q, 1 - side) or (q == 0 and to == g.ep) then try(from, to) end
            end
          end
        elseif kind == 2 or kind == 6 then
          for _, d in ipairs(kind == 2 and KNIGHT or ALL) do
            local q = at(b, x + d[1], y + d[2])
            if q and not mine(q, side) then try(from, x + d[1] + 8 * (y + d[2])) end
          end
          if kind == 6 and not attacked(b, from, 1 - side) then
            if g.castle[1 + 2 * side] and b[from + 1] == 0 and b[from + 2] == 0 and not attacked(b, from + 1, 1 - side) then try(from, from + 2) end
            if g.castle[2 + 2 * side] and b[from - 1] == 0 and b[from - 2] == 0 and b[from - 3] == 0 and not attacked(b, from - 1, 1 - side) then try(from, from - 2) end
          end
        else
          for _, d in ipairs(kind == 3 and BISHOP or kind == 4 and ROOK or ALL) do
            local i, j = x + d[1], y + d[2]
            local q = at(b, i, j)
            while q do
              if mine(q, side) then break end
              try(from, i + 8 * j)
              if q > 0 then break end
              i, j = i + d[1], j + d[2]
              q = at(b, i, j)
            end
          end
        end
      end
    end
    return list
  end

  -- The same position: the same men, the same side to move, the same rights. En passant counts only if somebody can take.
  local function key(g)
    local k = {}
    for sq = 0, 63 do k[#k + 1] = string.char(65 + g.b[sq]) end
    for i = 1, 4 do k[#k + 1] = g.castle[i] and "y" or "n" end
    local ep = "-"
    if g.ep then
      for _, m in ipairs(g.moves) do if m[2] == g.ep and g.b[m[1]] == 1 + 6 * g.turn then ep = tostring(g.ep) end end
    end
    return table.concat(k) .. g.turn .. ep
  end

  local function too_few(b)
    local light, bishops = 0, {}
    for sq = 0, 63 do
      local kind = (b[sq] - 1) % 6 + 1
      if b[sq] > 0 and kind ~= 6 then
        if kind == 1 or kind == 4 or kind == 5 then return false end
        light = light + 1
        if kind == 3 then bishops[#bishops + 1] = (sq % 8 + floor(sq / 8)) % 2 end
      end
    end
    if light <= 1 then return true end
    if #bishops < light then return false end
    for _, colour in ipairs(bishops) do if colour ~= bishops[1] then return false end end
    return true
  end

  -- 0 goes on, 1 check, 2 mate, 3 stalemate, 4 three times, 5 fifty moves, 6 nobody can win
  local function judge(g)
    g.moves = legal(g)
    local check = in_check(g, g.turn)
    local k = key(g)
    g.seen[k] = (g.seen[k] or 0) + 1
    if #g.moves == 0 then g.state = check and 2 or 3
    elseif too_few(g.b) then g.state = 6
    elseif g.seen[k] >= 3 then g.state = 4
    elseif g.half >= 100 then g.state = 5
    else g.state = check and 1 or 0 end
  end

  function C.setup(t, fen) -- fen: only the tests use it
    local g = {b = {}, turn = 0, castle = {false, false, false, false}, half = 0, seen = {}, last = {64, 64}}
    for sq = 0, 63 do g.b[sq] = 0 end
    local men, turn, rights, ep = (fen or "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq -"):match("^(%S+) (%S+) (%S+) (%S+)")
    local x, y = 0, 7
    for c in men:gmatch(".") do
      if c == "/" then x, y = 0, y - 1
      elseif c:match("%d") then x = x + tonumber(c)
      else
        local kind = ("pnbrqk"):find(c:lower(), 1, true)
        g.b[x + 8 * y] = kind + (c == c:lower() and 6 or 0)
        x = x + 1
      end
    end
    g.turn = turn == "w" and 0 or 1
    for i, c in ipairs({"K", "Q", "k", "q"}) do g.castle[i] = rights:find(c, 1, true) ~= nil end
    if ep ~= "-" then g.ep = ep:byte(1) - 97 + 8 * (ep:byte(2) - 49) end
    games[t] = g
    judge(g)
    return 1
  end

  function C.free(t) games[t] = nil; return 1 end

  function C.move(t, from, to, promo)
    local g = games[t]
    if not g or g.state > 1 then return 0 end
    if promo < 2 or promo > 5 then promo = 5 end
    for _, m in ipairs(g.moves) do
      if m[1] == from and m[2] == to then
        play(g, from, to, promo)
        g.last = {from, to}
        judge(g)
        return 1
      end
    end
    return 0
  end

  -- whose turn, how it stands, the last move, how many moves he has
  function C.info(t)
    local g = games[t]
    if not g then return -1, 0, 64, 64, 0 end
    return g.turn, g.state, g.last[1], g.last[2], g.state > 1 and 0 or #g.moves
  end

  function C.word(t, k) -- six squares in 24 bits
    local g, value = games[t], 0
    if not g then return 0 end
    for i = 5, 0, -1 do value = value * 16 + (g.b[6 * k + i] or 0) end
    return value
  end

  function C.choice(t, k)
    local g = games[t]
    local m = g and g.moves[k + 1]
    return m and m[1] + 64 * m[2] or 0
  end

  function C.count(t, depth) -- perft, only the tests use it
    local function walk(g, left)
      if left == 0 then return 1 end
      local n = 0
      for _, m in ipairs(legal(g)) do
        local pawn = g.b[m[1]] == 1 + 6 * g.turn and (m[2] >= 56 or m[2] < 8)
        for promo = pawn and 2 or 5, 5 do
          local u = play(g, m[1], m[2], promo)
          n = n + walk(g, left - 1)
          take_back(g, u)
        end
      end
      return n
    end
    return walk(games[t], depth)
  end
  return C
end)()

function coop_chess_new(t) return safe_call(coop.chess.setup, t) end
function coop_chess_free(t) return safe_call(coop.chess.free, t) end
function coop_chess_move(t, from, to, promo) return safe_call(coop.chess.move, t, from, to, promo) end
function coop_chess_info(t) return safe_call(coop.chess.info, t) end
function coop_chess_word(t, k) return safe_call(coop.chess.word, t, k) end
function coop_chess_choice(t, k) return safe_call(coop.chess.choice, t, k) end
