# Arena mode

Strive is a combat game in one place, the training ground, until the Lead Designer reopens the
world (2026-12-21). One setting in `game/project.godot` decides which game runs:

```
[kiana]
game_mode="arena"
```

| `game_mode` | What runs | Saves |
| --- | --- | --- |
| `arena` | Starts unarmed in the courtyard with all elements available. No title screen, travel, quests or dialogue. | `user://saves_arena` |
| `sandbox` | Title screen, Willowbrook and the arena, everything unlocked. | `user://saves_sandbox` |
| `full` | The original game: story, world, progression. | `user://saves` |

**To get the original game back, set `game_mode="full"`.** Nothing else has to change. For one run
only, set the environment variable `KIANA_MODE=full` instead. The three save folders never mix,
so original saves are where they were.

Code: `scripts/systems/game_mode.gd` reads the setting, `scripts/systems/arena_mode.gd` holds what
is different in the arena, `scripts/core/boot.gd` picks the first scene. [Visual Rebirth](visual-rebirth.md) supplies the mage, the Moonwell arena and the HUD in
Arena mode only. Existing world and character assets remain available.

## Playing

See [The Conjured Arsenal](conjured-arsenal.md) for all weapon controls, switching and tests.

| | Keyboard | Gamepad | Touch |
| --- | --- | --- | --- |
| Arena menu | M | Back / Select | Arena |
| Restart the encounter | R | Pause menu | Pause menu |
| Change menu tab | Page Up / Page Down | LB / RB | tap the tab |
| Change a value | Left / Right | Left / Right | tap the row |

The common hit effects load while the screen is still black (`ArenaMode.warm_up`), so the first hit does not
stutter. Boss-sized explosions still load when they first appear.

The signs by the gate open the Arena menu and the controls. Death, restart and loading all lead back to
the arena. The encounter comes back with them: a set encounter from its first wave, or everything you spawned since
the floor was last empty. Tool settings stay too. After "Remove all enemies" a
restart gives an empty arena. The game never saves by itself here: Save in the pause menu keeps
maximum hearts. Every new run starts unarmed.

## The Arena menu

- **Character** offers healing, invincibility, conjuration, damage multipliers, heart capacity, target profiles and status setup.
- **Enemies**: one enemy or groups of 1, 5, 10 or 20, a mixed group, dummies, the set encounters
  and bosses (one at a time), restart, remove all, freeze AI, infinite enemy health.
- **Magic** opens Combat Lab, all 38 combos, combat metrics, cooldowns, spell queue, sigils and lighting.
- **Animation**: Animation Inspector, live attacks step by step, game speed.
- **Diagnostics**: FPS and frame timing, enemy and effect counts, damage numbers, damage per second,
  hitboxes and hurtboxes, collision, camera shake.

The damage settings scale results. They never change the combat tables, and 100% is the real game.

**Animation Inspector.** Pick Kiana or any enemy, a clip and a direction, or all eight at once. Step
frame by frame, slow it down, zoom, and choose a second clip under "Then" to see the transition. The guide
marks the feet and both hand sockets. The Layer selector includes onion skin and idle reference views. A `~` after a direction means it has no art of its own and
borrows the nearest one.

**Pose Comparison** (Combat Lab) puts one of Kiana's poses beside her idle, and "Inspect live
actions" shows her clip, facing and weapon during a real fight. See [animation-polish.md](animation-polish.md).

## Martial arts

The Lead Designer's plan (2026-12-24): martial arts and magic combos replace the weapons, one approved step at a time.
**Step 1, the first playable test, is in, in its second version.** The weapons still work and are still the default.

- Switch in the Arena menu: Character, "Fighting style". The choice is kept. `kiana/arena_style` in
  `game/project.godot` is what a new player gets, and the environment variable `KIANA_STYLE=martial` or `weapons`
  decides for one run, until the menu is used.
- Later steps: 2 the other moves, a perfect dodge and an open-hand deflect; 3 all five elements on her fists and feet;
  4 enemies and feel; 5 delete the weapons.

