# VFX

Everything visual that isn't a character or a tile. Code: `scripts/vfx/`.

## API (autoload `VFX`)
```gdscript
VFX.spawn(&"hit-spark", pos, away.angle())        # one-shot, frees itself; returns the node
VFX.spawn_dir(&"spin-slash", pos, facing)         # same, takes a vector
VFX.accent(&"splash", pos)                        # decoration: left out (null) when the arena is crowded
VFX.attach(&"stunned", enemy, Vector2(0, -40))    # follows the node; loops stay until you free them
VFX.flash(sprite)                                  # white hit flash (shader), restores the old material
VFX.shake(3.0, 0.2)                                # uses RoomCamera.shake() when present
VFX.hitstop(0.06)                                  # short freeze on big hits
VFX.afterimage(sprite)                             # dash trail ghost; call every ~0.03 s while dashing
```
## Effects
Every drawn effect is a part made with the Elemental Mayhem builder. The ones below come from
`tools/vfx/elemental_mayhem/source/spells/combat.py` and are packed into
`mayhem/directional/combat.json`; `VFX.PARTS` maps the names to the parts. They play at 1x in eight
drawn directions, so don't scale, turn, tint or speed up what `spawn` returns.

| Use | Effects |
|---|---|
| Hits | `hit-spark`, `crit-hit`, `tick` (a spell brushes one more foe), `blunt-hit`, `parry`, `shield-block`, `zap-hit` |
| Death / vanish | `poof`, `smoke-bomb` |
| Heavy landings | `dirt-explosion`, `dirt-scuff`, `small-explosion` (the spells' own combustion) |
| Spell accents | `fire-ring`, `frost-nova`, `splash`, and `charge_<element><1-3>` when an element joins the queue |
| Splinters of a spell | `boulder`, `ember-boulder`, `ice-lance` (loops, the game moves them) |
| Enemies | `spin-slash` (the reaper's scythe), `foxfire`, `feather`, `thorn`, `heart-bolt` |
| Status and marks | `stunned`, `burning` (loops), `exclamation` |
| Hearts and pickups | `heart-pickup` (loop), `heal`, `collect-burst` |

To change one, edit its function in `combat.py`, then in `source/` run `python export.py combat reaction`
and from the repo root `python scripts/pack_builder.py reactions/combat --replace`.

The old sword's hit shapes are sheets in `assets/vfx/kiana/`, made by `tools/make_kiana_vfx.py`: active
frames are alpha 255, leftover sparkles alpha < 128, so opaque pixels = hit area.

Particle presets (our own 1x textures in `assets/vfx/particles/`), spawned the same way:
`dust` (dash/landing), `sparks`, `grass-cut`, `goo` (slime death), `water-drops`, `sparkle`, `heal-sparkle`,
and loops `embers`, `burn`, `poison-bubbles`.
