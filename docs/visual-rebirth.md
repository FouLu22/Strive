# Visual Rebirth · Arena art direction

Version C is the Arena reference. Only the unnamed female elemental mage is
playable here. Open `game/project.godot` with Godot 4.8 and play the main scene.
Use **M** or **Back** for the Arena menu, **R** to replay the encounter. Select
**Animation → Animation Inspector** to step, slow down, compare transitions
or view all eight directions. Use **Magic → Spell Laboratory** for infusions.

## Acceptance at gameplay size

Compare every proposed asset beside the actual mage in the courtyard at
960×540. Inspect idle and moving silhouettes against the light paving, shaded
edges and a fully layered spell. Keep the dark ink outline, warm metal edges,
violet shadows and limited highlight clusters. Match the silhouette at normal
speed before reviewing individual pixels. Keep her high navy ponytail,
copper fringe, violet eyes, red scarf, gold sun clasp, indigo coat, leather boots
and gauntlets readable. Never bake a weapon into her idle or movement art.

## How the pieces fit

- The camera and UI render at two pixels per gameplay unit. The 480×270 world
  coordinate system, room bounds, physics and hit windows stay intact. Touch
  targets use viewport coordinates. Their parent scales independently.
- Player cells are 128×128, roughly 92 pixels tall, with feet at (64, 108).
  Columns are exposures. Rows run E, SE, S, SW, W, NW, N, NE. Use binary
  alpha, nearest sampling and up to 128 colours per page.
- The same frames at full detail (512×512 cells, 368 pixels tall) are in
  `game/assets/rebirth/hero_full/`, stored as palette numbers and drawn by
  `hero_full.gd` at the same size. The 128 px sheets stay the reference for frames,
  hands and timing. Set `KIANA_HERO_FULL=0` to compare without them.
- To save video memory, her frames hold a tiny stand-in and her material brings the
  picture. A conjured weapon's pages load one per frame once it is conjured, and those of
  the last two weapons stay loaded. To read one of her 128 px sheets in code,
  use `HERO_FULL.sheet(action)`, not the frame's texture.
- The original player script and scene remain the simulation owner. In Arena
  mode `arena_hero.gd` reads timing from the existing libraries, constructs
  the new private atlas clips and equips `arena_gear.gd`. Bow infusion reuses
  draw frames. Per-frame hand sockets position steel, shield and bow in
  gameplay and both preview tools. The original effect sheets, damage geometry
  and projectile collision lines remain independent of the visible gear.
- The mage is drawn from the Lead Designer's eight-direction character sheet.
  `characters/mage/` holds the eight drawings and one rig that poses each of
  them at four times game size: legs and arms with real joints, coat, scarf and
  hair that follow. Frames are reduced four to one onto one palette. Every clip
  in `assets/rebirth/hero` comes from it, so no older art is mixed in. Bow
  infusion reuses draw frames and shield gameplay keeps its cardinal guard rule.
- Walking and running frames follow the ground she covers. One drawn cycle is
  36 units walking and 48 running (`conjured_arsenal.gd`). Change those numbers
  together with `STRIDE` and the run's `GZ` track in `characters/mage/clips.py`. The planted foot must
  travel back as fast as the ground. Each has its own start and stop (`start`, `run_start`, `stop`, `run_stop`).
- Her whole body takes part in every action. In a pose, `bow` tips her torso, `sway` moves her weight,
  `stream` trails her hair and scarf and `look` turns her head against the tip. A strike without its own
  `bow` track takes one from its `lean`. `twist` draws her from the neighbouring view for a wind-up or
  follow-through, except where `FLIPS` says her scarf would change sides.
- The wolf's run and lunge are posed by `characters/wolf_motion.py` from its own standing drawing. Run
  it with `install` after `beasts.py`. `HOLDS` in `arena_beasts.gd` says how long each lunge drawing stays up,
  and `SETTLE` the three drawings after the landing, while the wolf recovers.
- The slime's jelly (`characters/slime_motion.py`) and the boar's pawing, tusk toss and daze (`characters/boar_motion.py`)
  are bent from their own standing drawings in the same way. Their frames sit on the same page as `/jelly/` and `/added/` slots,
  whose fifth number says how long a frame stays. The clips last as long as the timers in `slime.gd` and `boar.gd`.
- Look at new poses with `python characters/mage/sheet.py <folder> all <clip>` before exporting them. After a pose changes
  run `render.py` and then `full.py` with the same clip names, and never give `full.py` a clip where she holds a weapon.
