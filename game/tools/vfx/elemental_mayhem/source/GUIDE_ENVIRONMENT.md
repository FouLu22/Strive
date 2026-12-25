# Drawing an arena from code

What modern pixel art games do well, turned into rules, and how `lib/stage.py` follows them.
`arenas/moonwell.py` is the worked example. "By eye" marks what was seen on official Steam screenshots
(Alabaster Dawn, Sea of Stars, Eastward, Unsighted, Children of Morta, December 2026), not measured.

## Rules

| Rule | Why, and where it comes from |
| --- | --- |
| The floor is mid to dark. The mage, enemies and spells are the brightest things on it. | By eye in all five games. League of Legends keeps the top of value and saturation for effects ([effect tips](https://www.vfxapprentice.com/blog/10-league-of-legends-vfx-design-tips)). Fire on pale sand disappears. |
| Two or three hue families for a whole scene, plus one accent. | By eye. The Moonwell is violet stone, turquoise water, pink blossom, and gold as accent. |
| Shade is blue or violet and light is warm. A ramp turns about 20 degrees per step and is most saturated in the middle. | [SLYNYRD, Pixelblog 1](https://www.slynyrd.com/blog/2018/1/10/pixelblog-1-color-palettes). See `RAMPS`. |
| Calm centre, dense border. Detail on the floor is one step of the ramp, never black lines. | By eye. A floor with dark joints reads as a brick wall and hides wind-ups. |
| Show height: the top of a wall is brighter than its side, and things throw shadows down and to the right. | [SLYNYRD, Pixelblog 45](https://www.slynyrd.com/blog/2023/7/21/pixelblog-45-bricks-walls-doors-and-more). |
| A crown or bush is a group of balls. Each ball is lit as a whole, then leaves are stamped on it from back to front. | [SLYNYRD, Pixelblog 44](https://www.slynyrd.com/blog/2023/5/22/pixelblog-44-top-down-trees). See `foliage`. |
| Water has depth bands, a bed you can see, stones at the rim and foam that breathes. | By eye in Alabaster Dawn and Sea of Stars. |
| Paint without light. Light, wind and water are added while playing, from maps beside the painting. | Sea of Stars makes assets for [its dynamic lighting](https://mobilesyrup.com/2023/09/11/sea-of-stars-level-design-sabotage-studio-thierry-boulanger-interview/). Eastward paints [bump maps by hand](https://www.gamedeveloper.com/art/eastward-s-creators-share-insights-on-making-pixel-art-adventures). Graveyard Keeper bends plants [row by row](https://www.gamedeveloper.com/programming/graveyard-keeper-how-the-graphics-effects-are-made). |
| Light changes in visible steps and the finished picture has the art's own pixel size. | Smooth light over pixel art looks pasted on. |
| Spells light the ground they stand on, and their colour replaces daylight there. | By eye: the sun ball in Sea of Stars. Adding orange to violet stone gives pink, so the shader takes daylight away first. |
| Something always drifts through the air, and it never looks like a projectile. | Alabaster Dawn's [particles](https://www.radicalfishgames.com/?p=7294). |

## The layers

`Stage.save` writes the first four maps of 960x540, two pixels per game unit:

| File | Holds |
| --- | --- |
| `painting.png` | the colours, without light |
| `relief.png` | which way each pixel faces, in 8 steps |
| `masks.png` | red: water depth. Green: how far wind moves it. Blue: glow (full: a light of its own, two thirds: a channel that takes the colour of the last spell) |
| `light.png` | red: sun or shade. Green: falling water. Blue: height above the floor |
| `lamplight.png` | written by the arena's own script. Light of lamps that never move: red for flames, green for moonstones |

`save(folder, alpha=True)` writes a layer with holes, for what hangs in front of the mage. Pixels are opaque or
empty, and a file has at most 128 colours (`game/tools/qa/art_lint.py`).

In the game `game/scripts/systems/moonwell.gd` feeds lamps, spells and shadows to `stage.gdshader`, which draws one
picture of 960x540 thirty times a second. Only the mage and spells are moving lights (eight at most), because each one costs time
on every pixel. A computer that cannot keep up gets fewer pictures of the scenery, never a slower fight: compare `arena_perf` and
`spell_matrix` with `KIANA_ARENA=courtyard`. `KIANA_SCENERY=full` keeps everything on, for films. `PointLight2D` is not used: adding one stalls the web
version.

## Props: carve them

`Stage` paints large areas: water, floor, cliffs, leaves. Anything a player looks at closely is a `Carving`
(`lib/carve.py`), because flat shapes with a few tones look cheap beside the mage. `arenas/props.py` holds every prop
of the Moonwell; the target dummy is the example to copy.

- Build the thing from the solids it is made of (`ball`, `rod`, `log`, `turned`, `shape`), six times finer than the
  picture. The light, cast shadows and dark lines follow from the form; never paint them.
- Give every material its own surface: weave, grain, folds, bark, pits. About half of the detail should survive the
  shrinking. If a prop looks noisy, make the surface calmer, not the shape simpler.
- Something about it is worn or crooked: a patch, a chip, a bent feather, moss at the foot. Two props of the same kind
  differ through `seed`.
- `touches` sets single pixels at the end: eyes, a glint, a rivet.
- A prop that stands on its own is saved with `picture`. Scenery goes into the painting with `stand`, one step darker,
  because the game adds sun and lamps to it.
- Compare it with the mage at game size and enlarged. The stone and gold of a prop stay duller than a spell.

## Draw another arena

1. Copy `arenas/moonwell.py`. Draw from the back to the front: bed, cliffs, floor, props, plants, and `pool` last,
   because depth is measured from whatever stands in the water.
2. Keep `FLOOR`: it is where the collision of `training_ground.tscn` ends. Nothing that looks solid may stand on the floor.
3. Run it and look at the painting at full size. In `source/`: `python arenas/moonwell.py /tmp/look`.
4. Write it into `game/assets/rebirth/<name>/`, copy `moonwell.gd` for its lamps and shafts of light, and add the name to `look()` in
   `game/scripts/systems/arena_mode.gd`.
5. Play it with all five elements, then read it in grey: the mage and every wind-up must stand out in sun and in shade.
