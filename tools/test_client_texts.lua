-- Lines of a server in one language, said in another (module_files/lua/coop/text.lua).
-- usage: lua5.1 tools/test_client_texts.lua <folder with coop_text_*.txt> (made by: COOP_TEXT_ROOT=<game> go test -run RealTextLists)
local folder = assert(arg[1], "folder missing")
local open = io.open
io.open = function(path, mode) return open((path:gsub("^%%storage%%", folder)), mode) end
package.path = (arg[0]:match("^(.*)tools[/\\]") or "") .. "module_files/lua/?.lua;" .. package.path
local texts = require("coop.text")
local function list(code)
  local out = {}
  for line in open(folder .. "/coop_text_" .. code .. ".txt"):lines() do
    local key, text = line:match("^([^|]+)|(.*)$")
    if key then out[key] = text end
  end
  return out
end
local lists = {}
for _, code in ipairs({"en", "tr", "de", "cns"}) do lists[code] = list(code) end
local function text(code, key, values)
  local line = lists[code][key] or lists.en[key]
  return (line:gsub("{(%w+)}", function(name) return values[name] end))
end
local failed = 0
local function check(got, want) if got ~= want then failed = failed + 1; print("GOT  " .. got .. "\nWANT " .. want) end end

-- Story ids are decoded locally, including a retelling and WSE line breaks.
for _, sep in ipairs({"^^", "\n\n", "\r\n\r\n"}) do
  local tail = "WTstoryb:26" .. sep .. "WTstoryc:26"
  local part, town, extra = texts.story("WTstorya:26" .. sep .. tail)
  assert(part == 1 and town == 26 and extra == "")
  part, town, extra = texts.story(tail .. sep .. "(+1)")
  assert(part == 2 and town == 26 and extra == sep .. "(+1)")
end
for _, bad in ipairs({"WTstorya:26", "WTstoryb:1^^WTstoryc:10", "WTstoryb:3^^WTstoryc:4", "WTstorya:-1", "WTstoryb:999999^^WTstoryc:999999"}) do
  assert(texts.story(bad) == 0)
end
assert(texts.start("tr", "tr") == 0 and texts.say("Merhaba") == "Merhaba") -- the same language: nothing happens
for _, pair in ipairs({{"tr", "en"}, {"en", "tr"}, {"tr", "de"}, {"de", "en"}, {"tr", "cns"}, {"cns", "tr"}, {"en", "cns"}}) do
  local from, to = pair[1], pair[2]
  assert(texts.start(from, to) == 1)
  local lord, said = text(from, "trp_knight_1_2", {}), text(to, "trp_knight_1_2", {})
  for _, sep in ipairs({"^^", "\n\n", "\r\n\r\n"}) do
    local function paragraphs(code)
      return text(code, "str_npc15_backstory_a", {}):match("^%s*(.-)%s*$") .. sep ..
             text(code, "str_npc15_backstory_c", {}):match("^%s*(.-)%s*$")
    end
    check(texts.say(paragraphs(from)), paragraphs(to))
  end
  -- a player's name stays, a lord has his own in every language
  check(texts.say(text(from, "str_coop_v39_follow", {s55 = "Diablo"})), text(to, "str_coop_v39_follow", {s55 = "Diablo"}))
  -- The engine strips outer CSV padding before substitution, including in Chinese.
  local function party(code, name)
    return (lists[code].str_s5_s_party or lists.en.str_s5_s_party):match("^%s*(.-)%s*$"):gsub("{s5}", name)
  end
  check(texts.say(party(from, lord)), party(to, said))
  check(texts.say(text(from, "str_coop_v38_thanks", {s55 = lord})), text(to, "str_coop_v38_thanks", {s55 = said}))
  check(texts.say(text(from, "str_coop_v38_thanks", {s55 = lord}) .. "^" .. text(from, "str_coop_v39_followed", {s55 = "jungle"})),
        text(to, "str_coop_v38_thanks", {s55 = said}) .. "^" .. text(to, "str_coop_v39_followed", {s55 = "jungle"}))
  for _, line in ipairs({"Diablo", "jungle", "123", "", "^", "{", "100%", "xq zw {s1"}) do check(texts.say(line), line) end
end
assert(texts.start("tr", "xx") == 0 and texts.say("Diablo") == "Diablo") -- no list: as it came
print(failed == 0 and "ok" or failed .. " wrong")
os.exit(failed == 0 and 0 or 1)
