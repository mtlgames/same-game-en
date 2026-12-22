-- Whole staff roll from a cold boot: one shot of every page while it stands still, pNN.png (tools/qa.py).
--   emu.py ROM --out work/qa/staff --script tools/debug/staff.lua --frames 14000
-- $82:90BE runs once a page, when it has finished sliding in; $82:909B when the last page (PRESENTED BY) has.
local MEM = emu.memType.snesMemory
local dispatched, page, shotAt, last = false, 0, nil, false
L.on_exec(0x80A754, 0x80A754, function()
  if not dispatched then dispatched = true; emu.write(0x7E0043, 0x0F, MEM) end
end)
L.on_exec(0x8290BE, 0x8290BE, function() shotAt = L.frame + 30 end)
L.on_exec(0x82909B, 0x82909B, function() if not last then last, shotAt = true, L.frame + 30 end end)
L.on_frame(function(n)
  if not shotAt or n < shotAt then return end
  shotAt = nil
  page = page + 1
  L.shot(string.format("p%02d.png", page))
  L.log("PAGE " .. page .. " counter " .. emu.read(0x7E0453, MEM) .. (last and " last" or ""))
  if last then L.stop() end
end)
