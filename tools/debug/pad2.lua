-- A second player who presses at random on the うらがめ board: directions and A on controller 2, nothing in menus.
--   play.py SESSION --rom ROM --script tools/debug/pad2.lua      (every step of the session)
-- Needs "Port2" in the emulator settings (tools/emu-config/mesen-settings.json).
local BOARD = 0x81EA18  -- the board's own loop (docs/re/modes.md), runs every frame while pieces can be cleared
local KEYS = { "up", "down", "left", "right", "a", "a" }
local key, left, seen = nil, 0, -100
math.randomseed(os.time())
L.on_exec(BOARD, BOARD, function() seen = L.frame end)
emu.addEventCallback(function()
  if L.frame - seen > 5 then return end
  if left <= 0 then key, left = KEYS[math.random(#KEYS)], 24 end
  left = left - 1
  emu.setInput(left >= 18 and { [key] = true } or {}, 1)
end, emu.eventType.inputPolled)
