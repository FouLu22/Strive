# Strive | The Legend of Kiana studio handbook

Godot **4.8** project (this `game/` folder). Open `game/project.godot` in Godot 4.8.

## Arena presentation

Use [Visual Rebirth](../docs/visual-rebirth.md) for all Arena art and screen
measurements. Gameplay coordinates in this document remain 480×270. Arena
renders at 960×540, with two presentation pixels per world unit.

## Branches
- Branch from `main` and keep PRs focused. "Done", the QA gate and the boundaries are in
  [AGENTS.md](../AGENTS.md); `bash scripts/check.sh` runs every check.

## Display & scale

The [Art Lead](ART.md) checks all incoming art against Kiana as she is in the arena.
- Viewport **480x270**, stretch mode `viewport`, integer scaling (x4 = 1080p, x8 = 4K).
- Tiles **16 px**. One room = one screen = **30 x 17 tiles = 480 x 272 px**.
  Room (x, y) covers pixels `[x*480, (x+1)*480) x [y*272, (y+1)*272)`.
- Characters ~44 px tall on 48 px canvases, **feet at the node origin** (sprite offset up).
- Texture filter: nearest (project default). Never scale pixel art by non-integers.

## Folders (all under `game/`)

`assets/` (art; PixelLab layout `rotations/<dir>.png`, `animations/<action>/<dir>/frame_NNN.png`;
pixelfx sheets untouched with their LICENSE), `scenes/` and `scripts/` by system (core, player,
enemies, props, objects, levels, ui, systems, vfx), `data/` (items; format in
`data/README.md`), `tools/` (art scripts `make_*.py`, tests `*_test.gd`,
QA runner in `tools/qa/`). The arena's scene, `scenes/levels/training_ground.tscn`, is edited by hand.

## Contracts between areas

### Autoloads
- `GameState` (`scripts/systems/game_state.gd`, Engineering): health in **half hearts**
  (`max_health = 6` = 3 hearts), `keys`, `flags` dictionary, `spawn_area/spawn_point`.
  Signals: `health_changed(health, max)`, `keys_changed(keys)`, `flag_changed`,
  `player_died`, `message(text)`. Save system: `to_dict()` / `from_dict()`.
  Input actions are registered in code: `move_up/down/left/right, attack, kick, dash, run, interact, pause, world_map`.
  `run` (hold Shift or keep B held after a dodge, tap to toggle on touch) moves Kiana at 1.6x walking
  speed with the `run` animation and `run-dust` puffs. Dash is K/X/B.
  The pause menu's Controls page lists every binding.
  Touch controls should call `Input.action_press/release` with these names.
- `VFX` (`scripts/vfx/vfx.gd`, Engineering): `VFX.spawn(name, pos, rotation := 0.0, parent := null)`,
  `VFX.flash(canvas_item)`. Gameplay code calls it via `get_node_or_null("/root/VFX")` so the game runs without it.
  The effects and their settings are listed in `VFX` itself; the sheets are in `assets/vfx/pixelfx/`.

### UI plug-in points
`scenes/core/main.tscn` instances the scenes in `ArenaMode.UI_SCENES` into its `UI` CanvasLayer (layer 10):
the HUD, the touch controls and the pause menu.

### UI & systems
- Autoloads: `SaveManager` (JSON slots in `user://saves_arena/`, settings in `user://settings.cfg`; the arena
  uses slot 0). `GameState` also holds Glimmers, items and play time; all of it is in `to_dict()`.
- Flow: `run/main_scene` is `scenes/core/boot.tscn`, which goes straight to `scenes/core/main.tscn`.
- Nothing saves by itself: the pause menu's Save writes the slot. Nodes in group `persist` with
  `save_data()/load_data()` are saved too; other systems can `SaveManager.register_provider()`.
- `DialogueManager` is what is left of the dialogue system: there is no dialogue box, so it only emits
  `dialogue_ended` for code that waits for it.