- The bat and the scarab (`characters/critter_motion.py`) are cut at their joints; `install` writes their whole pages.
- When she turns round, `_turn_through` in `conjured_arsenal.gd` shows her in the directions in between for two ticks.
  Only the drawing turns late; she already moves and aims the new way.
- Seen from the side she reaches with the far arm and swings the near one back, except in clips that turn her.
- Gathering an element (`LIFT`, `CALL` in `clips.py`) and summoning a weapon move her whole body. A summon keeps
  playing while she stands after the weapon switch is over; the switch itself takes as long as before.
- Her dash is a phase. `characters/mage/phase.py` breaks the posed frames into slices of light
  and draws frames 4 to 9 as light only. The clip has one frame per game tick, and `dash_end` lets her
  rise from the slide when no direction is held. `DODGE` in `clips.py` holds the whole movement, and
  `tipped` in `poser.py` leans her upper body as one piece so that no limb comes apart from it. `spells/phase_dash.py` draws the ribbon that stays where
  she started, in 16 headings because an analog stick dashes between the eight. `STEPS` in
  `phase.py` and `PHASE_LIGHT` in `kiana.gd` belong together.
- The arena is the Moonwell, drawn completely by code (`arenas/moonwell.py` in the builder, rules in
  `GUIDE_ENVIRONMENT.md` there). `moonwell.gd` lights it while you play: sun and shade, water, wind, lanterns,
  and spells that colour the floor. It only draws. The original ground layer supplies collision and navigation.
- The first courtyard is kept. Set `KIANA_ARENA=courtyard`, or `kiana/arena="courtyard"` in `project.godot`, to
  play in it. It uses separate paving, compass, borders, architecture, animated
  fire, foliage, posts, signs and shadows. The original ground layer supplies
  collision and navigation. Enemy sprites retain their authored poses and
  colours, with an Arena-only edge reconstruction shader at 2×. This is a
  density adaptation. Individual enemies have not been redrawn from scratch.
- The existing five tool tabs remain available. Arena badges, equipment icons,
  hearts, cooldown readouts and diagnostics share the scaled layout.

## Rebuild visual assets

With Pillow, numpy, scipy and zstandard installed, from `game/tools/vfx/elemental_mayhem/source` run

```sh
python characters/mage/render.py            # every mage clip and hand socket, about ten minutes
python characters/mage/render.py walk run   # only some clips
python characters/mage/full.py              # the same clips at full detail, after render.py (clip names work too)
python arenas/moonwell.py                   # the Moonwell
python courtyard.py courtyard_master.png ../../../../assets/rebirth/courtyard
```

The editable sources are `characters/mage/views/`, `characters/mage/palette.png`
and `courtyard_master.png`. They stay in the builder outside exports. The
previous mage can be drawn again with `python characters/rebirth.py`, which
overwrites the same sheets. Reimport
the game and check the new sheets, sockets and all eight views together.
The repository builder includes the character tools added by PR 44.

## Verification and limits

The Windows runs covered all 30 suites selected by the Arena scope across
split runs and reruns. This includes the runner's legacy compatibility modes.
The live QA route stayed in the Arena. Automated checks covered 38 spell
recipes, 304 directional sword cases and 304 directional bow cases. Art lint
passed 66 PNGs. The 35 mage sheets contain 1,856 nonempty cells. The inspector
checked 1,008 hero and enemy clip directions. Visual review sampled poses.
No physical controller or mobile device was tested.

A replay initially diverged because audio pitch consumed gameplay randomness.
Pitch now has an independent generator. The 480-tick replay and texture swap
passed. Controls passed after separating touch layout from the HUD scale.
An early headless memory run grew by 4.4 MiB. Isolated and rendered repeat
runs passed. The rendered 20-enemy workload averaged 6.26 ms per frame,
with 0.1 MiB growth after five additional waves and no residual projectiles.

Both hardware Web builds passed. Software Web missed the 50 FPS check
at 46–48 FPS. The north guard is largely behind the ponytail, the south
charge blade is strongly foreshortened and the bowstring can cross the face.
Prioritize a hand-authored guard and bow draw pass before adding weapons.

## Restore the original game

Set `game_mode="full"` under `[kiana]` in `game/project.godot` and restart
the project. Set it back to `"arena"` to resume the prototype. An environment
override `KIANA_MODE` wins over this setting. Arena saves use
`user://saves_arena`, separate from `user://saves` and `user://saves_sandbox`.
A packaged snapshot keeps the mode from export time. Launch it with
`KIANA_MODE=full` for a single original-mode run.
