-- String viewer: shows any of the 50 message strings in the game's own box, one shot each.
--   emu.py ROM --out work/qa/strings/g0 --script tools/debug/strview.lua --var GROUP=0 --var "IDS='0-31'" --frames 99999
--   IDS: ids and ranges ("3,7,10-13"). VIEW_NUM=12345 sets the number codes 10/11 print. Runs with tools/debug/strings.py.
-- Each group opens in the screen that uses it: 0 in a つめがめ puzzle, 1 in the puzzle editor, 2 in the title demo. At the
-- first call of the message engine ($81:9C9F, string = $48/$49) a savestate is taken; every id restarts from it.
-- Shot when the string has ended ($81:9DDE), waits for a button ($81:9BF3) or shows its menu ($81:9A9A), or when a
-- line of the demo (group 2) has been typed. Log: "TEXT <address>" (textcover.py format) and "STRING g id frames how".
local MEM = emu.memType.snesMemory
local function peek(a) return emu.read(a, MEM) end
local function poke(a, v) emu.write(a, v, MEM) end
local MODES = { [0] = 0x09, [1] = 0x10, [2] = 0x13 }
local ids = {}
for part in IDS:gmatch("[^,]+") do
  local a, b = part:match("^(%d+)%-(%d+)$")
  for i = tonumber(a or part), tonumber(b or part) do ids[#ids + 1] = i end
end
local stateFile = OUT .. "engine_call.mss"
local dispatched, saved, ready = false, false, false
local idx, t0, how, at = 1, 0, nil, 0

L.on_exec(0x80A754, 0x80A754, function()
  if not dispatched then dispatched = true; poke(0x7E0043, MODES[GROUP]) end
end)
local function start()
  poke(0x7E0048, GROUP); poke(0x7E0049, ids[idx])
  local num = VIEW_NUM or 12345
  poke(0x7E0580, num & 0xFF); poke(0x7E0581, num >> 8)
  t0, how, ready = L.frame, nil, true
end
L.on_exec(0x819C9F, 0x819C9F, function()
  if saved or not dispatched then return end
  saved = true
  L.save_state(stateFile, start)  -- runs at the next instruction, before $48/$49 are read
end)
local started = 0
L.on_exec(0x819CF9, 0x819CF9, function()  -- the string's task starts: its pointer is in $149C/$14DC/$151C,x
  if not ready then return end
  started = started + 1
  if started > 1 then how = "OVERDRAWN" end  -- the game started another string before the shot
  L.log(string.format("TEXT %02X%02X%02X", peek(0x7E004C), peek(0x7E004B), peek(0x7E004A)))
end)
-- the caller waits for $0562 = 0 and then draws its next string over this one: keep it waiting
L.on_exec(0x819DDB, 0x819DDB, function() if ready then poke(0x7E0562, 1) end end)
for pc, what in pairs({ [0x819DDE] = "end", [0x819BF3] = "wait", [0x819A9A] = "menu" }) do
  L.on_exec(pc, pc, function() if ready and not how then how, at = what, L.frame end end)
end
L.on_frame(function(n)
  if not ready then return end
  if not how and n - t0 > 2500 then how, at = "TIMEOUT", n end
  if how and n - at >= 12 then
    ready, started = false, 0
    L.shot(string.format("s%d_%02d.png", GROUP, ids[idx]))
    -- what is on the text layer: origin in tiles, map (word 0400-07FF), the 64 slots (word 5800-5BFF)
    local f = io.open(string.format("%ss%d_%02d.vram", OUT, GROUP, ids[idx]), "wb")
    local bytes = { string.char(peek(0x7E0569), peek(0x7E056A)) }
    for _, r in ipairs({ { 0x0800, 0x0FFF }, { 0xB000, 0xB7FF } }) do
      for a = r[1], r[2] do bytes[#bytes + 1] = string.char(emu.read(a, emu.memType.snesVideoRam)) end
    end
    f:write(table.concat(bytes)); f:close()
    L.log(string.format("STRING %d %d %d %s", GROUP, ids[idx], at - t0, how))
    idx = idx + 1
    if not ids[idx] then L.stop() return end
    L.load_state(stateFile, start)
  end
end)
