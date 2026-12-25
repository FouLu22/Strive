# Visual Rebirth · Arena art direction

One Kiana is playable: white hair in a high ponytail with a red streak, a white shrine blouse with red cuffs,
a gold sash and wide red trousers. The Lead Designer chose this look and kept it as it is
(2026-12-25). Open `game/project.godot` with Godot 4.8 and play the main scene.
Use **M** or **Back** for the Arena menu, **R** to replay the encounter. Select
**Animation → Animation Inspector** to step, slow down, compare transitions
or view all eight directions. Use **Magic → Combat Lab** for spells and blows.

## Acceptance at gameplay size

Compare every proposed asset beside Kiana in the arena at
960×540. Inspect idle and moving silhouettes against the light paving, shaded
edges and a fully layered spell. Keep the dark ink outline, warm metal edges,
violet shadows and limited highlight clusters. Match the silhouette at normal
speed before reviewing individual pixels. Her hands are always empty: never draw a weapon
into her art.

## How the pieces fit

- The camera and UI render at two pixels per gameplay unit. The 480×270 world
  coordinate system, room bounds, physics and hit windows stay intact. Touch
  targets use viewport coordinates. Their parent scales independently.
- Her sheets are in `game/assets/rebirth/fighter/`, one per action. Rows run E, SE, S, SW, W, NW, N, NE and columns
  are pictures. Cells are square, 128 pixels or more, and her feet are always 44 pixels under the middle. Two
  sheet pixels are one world unit. Use binary alpha and nearest sampling. `arena_hero.gd` cuts the sheets.
- `characters/fighter/` in the builder poses a small 3D figure, draws it as pixels and puts one of her eight
  hand-drawn heads on it. `draw.py` writes the sheets and `joints.json`, which says where her fists and feet are.
- Walking and running pictures follow the ground she covers (`WALK_LENGTH` and `RUN_LENGTH` in `martial_arts.gd`). The planted
  foot must travel back as fast as the ground. Each has its own start and stop (`start`, `run_start`, `stop`, `run_stop`).
- When she turns round, `_turn_through` in `martial_arts.gd` shows her in the directions in between for two ticks.
  Only the drawing turns late; she already moves and aims the new way.
- Her dash is a phase. `characters/fighter/engine/phase.py` breaks the posed pictures into slices of light
  and draws some as light only. The clip has one picture per game tick, and `dash_end` lets her
  rise from the slide when no direction is held. `spells/phase_dash.py` draws the ribbon that stays where
  she started, in 16 headings because an analog stick dashes between the eight. `STEPS` in
  `phase.py` and `PHASE_LIGHT` in `kiana.gd` belong together.
- The wolf's run and lunge are posed by `characters/wolf_motion.py` from its own standing drawing. Run
  it with `install` after `beasts.py`. `HOLDS` in `arena_beasts.gd` says how long each lunge drawing stays up,
  and `SETTLE` the three drawings after the landing, while the wolf recovers.
- The slime's jelly (`characters/slime_motion.py`) and the boar's pawing, tusk toss and daze (`characters/boar_motion.py`)
  are bent from their own standing drawings in the same way. Their frames sit on the same page as `/jelly/` and `/added/` slots,
  whose fifth number says how long a frame stays. The clips last as long as the timers in `slime.gd` and `boar.gd`.
- The bat and the scarab (`characters/critter_motion.py`) are cut at their joints; `install` writes their whole pages.
- The arena is the Moonwell, drawn completely by code (`arenas/moonwell.py` in the builder, rules in
  `GUIDE_ENVIRONMENT.md` there). `moonwell.gd` lights it while you play: sun and shade, water, wind, lanterns,
  and spells that colour the floor. It only draws. The original ground layer supplies collision and navigation.
- The first courtyard is kept. Set `KIANA_ARENA=courtyard`, or `kiana/arena="courtyard"` in `project.godot`, to
  play in it. It uses separate paving, compass, borders, architecture, animated
  fire, foliage, posts, signs and shadows. The original ground layer supplies
  collision and navigation. Enemy sprites retain their authored poses and
  colours, with an Arena-only edge reconstruction shader at 2×. This is a
  density adaptation. Individual enemies have not been redrawn from scratch.
- The five tool tabs, badges, hearts, cooldown readouts and diagnostics share the scaled layout.

## Rebuild visual assets

With Pillow, numpy, scipy, numba and zstandard installed, from `game/tools/vfx/elemental_mayhem/source` run

```sh
python characters/fighter/draw.py           # every clip of hers and joints.json, about three minutes
python characters/fighter/draw.py walk run  # only some clips
python lib/poses.py                         # her figure in the builder's previews, after a change of look
python arenas/moonwell.py                   # the Moonwell
python courtyard.py courtyard_master.png ../../../../assets/rebirth/courtyard
```

The editable sources are `characters/fighter/clips.py` (poses), its `engine/` and `art/` (body, clothes and the eight heads)
and `courtyard_master.png`. Reimport the game and check the new sheets and all eight views together.
