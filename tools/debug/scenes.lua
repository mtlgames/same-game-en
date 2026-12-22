-- Scene list of tools/debug/warp.lua. Every name needs a row in scenes.tsv (tests/test_debug.py checks it).
-- Fields (docs/re/modes.md explains the modes, tasks and RAM):
--   mode   value for $43: the mode the dispatcher starts
--   task   run this task instead of the mode's own (24-bit address); $41 still shows `mode`
--   ram    {addr = value} written at the dispatch                  at     {[pc] = {addr = value} or function(peek, poke)}
--   steps  in order: { pc = wait until this runs, delay = frames since the last step, keys = "a+up", hold, gap, ram,
--          limit = frames after which a PC that never ran counts as a miss in MULTI mode (default 700) }
--   proof PC of the screen's own loop: must still run at the end
--   settle frames to wait after the last step before the shot in MULTI mode (default HOLD or 240)
local SG_IN = 0x81A023                      -- さめがめ board waits for input
local PZ_IN = 0x81B335                      -- つめがめ board waits for input
local MSG_IN = 0x819BF3                     -- a message waits for a button
local PAUSE_IN = 0x81A505                   -- pause window waits for input
local LEVEL_IN, PIECE_IN = 0x82BEC3, 0x82C2AE
local WHO_IN, RULE_IN = 0x81D02F, 0x81D43E  -- うらがめ setup: players, rules
local PZMENU_IN = 0x8299E4
local RANK_IN = 0x82BC7B
local OVER_IN = 0x82C819                    -- もうとれません waits

