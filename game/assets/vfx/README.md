# VFX

Everything visual that isn't a character or a tile. Code: `scripts/vfx/`.

## API (autoload `VFX`)
```gdscript
VFX.spawn(&"hit-spark", pos, facing.angle())     # one-shot, frees itself; returns the node
VFX.spawn_dir(&"spin-slash", pos, facing)         # mirrored when facing left so it never plays upside down
VFX.attach(&"stunned", enemy, Vector2(0, -40))    # follows the node; loops stay until you free them
VFX.duration(&"spin-slash")                        # seconds, e.g. to time a hitbox
VFX.flash(sprite)                                  # white hit flash (shader), restores the old material
VFX.shake(3.0, 0.2)                                # uses RoomCamera.shake() when present
VFX.hitstop(0.06)                                  # short freeze on big hits
VFX.afterimage(sprite)                             # dash trail ghost; call every ~0.03 s while dashing
```
## Effects
Sheets (`assets/vfx/pixelfx/<name>/`, pixelfx.io, MIT) play at 1x, except explosions at exactly 0.5x.
Tuning (speed, scale, light, z) lives in `VFX.TUNING`.

| Use | Effects |
|---|---|
| Scythe (Banshee Reaper) | `spin-slash` (drawn facing right) |
| Hits | `hit-spark`, `crit-hit`, `blunt-hit`, `parry`, `shield-block` |
| Death / spawn | `poof`, `smoke-bomb` |
| Explosions | `small-explosion`, `bomb-explosion`, `dirt-explosion` |
| Magic | `spell-charge` |
| Water | `splash` |
| Status | `stunned` |
| Pickups / UI | `heart-pickup`, `collect-burst`, `exclamation` |

Particle presets (our own 1x textures in `assets/vfx/particles/`), spawned the same way:
`dust` (dash/landing), `sparks`, `grass-cut`, `goo` (slime death), `water-drops`, `sparkle`, `heal-sparkle`,
and loops `embers`, `burn`, `poison-bubbles`.

Not used: pixelfx effects with a baked dummy body (blink, burning, poisoned, heal, shatter-death, soul-rise)
and the weather sheets (baked dark background).
