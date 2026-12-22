-- Debug warp: from a cold boot, land on any screen of SCENES (tools/debug/scenes.lua) by name.
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='perfect'" --frames 600 --sheet
--   several scenes in one emulator (one slot, a shot each; --frames must cover them all, MULTI stops the run when done):
--     --var "MULTI='pause_sg,perfect'" [--var HOLD=300] --frames 99999
--   GOD=1: うらがめ / たいせん timers and boards are left alone; nothing in this game can kill a warp, so GOD, NOENC and
--   FAST of the template have no use here.
--   scene_states.py regen passes SCENE_FLAG/SCENE_VAL (tools/debug/scenes.tsv: the mode byte $41): this logs
--   "SCENE_OK <scene>" / "SCENE_FAIL <scene>" when the check flips. A scene is OK only while its flag holds AND its
--   `proof` PC (the screen's own input loop) ran within the last PROOF_AGE frames.
--
-- How it works (docs/re/modes.md): $80:A749 runs the mode in $43 as a child task from the table at $80:A77C. The first
-- pass after power-on would start the title; the warp rewrites $43, or the task pointer $AE-$B0 taken from the table.
dofile(ROOT .. "tools/debug/scenes.lua")

local MEM = emu.memType.snesMemory
local function peek(a) return emu.read(a, MEM) end
local function poke(a, v) emu.write(a, v, MEM) end
local function pokes(t) for a, v in pairs(t or {}) do poke(a, v) end end
local PROOF_AGE = 30

local name, scene            -- the scene being warped to
local phase = "boot"         -- boot -> warped
local step, stepAt, armed    -- route position; frame of the last action; the step's PC was seen
local proofAt = -math.huge
local t0 = 0                 -- frame of the warp
local hooks = {}             -- PC -> true once a hook is installed for it
local names = {}
if MULTI then for n in MULTI:gmatch("[^,]+") do names[#names + 1] = n end
elseif SCENE and SCENE ~= "" then names[1] = SCENE end
for _, n in ipairs(names) do if not SCENES[n] then error("warp.lua: no scene " .. n) end end

-- One hook per PC, serving whichever scene is active.
local function onpc(pc)
  if hooks[pc] then return end
  hooks[pc] = true
  L.on_exec(pc, pc, function()
    if phase ~= "warped" or not scene then return end
    if scene.at and scene.at[pc] then
      local f = scene.at[pc]
      if type(f) == "function" then f(peek, poke) else pokes(f) end
    end
    if scene.proof == pc then proofAt = L.frame end
    local s = scene.steps and scene.steps[step]
    if s and s.pc == pc and L.frame - stepAt >= (s.delay or 0) then armed = true end
  end)
end
for _, n in ipairs(names) do
  local s = SCENES[n]
  if s.proof then onpc(s.proof) end
  for pc in pairs(s.at or {}) do onpc(pc) end
  for _, st in ipairs(s.steps or {}) do if st.pc then onpc(st.pc) end end
end

local function begin(n)
  name, scene, phase = n, SCENES[n], "ready"
  step, stepAt, armed, proofAt = 1, L.frame, false, -math.huge
end

-- The dispatcher: $80:A754 is LDA $43 (the mode), $80:A772 follows the copy of the task pointer to $AE-$B0.
local stateFile = OUT .. "first_dispatch.mss"
local captured = false
L.on_exec(0x80A754, 0x80A754, function()
  if not scene and #names > 0 then begin(names[1]) end
  if phase ~= "ready" then return end
  if scene.mode then poke(0x7E0043, scene.mode) end
  pokes(scene.ram)
end)
L.on_exec(0x80A772, 0x80A772, function()
  if phase ~= "ready" then return end
  if scene.task then
    poke(0x7E00AE, scene.task & 0xFF); poke(0x7E00AF, (scene.task >> 8) & 0xFF); poke(0x7E00B0, scene.task >> 16)
  end
  pokes(scene.ram)
  phase, t0, stepAt = "warped", L.frame, L.frame
  L.log("WARP " .. name .. " frame " .. L.frame)
end)

-- Text coverage (the skill's textcover.py): the address of every message the scene shows, taken at the start of the
-- string's task, its pointer in $4A-$4C.
L.on_exec(0x819CF9, 0x819CF9, function()
  if phase == "warped" then L.log(string.format("TEXT %02X%02X%02X %s", peek(0x7E004C), peek(0x7E004B), peek(0x7E004A), name)) end
end)

local function run_steps()
  local s = scene.steps and scene.steps[step]
  if not s or not L.route_done() then return end
  if s.pc and not armed then return end
  if not s.pc and L.frame - stepAt < (s.delay or 0) then return end
  if s.keys then L.press(s.keys, s.hold or 5); L.press("-", s.gap or 12) end
  if s.ram then pokes(s.ram) end
  step, stepAt, armed = step + 1, L.frame + (s.keys and (s.hold or 5) + (s.gap or 12) or 0), false
end

local last, idx, wait = nil, 1, nil
L.on_frame(function(n)
  if MULTI and not captured then
    -- $80:A749 has not run its first dispatch yet at this point of the boot: every scene restarts from here
    captured = true
    L.save_state(stateFile)
  end
  if #names == 0 then  -- no scene (scene_states.py --sav-cases): a route drives the game, only the flag is watched
    local ok = SCENE_FLAG and peek(SCENE_FLAG) == SCENE_VAL
    if SCENE_FLAG and ok ~= last then L.log((ok and "SCENE_OK" or "SCENE_FAIL") .. " - frame " .. n); last = ok end
    return
  end
  if phase ~= "warped" then return end
  run_steps()
  for _, f in ipairs(scene.shots or {}) do
    if n - t0 == f then L.shot(string.format("%s_%05d.png", name, f)) end
  end
  if SCENE_FLAG then
    local ok = peek(SCENE_FLAG) == SCENE_VAL and (not scene.proof or n - proofAt <= PROOF_AGE)
      and not (scene.steps and scene.steps[step])
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. name .. " frame " .. n)
      last = ok
    end
  end
  local steps_left = scene.steps and scene.steps[step]
  if not steps_left and not wait then wait = n + (scene.settle or HOLD or 240) end
  if not MULTI then
    -- the scene has settled: end the run here, so --frames is only a cap (EXPLORE=1 runs on to --frames)
    if wait and n >= wait and not EXPLORE then L.stop() end
    return
  end
  if phase == "warped" then
    if (wait and n >= wait) or (steps_left and n - stepAt > (steps_left.delay or 0) + (steps_left.limit or 700)) then
      local fresh = n - proofAt <= PROOF_AGE
      L.shot(name .. ".png")
      if DUMP then L.dump_ppu(name) end  -- <scene>.vram.bin, .pal.bin, .oam.bin, .ppu.txt
      L.log(string.format("MULTI %s frames %d mode %02X proof %s steps %s", name, n - t0, peek(0x7E0041),
        scene.proof and tostring(fresh) or "-", steps_left and "LEFT " .. step or "done"))
      wait, idx, phase = nil, idx + 1, "loading"
      if not names[idx] then L.stop() return end
      L.load_state(stateFile, function() begin(names[idx]) end)
    end
  end
end)
