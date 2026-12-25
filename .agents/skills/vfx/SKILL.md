---
name: vfx
description: "Make or change any visual effect or effect animation (spells, hits, auras, status effects, explosions, trails) with the Lead Designer's Elemental Mayhem builder, so it matches the existing magic."
---

Goal: every new effect looks like it came from the same hand as the 38 spells. Draw it with the
builder in `game/tools/vfx/elemental_mayhem`, never with PixelLab or pixelfx. Kiana,
enemies, tiles, props and UI are not effects: use the pixel-art skill for those.

1. **Set up** (once per machine): make a Python 3.12+ virtual environment outside the repository and
   install the builder's `requirements.txt` in it.
2. **Reuse first**: `python build.py` lists the 38 spells and 14 reactions. If one fits, play or
   adjust it.
3. **Read the rules**: `source/GUIDE_DIRECTIONAL.md`, plus `GUIDE_AREA.md` for areas and reactions or
   `GUIDE_WEAPONS.md` for sword and bow. They hold what the Lead Designer sent back before.
4. **Draw**: copy the closest script in `source/spells/` (the README says which) and take colours and
   materials from `source/lib/` (`mats.py`, `fire8.py`, `sim.py`, `arc.py`). Scripts share code: before
   you edit an existing one or `lib/`, grep who imports it, because every spell that does changes too.
5. **Look**: `look.py` (run it in `source/`) for single frames, then `python build.py <name>`. Read the contact sheet at 1x
   and enlarged, in every direction, over all frames. The export must print no `!!` line. Rework it
   until it sits beside its nearest approved spell.
6. **Into the game**: `python scripts/pack_builder.py reactions/<name>` from the repository root
   (`--replace` to overwrite a shipped catalog; all its parts must be drawn first), then play it with
   `DirectionalPart` at scale 1, never rotated, flipped or tinted. `integration_notes.md` explains
   origins, layers and phases.
7. **Check** with the verify skill, and show the Lead Designer the GIF or a capture next to Kiana.

## Quality bar (learned on Eclipse and Ki Blast)

`source/spells/ki_blast.py` is the reference for a charged beam: charge, release, looping beam, impact.

**Staging**
- Tell it in beats: gather, press small (one or two frames before the release), release, hold, impact,
  aftermath. Give each beat its own silhouette, and let the ground react: cracks, a furrow, stones, dust.
- One dominant hue ramp (dark blue edge to white heart), one small accent (gold ribbons), and the
  floor's own violet for stone and dust. No brown rubble and no black holes on the Moonwell floor.
- White covers only the inner third of a beam. If it reads as a white tube, lower the heat and let
  darker streaks run through it.

**Shapes that went wrong, and the fix**
- An aura is a burning outline with a clear inside: bright edge, faint fill, separate tongues of uneven
  height. A filled one looks like a skirt.
- A ring of flames shows a hard hem where its front half meets the floor and reads as a bowl: tear the
  hem with noise, or draw both halves as one picture and split it afterwards.
- A bright disc with a dark centre reads as an eyeball. Use a thin torn rim and no round highlight.
- A release that starts as wide as the beam looks like a jar. Start it as a drop: thin at the hand, round
  in front, with no rings or ribbons until the beam is longer than about 60 px.
- Spikes and rays need uneven lengths and at most one starburst per effect.
- Dust is big, soft and half transparent (`cloud` with `alpha` near .6). Small opaque lumps look like stones.
- `steps` smooths away anything thinner than about 3 px: draw thin lines, rays and ribbons with `stroke`.
- Nothing may cover Kiana: fade a beam out behind the hand, and give a projectile a `launch` part so its
  tail never lies over her. South and south-west are the hard views.

**Light and film**
- `moonwell.gd` lights the floor round every spell part, so keep the drawn pools (`st.pool`) weak. Judge
  the brightness in the arena, not on the builder's green preview. The colour comes from `GLOW` by
  element letter; a key it does not know shines white.
- The impact lies at `(d.dx, d.dy) * REACH` from her feet, with no squash on the diagonals.
- Look at cheap single frames first, export last, then film it in the Moonwell with a throwaway
  script that plays the parts through `DirectionalPart` by the times in `timeline()`.

Drawing everything takes hours, so draw only what changed. What the builder draws is ignored by git;
commit the script and the packed catalog.
