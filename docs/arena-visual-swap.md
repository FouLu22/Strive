# Changing how the arena looks

Where each visual lives, and what combat reads from it. `arena_visual_swap_test.gd` proves the
first four rows: it paints the tiles, Kiana, enemies and props one flat colour and the same fight plays out
tick for tick. The art rule in [game/ART.md](../game/ART.md) still applies.

| Visual | Files (under `game/`) | Safe to change | Combat depends on |
| --- | --- | --- | --- |
| Arena scenery | `assets/rebirth/moonwell/`, drawn by `arenas/moonwell.py` in the builder; lamps and spell light in `scripts/systems/moonwell.gd` | all, as long as nothing solid seems to stand on the floor | Nothing. The tiles below keep the walls. |
| Arena tiles | `assets/tiles/arena_blocks.tres` (hidden in the game, sheet from `tools/make_arena_blocks.py`) | the whole sheet, same layout | The TileSet's collision shapes and 16 px grid. New tiles need the same solid cells. |
| Kiana | `assets/rebirth/fighter/`, drawn by `characters/fighter/draw.py` in the builder | every frame, same names and count | Clip names, the number of pictures and the feet line. Timing and reach come from `martial_arts.gd` and `kiana.gd`. |
| Enemies | `Sprite` in `scenes/enemies/*.tscn` and its frames | every frame, same clip names | Clip names. Body, hurtbox and contact shapes are separate nodes. |
| Props | the signs, dummies and gate in the arena scene | all | Their own collision shapes. |
| Fire on her fists | `scripts/player/fist_flame.gd` | all | Nothing. It follows `joints.json`, which `draw.py` writes. |
| Spells | `assets/vfx/mayhem/` and the directional atlases | colour and detail inside the same silhouette | **The drawn pixels are the damage area.** A bigger flame hits further. Run `spell_matrix` and `directional_assets`. |
| Combat HUD | `scenes/ui/hud.gd`, `scenes/ui/theme/` | all | Nothing. |
| Light | `scripts/systems/moonwell.gd` (spell parts light the floor) | all | Nothing. |

Enemy placement and encounters are data in `scripts/objects/combat_trials.gd` (`TRIALS`, `PRACTICE`,
`floor_rect`). A larger or smaller arena needs `floor_rect` to match.

Steps: change the art, open the arena, look at it at native size, step through the clips in the
Animation Inspector, then run `bash scripts/check.sh`.
