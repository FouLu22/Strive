# Credits

- Character, enemy, tile and prop art: generated with PixelLab (pixellab.ai) for this project
  (Kiana herself is drawn by our own code, `tools/vfx/elemental_mayhem/source/characters/fighter/`).
- Visual effects: **pixelfx** by Patch, https://pixelfx.io / https://github.com/patch-gg/pixelfx —
  MIT License, Copyright (c) 2026 Patch, Copyright (c) 2026 Hugo Duprez. Includes work adapted
  from Hugo Duprez's Sprite Fusion pixel art VFX and from Hollow Crown (rehan-remade), both MIT.
  Full license and notices: `assets/vfx/pixelfx/LICENSE`, `assets/vfx/pixelfx/NOTICE.md`.
  Sheets used (unmodified, from https://pixelfx.io/effects/): blunt-hit, boulder, burning,
  chain-lightning, collect-burst, crit-hit, dirt-explosion, exclamation, fire-ring,
  frost-nova, frozen, heart-pickup, hit-spark, ice-lance, ice-spikes, magic-circle-cast, meteor, parry,
  poof, shield-block, small-explosion, smoke-bomb, spell-charge, spin-slash, splash, stunned,
  zap-hit. `bomb-explosion` is small-explosion at 0.75 size (`tools/make_explosion_art.py`).
- Arena ground pools (`assets/vfx/mayhem/ground.png`): generated with PixelLab for this project.
- Element icons (`assets/ui/elements/`): generated with PixelLab for this project.
- Weather and particle textures (`assets/vfx/particles/`), flash shader: made for this project.
- UI fonts: **Kiana Clean 12** (body) and **Kiana Round 16** (titles), made for this project
  with PixelLab `create_font`; `tools/make_ui_fonts.py` adds the < > ~ and » glyphs.
- UI art (hearts, Glimmer, keys, item icons, touch buttons): drawn for this project
  by `tools/make_ui_art.py`. Minimal panels and button states: `tools/make_minimal_ui_art.py`,
  after the PixelLab UI kit "kiana_ui_minimal_kit".
- Music and sound effects: composed and synthesised for this project in code
  (`tools/make_music.py`, `tools/make_sfx.py`, `tools/audio_synth.py`); no samples or third-party
  recordings. Released as **CC0 1.0** (public domain dedication),
  https://creativecommons.org/publicdomain/zero/1.0/
  Tracks (`assets/audio/music/`): forest, shrine, boss (Gorrak the Goblin Chief). 84 sound effects in `assets/audio/sfx/`.
- Monster designs: the 8 enemies and 4 bosses in `assets/characters/enemies/fury/`,
  `scenes/enemies/fury/` and `scripts/enemies/fury/` are remakes of the enemies and bosses of
  **fury-survivors** (https://github.com/FouLu22/fury-survivors), MIT License,
  Copyright (c) 2026 Leinstay. Only their looks and attacks were used as a design reference:
  no image, sound or code was copied. The sprites were made new in PixelLab in this game's style,
  the attack patterns were rewritten for this game's combat, and the Succubus is renamed Dusk Imp.
  Full licence text: `assets/characters/enemies/fury/LICENSE-fury-survivors.txt`.
- Engine: Godot Engine (MIT), https://godotengine.org/license