| | Keyboard | Gamepad | Touch |
| --- | --- | --- | --- |
| Punch | J or Z | A | Attack |
| Kick | L or Q | X | K |
| Fire on her fists | hold Space, tap L then H | hold RT, tap B then LT | M, Fire, Imbue |

| Blow | Lasts | Hits on | Next blow from | Damage | Reach |
| --- | --- | --- | --- | --- | --- |
| Jab | 28 ticks | 7 to 10 | 15 | 1 | 66 with the lunge |
| Cross, after a jab | 32 | 9 to 12 | 18 | 2 | 72 |
| Spinning heel kick | 48 | 19 to 23 | 35 | 3, or 5 after punches | 86, everyone in front |

She can dodge out of any blow, and a punch pressed during the dodge comes out of it as a cross. With a direction held
she strikes that way; with none she turns to an enemy near her. She lunges at it, follows it if it moves,
and stops where fist or foot meets it. Two more presses are remembered during a blow, so punch, punch, kick can be tapped fast.
Fire adds Burn. The other elements cannot go on her fists yet, but every spell can be cast.

What a hit does, after the Lead Designer's first playtest ("no noticeable impact or hitstun"):

- The enemy is held in a drawn struck pose until the next blow can land, and a kick throws it through the air.
- The picture freezes for 0.07, 0.1 and 0.16 seconds (jab, cross, kick), longer when an enemy falls and longest for the last one.
  The white flash fades during the freeze, so the struck pose shows. Each blow has its own sound.
- A boar that is attacking shrugs off a jab, but not the cross after it, nor a kick. Bosses need a whole combo
  before they flinch. A scarab's shell stops both punches, and the kick that ends a combo turns it over.
- She walks at 85 % of the old pace with a longer stride. Her run is unchanged.

Code: `scripts/player/martial_arts.gd` (blows, timing, reach), `scripts/player/fist_flame.gd` (trails, flashes and
flames, drawn live), `scripts/enemies/reel.gd` (held, thrown and falling enemies). Pictures: `assets/rebirth/fighter/`, with `joints.json` for where her fists and feet are in every
picture. They come from `python3 draw.py` in `tools/vfx/elemental_mayhem/source/characters/fighter/`; the poses are in
its `clips.py`. The enemies' struck poses are `*_hit_*` in `assets/rebirth/beasts/`, drawn by `slime_motion.py`, `wolf_motion.py`,
`boar_motion.py` and `critter_motion.py` one folder up. Test: `martial_arts`.

## What is preserved and off

Everything below is still in the project, unloaded and tested with
`python3 game/tools/qa/run_suites.py --scope full`:
Willowbrook and its interiors, Sunleaf Woods, the desert, Mossroot Shrine, the temple and other dungeons,
quests, dialogue, NPCs, shops, the world map, day and night, weather, secrets, heart pieces, glimmer drops and
story progression, plus the title screen and the file picker.

## Building

`game/export_presets.cfg` has Web, Web Embed, Windows and Linux. With the export templates installed:
`godot --headless --path game --export-release Windows ../export/windows/Strive.exe`. The build
starts in the mode the setting says. It still contains the world's files.

## Testing

`bash scripts/check.sh` follows the setting. Arena coverage includes `conjured_arsenal`, `conjured_flow` (dodging out of a swing, thrusts, remembered presses and aim help with real keys), `arena_elements`, `spell_matrix`, `spell_environment`, `fury`, `arena_mode` (start, no way out, menus, encounters, death, restarts and saves),
`arena_controls` (every control on keyboard, gamepad and touch), `martial_arts` (her fists and feet, with real keys and pad), `animation_inspector`,
`arena_visual_swap`, and `arena_perf` (1, 5, 10 and 20 enemies).
World suites are listed as skipped.
Only run `--scope full` when the designer opens testing outside the Arena. That scope includes the original mode restoration, equipment and world checks.

Changing the look: [arena-visual-swap.md](arena-visual-swap.md).