- Menus: controller A confirms (`ui_accept`) and B goes back (`ui_cancel`); `_setup_input()` adds those
  joypad buttons to Godot's key defaults. A and B are also attack and dash/run, so every menu that resumes
  the game calls `GameState.guard_menu_input()` on close, and Kiana reads `GameState.action_pressed()` /
  `action_just_pressed()`: a menu button still held is ignored until released (no dodge, sprint or punch).
- Pause menu (`pause` action): Resume, Restart Encounter, Arena Menu, Controls, Settings, Save. Touch controls appear on
  touchscreens (setting: Auto/On/Off) and press the same input actions.
- UI look (minimal, Dec 2026): `scenes/ui/theme/kiana_theme.tres` plus `scenes/ui/ui_style.gd`
  (`UIStyle`: palette, fonts, panel boxes, code drawing helpers). Body text is Kiana Clean 12 at 12 px,
  titles Kiana Round 16 at 16 px (both PixelLab). Use only these sizes or exact multiples (the title
  logo is Round 16 at 32), never anything in between, or the pixels blur. Panels are flat navy with a
  1 px line (`assets/ui/min/`, `tools/make_minimal_ui_art.py`) and 90% opacity set in the theme, never
  in the art. Text has a 1 px ink shadow instead of an outline. Selected = lighter face with a gold
  line, pressed = ink face, disabled = `DisabledButton`. Theme variations: `TitleLabel`, `NameLabel`,
  `MutedLabel`, `RaisedPanel`, `DimPanel`. Icons and hearts still come from `tools/make_ui_art.py`.
- Web export: preset "Web" in `export_presets.cfg` (no threads, so it runs on any static host).
  Deploy with `tools/deploy_web.sh <gh-pages checkout>`: no PWA service worker (keep it off),
  the .pck gets a per-commit name, and `tools/web/index.service.worker.js` must stay on gh-pages
  for good, since it retires the caching worker one Dec 2026 deploy installed.

### Kiana's animations
`ArenaHero` (`scripts/player/arena_hero.gd`) cuts her sheets in `assets/rebirth/fighter/`, one per action, eight directions each.
Clip names are `<action>_<dir>`; dirs `south, south_east, east, north_east, north, north_west, west, south_west`.
Actions: `idle, ready, walk, run`, their starts and stops, `dash, dash_end`, `jab, cross, spin_kick`, the casting poses, `hurt, death`.
The sheets come from `tools/vfx/elemental_mayhem/source/characters/fighter/draw.py`
([how it works](../docs/visual-rebirth.md)). `Kiana.cast_pose()` plays a casting pose for its own length. Poses show only while
she stands still (walking plays `walk`, a dash ends them) and never lock her: the 6-frame `CAST` state of
3-element casts is the only stop.

### Enemies
Extend `Enemy` (`scripts/enemies/enemy.gd`), override `_ai(delta)` and set `velocity`.
Scene needs `Sprite` (AnimatedSprite2D, anim `idle`), `Hurtbox`, `Contact` (Hitbox), body shape.
`max_hp` is in points of damage: a jab does 1, a cross 2, a kick 3. Contact damage is in half hearts.

### The arena (2026-12-21, the only place since 2026-12-25)

Playing guide: [docs/arena-mode.md](../docs/arena-mode.md). Contracts for code:
- `Main.change_area` always loads the arena, whatever place is asked for.
- `Main.restart_arena()` reloads the arena, then `CombatTrials.replay(ArenaMode.encounter)`.
  `CombatTrials.TOOLS` are the tool settings a restart keeps.
- Global switches: `Enemy.ai_frozen` (set through `Enemy.freeze_ai()`), `CombatTrials.damage_dealt` /
  `damage_taken` (1.0 = the real game). A new enemy that overrides
  `_state_chase` must hold still while `ai_frozen`.
- Groups used for clean-up and counters: `enemy_projectile`, `pickup`, `vfx_effect`. New
  projectiles and effects must join theirs.