local function join(first, more)
  local t = {}
  for _, s in ipairs(first) do t[#t + 1] = s end
  for _, s in ipairs(more or {}) do t[#t + 1] = s end
  return t
end
local function presses(key, n, pc, delay)
  local t = {}
  for i = 1, n do t[i] = { pc = pc, delay = delay or 40, keys = key } end
  return t
end
local function with(t, u) for k, v in pairs(u or {}) do t[k] = v end return t end

-- One-shot hook: the cursor goes on the first cell whose right neighbour is equal (board: $7E:2320, 32 bytes a row).
-- The next press of "right" lands inside the group and makes the game count it, so A A clears it.
local function on_group()
  local done = false
  return function(peek, poke)
    if done then return end
    done = true
    local w, h = peek(0x7E0022), peek(0x7E0023)
    for y = 0, h - 1 do
      for x = 0, w - 2 do
        local c = peek(0x7E2320 + y * 32 + x)
        if c ~= 0 and c == peek(0x7E2321 + y * 32 + x) then
          poke(0x7E0026, x); poke(0x7E0027, y)
          return
        end
      end
    end
  end
end
local function clear(pc) return { { pc = pc, delay = 60, keys = "right" }, { delay = 40, keys = "a" }, { delay = 40, keys = "a" } } end

-- さめがめ: level (0-2, 3 = マニアック, which needs a memory pack) and piece select, then the board and more steps
local function sg(level, theme, more, extra)
  return with({ mode = 0x0B, at = { [LEVEL_IN] = { [0x7E0F3D] = level } }, proof = SG_IN,
    steps = join({ { pc = LEVEL_IN, delay = 30, keys = "a" } }, join(presses("down", theme, PIECE_IN),
      join({ { pc = PIECE_IN, delay = 40, keys = "a" } }, more))) }, extra)
end
-- end of the game forced on the first cleared group: $1D = 1 board empty, 2 no moves left (set by $80:9C13)
local function sg_finish(result, more, extra)
  return sg(1, 0, join(clear(SG_IN), more), with({ at = { [SG_IN] = on_group(),
    [0x81A156] = { [0x7E001D] = result } } }, extra))
end
-- つめがめ through its menu (it loads the puzzle set). `pick`: puzzle index, or a goal type to look for (type = n)
local function pz(pick, more, extra)
  local function choose(peek, poke)
    local k = pick.index
    if not k then  -- table of 16-bit pointers at [$19B3], one per puzzle; the first byte of a puzzle is its goal type
      local base, bank = peek(0x7E19B3) | peek(0x7E19B4) << 8, peek(0x7E19B5) << 16
      for i = 0, 49 do
        local p = peek(bank | base + 2 * i) | peek(bank | base + 2 * i + 1) << 8
        if peek(bank | p) == pick.type then k = i break end
      end
      if not k then error("no puzzle with goal type " .. pick.type) end
      L.log("NOTE goal type " .. pick.type .. " is puzzle index " .. k)
    end
    poke(0x7E1914, k)
  end
  return with({ mode = 0x15, proof = PZ_IN, steps = join({ { pc = PZMENU_IN, delay = 30, keys = "a" } }, more) },
    with({ at = with({ [0x81B276] = choose }, extra and extra.at) }, extra and { proof = extra.proof, settle = extra.settle }))
end
-- cleared (or failed) by force on the first group taken: goal counter $0467 = 0 before the goal check; $1D = 2 after it
local WIN = { [PZ_IN] = nil, [0x81B479] = { [0x7E0467] = 0, [0x7E0468] = 0 } }
local LOSE = { [0x81B485] = { [0x7E001D] = 2 } }
local function rank(presses_right, maniac)
  return { mode = 0x14, at = maniac and { [0x82BC0F] = { [0x7E19DB] = 1 } } or nil, proof = RANK_IN,
    steps = presses("right", presses_right, RANK_IN) }
end
local function card(solved, loop) return { mode = 0x09, task = 0x82A083, ram = { [0x7E1914] = solved }, proof = loop or 0x82A0D8 } end
-- A game that ends with 123456 points, so the name entry opens ($80:CB98: score $0F2B); more steps type on its keyboard
-- (cursor $08F9 = column, 5 is the gap; $08FA = row). The game then writes the name to the battery save.
local NAME_IN = 0x82A9DE
local function key(col, row) return { pc = NAME_IN, delay = 30, keys = "a", ram = { [0x7E08F9] = col, [0x7E08FA] = row } } end
local function sg_name(more, extra)
  return sg(1, 0, join(clear(SG_IN), join({ { pc = OVER_IN, delay = 100, keys = "a" } }, more)), with({ at = {
    [SG_IN] = on_group(), [0x81A156] = { [0x7E001D] = 2 },
    [0x80CB98] = { [0x7E0F2B] = 0x40, [0x7E0F2C] = 0xE2, [0x7E0F2D] = 0x01, [0x7E0F2E] = 0 } } }, extra))
end
local TYPED = { key(2, 2), key(7, 3), key(8, 5), key(8, 2) }  -- "Wg♥!" on the English keyboard
-- Puzzle editor: its menus are the message engine's (MENU_IN); own puzzles = $30:6190
local MENU_IN, NUM_IN, STAGE_IN, EDIT_IN = 0x819A9A, 0x81AB89, 0x81A9E2, 0x81A67E
local function menu(keys)  -- "da" = down, a
  local t = {}
  for k in keys:gmatch(".") do t[#t + 1] = { pc = MENU_IN, delay = 40, keys = k == "d" and "down" or k } end
  return t
end
local function digits(n)  -- every digit to its highest value
  local t = {}
  for i = 1, n do
    t[#t + 1] = { pc = NUM_IN, delay = 30, keys = "down" }
    if i < n then t[#t + 1] = { pc = NUM_IN, delay = 30, keys = "left" } end  -- it starts on the last digit
  end
  return t
end
local function ed(steps, proof, stages, extra)
  return with({ mode = 0x10, steps = steps, proof = proof or MENU_IN, ram = stages and { [0x306190] = stages } or nil }, extra)
end
local OKAY = { { pc = NUM_IN, delay = 30, keys = "a" } }
local PLACE = { { pc = EDIT_IN, delay = 90, keys = "a" }, 
  { pc = EDIT_IN, delay = 30, keys = "right", hold = 2 },  -- 5 frames are two cells of this board
  { pc = EDIT_IN, delay = 30, keys = "a" } }
local TEST = join(menu("aa"), join(PLACE, join({ { pc = EDIT_IN, delay = 30, keys = "select" } }, menu("dda"))))
local function ura(task, proof, ram, steps, settle) return { mode = 0x08, task = task, proof = proof, ram = ram, steps = steps, settle = settle } end

SCENES = {
  title = { mode = 0x04, proof = 0x82D168 },
  demo = { mode = 0x13, proof = 0x818D54, settle = 300 },
  menu = { mode = 0x05, proof = 0x82A4A0 },
  options = { mode = 0x06, proof = 0x82AE19 },
  options_mono = { mode = 0x06, proof = 0x82AE19, steps = presses("right", 1, 0x82AE19, 60) },

  sg_level = { mode = 0x0B, proof = LEVEL_IN },
  sg_level_maniac = { mode = 0x0B, at = { [0x82BE57] = { [0x7E19DB] = 1 } }, proof = LEVEL_IN },
  sg_piece_loose = { mode = 0x0B, at = { [LEVEL_IN] = { [0x7E0F3D] = 0 } }, proof = PIECE_IN,
    steps = { { pc = LEVEL_IN, delay = 30, keys = "a" } } },
  sg_piece_joined = { mode = 0x0B, at = { [LEVEL_IN] = { [0x7E0F3D] = 2 } }, proof = PIECE_IN,
    steps = join({ { pc = LEVEL_IN, delay = 30, keys = "a" } }, presses("down", 1, PIECE_IN)) },
  -- the ROM's own piece themes: 1 easy, 1 normal, 4 hard (more come only from memory packs)
  sg_theme_easy = sg(0, 0), sg_theme_normal = sg(1, 0),
  sg_theme_hard1 = sg(2, 0), sg_theme_hard2 = sg(2, 1), sg_theme_hard3 = sg(2, 2), sg_theme_hard4 = sg(2, 3),
  sg_pause = sg(1, 0, { { pc = SG_IN, delay = 60, keys = "l" } }, { proof = PAUSE_IN }),
  sg_end = sg_finish(2, nil, { proof = OVER_IN, settle = 200 }),
  sg_perfect = sg_finish(1, nil, { proof = 0x82C512, settle = 400 }),
  sg_after = sg_finish(2, { { pc = OVER_IN, delay = 100, keys = "a" }, { pc = 0x82B60D, delay = 200, keys = "a" } },
    { proof = PAUSE_IN, settle = 300 }),

  rank_easy = rank(0), rank_easy_left = rank(1), rank_normal = rank(2), rank_hard = rank(4),
  rank_maniac = rank(6, true), rank_maniac_left = rank(7, true),
  rank_password = { mode = 0x0E, proof = 0x82B60D },
  name_entry = { mode = 0x0E, task = 0x82A99B, proof = 0x82A9DE },
  rank_normal_left = rank(3), rank_hard_left = rank(5),
  sg_name_typed = sg_name(TYPED, { proof = NAME_IN }),
  sg_name_ranked = sg_name(join(TYPED, { { pc = NAME_IN, delay = 30, keys = "start" } }), { proof = 0x82B60D, settle = 400 }),
  -- the cursor on the last choice of a menu, beside its longest words
  menu_last = { mode = 0x05, proof = 0x82A4A0, steps = presses("down", 4, 0x82A4A0) },
  sg_level_last = { mode = 0x0B, proof = LEVEL_IN, steps = presses("down", 2, LEVEL_IN) },
  sg_pause_last = sg(1, 0, join({ { pc = SG_IN, delay = 60, keys = "l" } }, presses("down", 2, PAUSE_IN)), { proof = PAUSE_IN }),

  ura_who = ura(0x81CFA5, WHO_IN),
  ura_com_weak = ura(0x81CFA5, WHO_IN, nil, presses("down", 1, WHO_IN, 60)),
  ura_com_normal = ura(0x81CFA5, WHO_IN, nil, presses("down", 2, WHO_IN, 60)),
  ura_com_strong = ura(0x81CFA5, WHO_IN, nil, presses("down", 3, WHO_IN, 60)),
  ura_rules = ura(0x81D3F0, RULE_IN),
  ura_rules_2 = ura(0x81D3F0, RULE_IN, nil, join(presses("down", 1, RULE_IN, 60), presses("right", 1, RULE_IN))),
  ura_rules_3 = ura(0x81D3F0, RULE_IN, nil, join(presses("down", 1, RULE_IN, 60), presses("right", 2, RULE_IN))),
  ura_rules_off = ura(0x81D3F0, RULE_IN, nil, join(presses("down", 1, RULE_IN, 60), presses("right", 3, RULE_IN))),
  ura_play = { mode = 0x08, proof = 0x81EA18, settle = 800,
    steps = { { pc = WHO_IN, delay = 60, keys = "a" }, { pc = RULE_IN, delay = 60, keys = "a" } } },
  ura_1p_win = ura(0x81DA7A, 0x81DAC9, { [0x7E196F] = 9, [0x7E1970] = 1 }, nil, 600),
  ura_2p_win = ura(0x81DA7A, 0x81DAC9, { [0x7E196F] = 1, [0x7E1970] = 9 }, nil, 600),
  -- a real match, computer against computer: only the real way in draws "1 WIN MATCH" over the seesaw
  ura_match_end = { mode = 0x04, proof = 0x81DAC9, settle = 270,
    steps = { { pc = 0x82D168, delay = 60, keys = "start" }, { pc = 0x82A4A0, delay = 60, keys = "down" },
      { pc = 0x82A4A0, delay = 40, keys = "a" }, { pc = WHO_IN, delay = 60, keys = "down" }, { pc = WHO_IN, delay = 40, keys = "right" },
      { pc = WHO_IN, delay = 40, keys = "down" }, { pc = WHO_IN, delay = 40, keys = "a" },
      { pc = RULE_IN, delay = 60, keys = "a" }, { pc = 0x81DAC9, limit = 7500 } } },
  ura_draw = ura(0x81DA7A,0x81DAC9, { [0x7E196F] = 5, [0x7E1970] = 5 }),
  ura_match_1p = ura(0x81E2BB, 0x81E2F6, { [0x7E1942] = 1 }),
  ura_match_2p = ura(0x81E2BB, 0x81E2F6, { [0x7E1942] = 2 }),
  ura_again = ura(0x81E5D5, 0x81E61D),

  pz_menu = { mode = 0x15, proof = PZMENU_IN },
  pz_menu_load = { mode = 0x15, proof = PZMENU_IN, steps = presses("down", 1, PZMENU_IN) },
  pz_menu_last = { mode = 0x15, proof = PZMENU_IN, steps = presses("down", 3, PZMENU_IN) },
  pz_select = { mode = 0x15, task = 0x829473, proof = 0x8294FF, ram = { [0x7E19DB] = 1 } },
  pz_password = { mode = 0x15, task = 0x829D20, proof = 0x829D66 },
  pz_greeting = pz({ index = 0 }, nil, { proof = MSG_IN, settle = 420 }),
  pz_goal_left = pz({ type = 0 }, presses("a", 3, MSG_IN)),
  pz_goal_link = pz({ type = 6 }, nil, { settle = 420 }),
  pz_goal_score = pz({ type = 11 }, nil, { settle = 420 }),
  pz_pause = pz({ index = 5 }, { { pc = PZ_IN, delay = 60, keys = "l" } }, { proof = PAUSE_IN }),
  pz_pause_password = pz({ index = 5 }, join({ { pc = PZ_IN, delay = 60, keys = "l" } }, join(presses("down", 2, PAUSE_IN, 30),
    { { pc = PAUSE_IN, delay = 30, keys = "a" } })), { proof = 0x80E2B9 }),
  pz_clear = pz({ index = 5 }, clear(PZ_IN), { at = with({ [PZ_IN] = on_group() }, WIN), proof = 0x81B74A, settle = 120 }),
  pz_fail = pz({ index = 5 }, clear(PZ_IN), { at = with({ [PZ_IN] = on_group() }, LOSE), proof = 0x81B7BD, settle = 120 }),
  pz_clear_10 = pz({ index = 9 }, join(clear(PZ_IN), { { pc = 0x81BB09, delay = 120, keys = "a" } }),
    { at = with({ [PZ_IN] = on_group() }, WIN), proof = 0x82A0D8, settle = 200 }),
  pz_card_10 = card(10), pz_card_20 = card(20), pz_card_30 = card(30), pz_card_40 = card(40),
  pz_card_50 = card(50, 0x82A2CF),
  editor = { mode = 0x10, proof = 0x819A9A },
  ed_clear_which = ed(menu("a")), ed_link_which = ed(menu("da")),
  ed_link_number = ed(join(menu("daa"), digits(2)), NUM_IN),
  ed_link_goal = ed(join(menu("daa"), join(digits(2), OKAY)), EDIT_IN),
  ed_score_number = ed(join(menu("dda"), digits(5)), NUM_IN),
  ed_score_goal = ed(join(menu("dda"), join(digits(5), OKAY)), EDIT_IN),
  ed_what_next = ed(join(menu("aa"), { { pc = EDIT_IN, delay = 90, keys = "select" } })),
  ed_choose = ed(nil, nil, 1), ed_load_ask = ed(menu("da"), nil, 1), ed_new_warning = ed(menu("dada"), nil, 1),
  ed_stage = ed(menu("daa"), STAGE_IN, 1),
  ed_stage_10 = ed(join(menu("daa"), { { pc = STAGE_IN, delay = 40, keys = "up" } }), STAGE_IN, 10),  -- wraps to the last
  ed_test = ed(TEST, PZ_IN), ed_test_pause = ed(join(TEST, { { pc = PZ_IN, delay = 90, keys = "l" } }), PAUSE_IN),
  -- the two pieces placed in the editor are cleared for real, then the game asks what to do with the puzzle
  ed_save = ed(join(TEST, clear(PZ_IN)), MENU_IN, nil, { at = { [PZ_IN] = on_group() }, settle = 1200 }),
  ed_saved = ed(join(TEST, join(clear(PZ_IN), menu("a"))), MSG_IN, nil, { at = { [PZ_IN] = on_group() }, settle = 60 }),
  staff_roll = { mode = 0x0F, proof = 0x828E88, settle = 700 },
  -- after the first page the page counter $0453 jumps near the end (28 pages, table $82:CBD6); then the last page and
  -- the fade to its idle loop. For every page: --var EXPLORE=1 --var "SCENE='staff_roll'" --frames 12000 --shot-every 60
  staff_end = { mode = 0x0F, proof = 0x828B71, settle = 60, steps = { { pc = 0x828B71, limit = 6000 } },
    at = { [0x829178] = function(peek, poke) if peek(0x7E0453) < 24 then poke(0x7E0453, 24) end end } },

  err_memory_pack = { mode = 0x0C, proof = 0x8194F4 },
  err_rom_pack = { mode = 0x0C, ram = { [0x7E0552] = 7 }, proof = 0x8194F4 },
  err_controller = { mode = 0x0D, proof = 0x8194B4 },
}
