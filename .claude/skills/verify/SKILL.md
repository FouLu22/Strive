---
name: verify
description: Check a change to The Legend of Kiana by really running and playing it, headless in a cloud session or on Windows. Use before every commit that touches game/ and before opening a pull request.
---

# Verify a change by playing it

Tests passing is not enough: play the part that changed the way a player would, and show
the evidence. Everything below works from a fresh clone, without a screen, with test saves only.

## 1. Run the checks

    bash scripts/check.sh            # linters, import, startup, every suite
    bash scripts/check.sh --quick    # while iterating: linters, import, startup, scene loading

It installs Godot 4.8 and its export templates to /tmp/godot when `GODOT` isn't set (one to a few minutes the first time). On Windows, run
`python game/tools/qa/run_suites.py --godot <Godot 4.8 console exe> --out <dir>` from the repo
root. Each suite runs in its own empty profile, so no real save is touched. A suite fails on a
non-zero exit, a missing `... TEST PASS` line, or any error, warning or leak line: read
`<out>/<suite>/test.log` before deciding a failure is noise.

If you add a `game/tools/*_test.gd`, register it in `SUITES` in `game/tools/qa/run_suites.py`:
an unregistered suite fails the run.

## 2. Play what changed

Write a throwaway probe outside the repo (for example `/tmp/kiana-verify/probe.gd`) modelled on the closest test:

| Change | Model the probe on |
| --- | --- |
| Start, menus, encounters, restarts | `game/tools/arena_mode_test.gd` |
| Controls on keyboard, gamepad and touch | `game/tools/arena_controls_test.gd` |
| Fights, enemies, wind-ups, parry | `game/tools/fury_test.gd`, `martial_arts_test.gd` |
| Spells | `game/tools/spell_matrix_test.gd` |
| Saves | `game/tools/save_test.gd` |

Drive it with real input (`Input.parse_input_event` key and pad events), not by calling game
functions. Run it with a renderer so screenshots work:

    HOME=$(mktemp -d) xvfb-run -a -s "-screen 0 1280x720x24" "$GODOT" --path game \
      --rendering-driver opengl3 --audio-driver Dummy --fixed-fps 60 \
      --script /tmp/kiana-verify/probe.gd -- /tmp/kiana-verify/shots

In every probe:
- Take a screenshot at each step and look at it.
- Try something that should fail or be refused: walking into a wall, B in a
  menu, a hit that should be parried.
- Save, reload and check that nothing was lost or duplicated.
- Use both keyboard and gamepad for anything with input.

## 3. Report

Put in the pull request: the `CHECK PASS` / `CHECK FAIL` summary from `scripts/check.sh`,
the probe's ok/FAIL lines, and the screenshots that show the change working. Say what you
could not check here (real controller feel, GPU frame rate, audio) instead of guessing.
