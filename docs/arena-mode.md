# Arena mode

Strive is a combat game in one place, the arena. The Lead Designer made it the only one on 2026-12-21
and had the original world removed on 2026-12-25 ([DECISIONS.md](../DECISIONS.md)). The last version with
the world, its quests and the combat sandbox is commit `31c6e6b` in the git history.

She starts unarmed with all elements available. Arena saves are in `user://saves_arena`. Saves of the
original game (`user://saves`) and the sandbox (`user://saves_sandbox`) are left alone on disk, but nothing
reads them any more.

Code: `scripts/systems/arena_mode.gd` holds the arena's rules and `scripts/core/boot.gd` starts it.
Shared code still asks `GameMode.is_arena()`, which is always true.
[Visual Rebirth](visual-rebirth.md) supplies the mage, the Moonwell arena and the HUD.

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
**Step 1, the first playable test, is in.** The weapons still work and are still the default.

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
| Jab | 20 ticks | 5 to 8 | 10 | 1 | 33 |
| Cross, after a jab | 24 | 6 to 9 | 13 | 2 | 35 |
| Spinning heel kick | 38 | 14 to 18 | 29 | 3, or 5 after punches | 39, everyone in front |

She can dodge out of any blow, and a punch pressed during the dodge comes out of it as a cross. With a direction held
she strikes that way; with none she turns to the nearest enemy at arm's length. She never steps inside an enemy.
Fire adds Burn. The other elements cannot go on her fists yet, but every spell can be cast.

Code: `scripts/player/martial_arts.gd` (blows, timing, reach), `scripts/player/fist_flame.gd` (trails, flashes and
flames, drawn live). Pictures: `assets/rebirth/fighter/`, with `joints.json` for where her fists and feet are in every
picture. They come from `python3 draw.py` in `tools/vfx/elemental_mayhem/source/characters/fighter/`; the poses are in
its `clips.py`. Test: `martial_arts`.

## Building

`game/export_presets.cfg` has Web, Web Embed, Windows and Linux. With the export templates installed:
`godot --headless --path game --export-release Windows ../export/windows/Strive.exe`.

## Testing

`bash scripts/check.sh` runs every suite. They cover `conjured_arsenal`, `conjured_flow` (dodging out of a swing, thrusts, remembered presses and aim help with real keys), `arena_elements`, `spell_matrix`, `spell_environment`, `fury`, `arena_mode` (start, no way out, menus, encounters, death, restarts and saves),
`arena_controls` (every control on keyboard, gamepad and touch), `martial_arts` (her fists and feet, with real keys and pad), `animation_inspector`,
`arena_visual_swap`, and `arena_perf` (1, 5, 10 and 20 enemies).
`save` checks the save files themselves: damaged, old and newer ones.

Changing the look: [arena-visual-swap.md](arena-visual-swap.md).