- Menu rows are `OptionRow`s in `scenes/ui/arena_menu.gd`; a new tool goes there, on one of the five tabs.

### Combat (demanding but fair)
Her blows are the `BLOWS` table in `scripts/player/martial_arts.gd`, her dodge is `DODGE` in `scripts/player/kiana.gd`, and the
enemy contract is in `scripts/enemies/enemy.gd`. The frame data, what a hit does and the plan are in
[Martial arts](../docs/arena-mode.md#martial-arts). Test: `martial_arts`.

- **Input buffer**: attack and dodge pressed up to 9 frames (0.15 s) early still come out at the
  first legal frame. During a blow the next two presses are remembered.
- **No stamina** (removed 2026-12-17 by the Lead Designer: too restrictive). Attacks, dodges
  and sprinting are free; the cost of an action is its recovery.
- **Dodge**: 2 frames of startup, 10 invulnerable, 8 of recovery. A **perfect dodge** triggers on frames 3–7 and slows time to
  0.4x for 0.5 s. A later evade still avoids the hit.
  A swing evaded during the i-frames cannot hit after them while it keeps overlapping (`Hurtbox._evaded`).
- **Enemy contract** (`Enemy`): `Contact` is only active during an attack (`strike(on, dmg, knock)`).
  Every attack starts with `windup(red, time, sound)`: the sprite pulses white (can be deflected) or red
  (dodge only, plays `danger`). `request_attack()` / `release_attack()`: at most 2 enemies attack at
  once. `poise` = hits absorbed without flinching. `parried(by)` staggers for `parry_stagger` s; nothing
  calls it until her open-hand deflect arrives with step 2 of the martial arts. Until then she dodges white attacks too. Heart drops 15 %.
- **Enemies**: slime (wind-up 0.45 s squash + gurgle, pounce at the locked spot, stuck 0.6 s), bat (circles,
  hovers 0.4 s, dives), wolf (6 HP, snarl 0.45 s, lunge, skid, flanks behind Kiana),
  boar (10 HP, poise 2, red charge 0.6 s for 3, white tusk toss up close), scarab (6 HP, rattle 0.5 s, rush;
  a kick that ends her punches flips it; other blows clang off the shell).
- **Feel**: every hit given or taken has hitstop (0.07, 0.1 and 0.16 s for jab, cross and kick), screen
  shake, knockback, a spark and a sound. VFX owns time scale (`hitstop`, `slowmo`).
- **Arena**: `scenes/levels/training_ground.tscn`. The trial board
  (`scripts/objects/trial_board.gd`, dialogue `trial_board`) runs six trials in `CombatTrials`
  (`scripts/objects/combat_trials.gd`): the gate shuts, waves spawn, the first win of each pays a Piece of
  Heart. The win flag and pickup flag are independent. Unclaimed rewards return on entry.
  Slime Girl's two children count toward wave completion. Run `tools/trial_rewards_test.gd`
  for missed pickups, save recovery, duplicate prevention and the split encounter.
  A readout over Kiana names perfect dodges and how many frames a dodge missed by.

### Hits
- Her blows reach what `reach` and `cone` in `BLOWS` allow, on the ticks in `hits`. Every blow hurts a given enemy once.
- Spells hit with their drawn pixels: the opaque pixels of each picture are the damage area.
- Debug: **F3** toggles the hitbox view (red = attack, green = hurtbox). On web, add `?hitboxes` to the URL.

### Element magic

Kiana's magic is the element queue.

- Controls: hold `element_hold` (Space / F, RT), tap `element_fire` (L, B), `element_ice`
  (O, RB), `element_lightning` (I, Y), `element_earth` (K, A), `element_water` (J, X), release to
  cast forward. While holding, `element_area` (U, LB) casts around Kiana and `element_imbue`
  (H, LT) puts Fire on her fists; `element_clear` (N, R3) empties the queue. While the hold is
  down Kiana walks but never punches, kicks or dodges; buttons still down
  after the release are guarded (`GameState.guard_actions`). The right stick aims.
- Queue (`scripts/player/element_magic.gd`): up to 3. Fire/Ice and Lightning/Earth cancel;
  Water with Lightning zaps Kiana for half a heart. No mana: each combo key (sorted F I L E W,
  e.g. "FEW") has its own cooldown, shared by its three cast types.
- Table (`scripts/items/element_spells.gd`): 38 combos, names, damage, cooldowns. Shape by
  rule: Earth = thrown rock, else Lightning = instant arc that jumps, else Ice without Water =
  shards, else a spray cone (fire, water, steam, frost). Casting: `scripts/player/element_caster.gd`.
- Statuses (`scripts/enemies/element_status.gd`, one node per enemy, made on first hit; payload
  `scripts/items/element_hit.gd` resolved in `Enemy._spell_damage`): wet 6 s (lightning x2 and
  dries it, chill freezes at once, fire dries it), burning 1 dmg/s, chilled 3 s (40 % slower,
  a second chill freezes), frozen 2 s (bosses 1.2 s, then 5 s freeze immunity), shocked 0.4 s
  stun (bosses only flinch). Fire thaws ice and ignites; water or ice put out burning.
- HUD: `scenes/ui/element_hud.gd` (3 slots, combo name, cooldown chips, the fire on her fists). Icons: `assets/ui/elements/`.
- The Arena menu has the combos and the practice tools (reset cooldowns, no
  cooldowns, damage numbers, spawn any of 19 foes and bosses via `CombatTrials.PRACTICE`,
  clear the arena). Damage numbers: `scripts/vfx/damage_numbers.gd`.
- Casts are drawn by `scripts/vfx/directional_cast.gd` from `assets/vfx/mayhem/directional/`.
  PixelFX remains for secondary effects. See ART.md "Element magic effects".
- New character and enemy animations: `tools/vfx/elemental_mayhem/source/animate.py` (ART.md "New art").
- New effects: `tools/vfx/elemental_mayhem` draws them and `../scripts/pack_builder.py` packs them into
  `assets/vfx/mayhem/directional/<name>.json` for `DirectionalPart`. See ART.md "New art".
- Elemental Mayhem (what each combo does, reactions, limits: [spells](../docs/elemental-mayhem.md)):
  `scripts/player/mayhem_wave.gd` (fronts, rings, blasts), `scripts/items/mayhem_field.gd` (ground
  pools, reactions, chain bursts),
  `scripts/vfx/mayhem_fx.gd` (sound, shake and accents), `scripts/objects/practice_dummy.gd`.
  Everything they spawn joins `mayhem_effect`, so clearing the arena removes it.
- Ground pools: `assets/vfx/mayhem/ground.png` holds five 16 px tiles (water, ice, mud, scorched earth,
  lava), cut to a ragged ellipse by `assets/vfx/shaders/mayhem_ground.gdshader`. No partial alpha: they
  grow and shrink. They draw at z -7 (rim) and -6 (surface), under boss telegraphs.
- Tests: `tools/spell_matrix_test.gd` (all 38 spells), `tools/spell_environment_test.gd` and
  `tools/arena_elements_test.gd`. `tools/mayhem_showcase.gd` is a demo.

### Bosses
- `CombatTrials` drops a boss into the middle of the arena and `BossBar` (`scenes/ui/boss_bar.gd`) slides up.
- **Gorrak the Goblin Chief** (`scenes/enemies/goblin_boss.tscn`, 72 HP).
  Club smash (red circle), charge (red lane; hitting a wall or statue dazes him, +1 damage taken),
  and from half health a leap slam (shadow hunts Kiana, 8 rocks fly out) plus two bats. Every attack
  shows a `BossTelegraph` on the floor first. Damage (half hearts): smash 3, charge 3, slam 4, rocks 2.
  Smash is white (phase 2 adds a follow-up with a random 0.45-0.85 s wind-up),
  charge and leap are red. The Sand Scorpion (56 HP): white snap
  (2), red sting (3) and an unblockable eruption.
- **Boar** (8 HP) paws when Kiana is in its row or column, then charges; hitting a wall dazes it. **Wolf** (4 HP)
  circles, and one wolf of a pack lunges at a time. **Sand Scarab** (4 HP): its shell turns blades until it is
  flipped. **Skarrak, the Sand Scorpion**: armour turns everything
  until it is flipped, which takes a kick that ends her punches while its stinger is stuck in the floor (for 1.7 s after the red
  tail strike). It lies there for 2.6 s. From half health it burrows. Test: `scorpion`.

### Fury monsters (remade from fury-survivors, MIT)
Eight enemies and four bosses, designed after the enemies of FouLu22/fury-survivors (credit in
`CREDITS.md`). New PixelLab art only (48 px canvas, bosses 80 px,
one shared 48-colour palette per character, no partial alpha), imported by
`tools/import_fury_enemies.py` to `assets/characters/enemies/fury/<name>/`. Every character has
`idle`, `move`, `windup`, `attack`, `hit`, `death` in S/E/N/W (west mirrored from east), built into
`<name>_frames.tres` by `tools/build_sprite_frames.gd`. Scenes come from `tools/gen_fury_scenes.py`.
- `FuryFoe` (`scripts/enemies/fury_foe.gd`, extends `Beast`): `_play(action)`, `begin_windup()`,
  hit and death clips. `EnemyBolt` (`scripts/enemies/enemy_bolt.gd`): enemy projectile, optional homing.
- Regular enemies (HP / damage in half hearts; red = dodge only):
  Harpy 2/2 (white wing flare 0.4 s, swoop), Slime Girl 6/2 (white rear-up,
  grab; leaves slowing goo, splits into 2 slimes), Cat Girl 6/2 (feints, two swipes 0.35 then 0.22 s),
  Ghost Girl 4/2 (untouchable while faded; red lock-on 0.6 s, rush, then solid 1.1 s), Fox Girl 8/2
  (homing foxfire, red pounce), Dusk Imp 6/2 (heart bolts, every third cast a fan of 3; blinks away
  after 2 hits), Bunny Girl 6/2 (two hops, red crouch 0.45 s, drop kick, then sits 0.8 s),
  Lamia 14/3 (slow; white bite, unblockable red tail sweep ring).
- Bosses (`FuryBoss`, `scripts/enemies/fury_boss.gd`: attack table, rage at `rage_at` with a roar,
  `tell`/`bolt_fan`/`bolt_ring`/`summon`/`dash`/`slams`/`blink` helpers, `BossTelegraph` on the floor):
  Kitsune Empress 64, Harpy Queen 64, Dryad Queen 80, Banshee Reaper 60.
- The Arena menu's Enemies tab runs them as encounters 7-18, one per monster. Test: `xvfb-run -a godot --path game --fixed-fps 60 --script res://tools/fury_test.gd -- 7 18`
  (checks all 24 clips, a wind-up before every hit, and that each trial can be cleared).

### Audio
- `Audio` autoload (`scripts/systems/audio.gd`). Gameplay calls `Audio.sfx(&"name")`
  (file `assets/audio/sfx/<name>.wav`; optional pitch, extra dB). Per-sound volume, random pitch and
  anti-stacking gap live in `Audio.MIX`. `Audio.jingle(&"name")` ducks the music while it plays.
- Music: `Audio.music(&"track")` cross-fades (`assets/audio/music/<track>.ogg`, looped).
  Areas: `main.gd` calls `Audio.enter_area(area)`. Track = the area's `music` export, else
  `Audio.AREA_MUSIC` by scene file name. Tracks: `shrine` (the arena), `boss` and `forest` (the fallback).
  Fights: `Audio.push_music(&"boss")` / `Audio.pop_music()`.
- Automatic cues: every Button ticks on focus and clicks on press (meta `silent` opts out);
  GameState signals play the heart, key, Glimmer (and `buy` when Glimmers are spent),
  heart container and fall sounds; a soft beep repeats on the last heart.
- Buses `Music` and `SFX` (`default_bus_layout.tres`), driven by the pause menu's volume sliders.
- Make or change sounds: `python3 tools/make_sfx.py [names]`, `python3 tools/make_music.py [tracks]`
  (numpy, scipy, ffmpeg). Everything is generated (CC0). Headless runs skip music.

### Item get (polish pass)
- `ItemGet` (`scripts/systems/item_get.gd`): `ItemGet.play(from, icon, text, {jingle, step_from, popup})` pauses the world,
  Kiana turns to the camera, the icon floats above her on a soft halo, the jingle plays,
  then a text box (or `popup`, e.g. the Piece of Heart card) names it. Closing it lowers the item and unlocks her.
  `await ig.finished`. `ItemGet.is_active()`; group `item_get` for tools. While it runs `Kiana.lock(false)` is ignored.
- Used by: Heart Containers (`Pickup`) and Pieces of Heart (`HeartPiece`, the card is the text box).
  Glimmers and recovery hearts on the ground skip it.
- Held icons: `ItemGet.icon_for(item_id)` (items.json icon; Big Keys use `assets/ui/item_get/big_key.png`), plus
  `assets/ui/item_get/` (small key, Heart Container, Piece of Heart: HUD art at 2x).
  Key and Heart Container cues are muted at the moment of pickup (`Audio.quiet_for`) so the jingle plays while she holds it.

### Physics layers
1 world · 2 player · 3 enemy · 4 player_attack · 5 enemy_attack · 6 pushable · 7 trigger.
TileSet collision for walls/water goes on layer 1.

### Areas (levels)
Root `Node2D` with `scripts/core/area.gd`; children: tile layers, `Entities` (Node2D,
**y_sort_enabled**, holds props/enemies; the player is added here), `Spawns` (Marker2D,
one named `start`).
Enemies (group `room_entity`) only run while their room is on screen and reset when you leave it.
Persistent state goes in `GameState.flags` (door and pickup `flag` exports).

## PixelLab assets generated before 2026-12-21 (a record of where art came from; PixelLab is no longer used)
| Asset | id |
|---|---|
| Slime object (+ bounce anim) | f6cf94b8-df4b-4e57-8679-1b78e2c77d3f |
| Bat object (+ flap anim) | 9c61d1fc-06c5-448e-bbe4-8d2f1b22c29d |
| Tileset dungeon sandstone floor / tall dark wall (pro, 25 tiles) | 4977a845-97eb-4fc0-82a2-c3b1870c2625 |
| Temple: sand scarab (+ walk), scorpion boss (+ walk, sting), flipped scorpion, mirror disc, sun crystal, hook post, big key door | 2e145d16…, 5adc9156…, 9e4a6cbe…, b8052ef6…, 0d255475…, f7dfe6ea…, 69e5dedd… |
| Bram's ram (pro quadruped) + `running-4-frames` group | 788f36d9…, e83df10c… |
| Fury harpy side view fix (pro rotate of the harpy's south view; east rotation + 6 east clips) | e6fadd8d… |
| Fury monsters (pro + Kiana style): harpy, slime girl, cat girl, ghost girl, fox girl, dusk imp, bunny girl, lamia | a5b5dd31…, f96adabf…, 6f04caed…, dafff7c8…, 81fd73d2…, 50f145ce…, df5633d3…, 6a395eea… |
| Fury bosses (80 px): Kitsune Empress, Harpy Queen, Dryad Queen, Banshee Reaper | d3b1e8b3…, daec9796…, 94caef83…, 55147208… |

## Credits
See `CREDITS.md`.
