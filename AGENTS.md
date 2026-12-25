# The Legend of Kiana | Agent handbook

Shared by every agent that works here (Claude and Codex). It holds what the code can't tell
you; read the code for everything else.

## People and decisions

Senad is the Lead Designer, with the final say on experience, story, visuals and priorities.
Ask when a choice would change that vision, and decide the rest yourself. When you recommend
something, give one recommendation with its tradeoff.

Approved direction and what it implies: [DECISIONS.md](DECISIONS.md). The brief:
[DESIGN.md](DESIGN.md). The current goal and
next playtest: the top of [PRODUCTION.md](PRODUCTION.md). Contracts the code relies on
(combat frame data, physics layers, room maths, autoloads, art inventory):
[game/STUDIO.md](game/STUDIO.md). Record new design decisions in DECISIONS.md with their scope
and what they replace.

## The project

The game is the Godot 4.8 project under `game/`. Everything outside it is tooling, docs and agent
instructions.

## Done means

- `bash scripts/check.sh` passes: art lint, design rules, import, startup and every Godot
  suite. CI runs the same on every pull request.
- You played the changed area the way the [verify skill](.claude/skills/verify/SKILL.md)
  describes and kept the screenshots.
- The QA tester found no blocker (below).
- If the current goal changed, the handoff at the top of PRODUCTION.md says so.

## Arena mode (Lead Designer, binding)

The game is the arena. It starts there with everything unlocked, and there is no other place. How it
works and its tools: [docs/arena-mode.md](docs/arena-mode.md). The Lead Designer had the original
world removed on 2026-12-25; it is in the git history up to commit `31c6e6b`.

- Work covers Kiana, enemies, the arena, combat effects, combat UI and the development tools.
  Do not build other areas, quests, dialogue, exploration or story until the Lead Designer asks for them.
- There is one Kiana, the white-haired one, and she fights with her hands, her feet and magic. The other two Kianas
  and all weapons were removed on 2026-12-25; the last version with them is commit `25a99f1`.
- The arena stays immediately playable after every change.

What we put first:
- Combat quality over content quantity.
- Animation quality over more environments.
- Enemy interactions over world expansion.
- Visual consistency over more assets.
- Every new mechanic must add something meaningful to combat.

Who does what (Claude and Codex roles alike):

| Role | In arena mode |
| --- | --- |
| Engineering | Combat mechanics, systems and performance |
| Art | Visual consistency of Kiana, enemies and the arena |
| World | Arena functionality, encounters and development tools |
| World Logic | Arena layout, enemy placement, encounter design and combat readability |
| QA | Arena verification and regression |

## Art style rule (Lead Designer, binding)

The approved [Version C standard](docs/visual-rebirth.md) supersedes Kiana v2.
Compare every asset beside Kiana in the running arena at 960×540.
Engineering owns scaling and input. Art reviews all eight directions. World
checks menus and encounters. World Logic checks sight lines and collision. QA checks
browser and native combat, including touch.

Art that is still drawn in the earlier Kiana v2 style must match its neighbours in pixel resolution, sprite size, palette,
outlines, shading and proportions, and is drawn from the existing sprites. Mixed fidelity is the most visible flaw a pixel-art game can have, so nothing
placeholder, higher-resolution or off-style ships. The measured reference, the review steps and
the only approved exception (element magic effects) are in
[game/ART.md](game/ART.md#style-rule-lead-designer-binding). The Lead Designer can waive the rule
for a task. `game/tools/qa/art_lint.py` checks the measurable part (alpha, palette, size); the
side-by-side look still needs an eye.

GPT image generation is allowed for concept art (Lead Designer, 2026-12-22). Keep the images in
`export/concepts/`, outside the game, and use them only as references. Standalone illustrations
(title, loading and story screens, store page) may use GPT images once the Lead Designer approves
each one (2026-12-23). For all other art that goes in the game, don't use PixelLab or any other image generator (Lead Designer, 2026-12-21). New effects, character
animations and enemy animations are drawn with the Lead Designer's Elemental Mayhem builder
([game/tools/vfx/elemental_mayhem](game/tools/vfx/elemental_mayhem/README.md)). Steps: the
[vfx skill](.claude/skills/vfx/SKILL.md) for effects, the
[pixel-art skill](.claude/skills/pixel-art/SKILL.md) for everything else.

## QA gate (Lead Designer, binding)

Two independent checks stand between a change and `main`:

1. **CI** (`.github/workflows/qa.yml`) runs `scripts/check.sh` and the web export checks on every
   push to a pull request. It is the required check: don't merge while it is red.
2. **The QA tester** ([definition](.claude/agents/qa-tester.md)) plays the change before the pull
   request opens and judges what CI can't: feel, controls, visuals, world logic. Claude runs it
   as the `qa-tester` subagent; Codex gives the same file to its QA role. Put its report in the
   pull request. Run it again only if game code, scenes or art changed after its report.

A blocker from either stops the merge: fix it and run that check again. Fix or explain each major
issue in the pull request; minor ones may stay as notes. The tester only reads, runs and plays,
so its findings are fixed by whoever owns the change. When you add a test suite, register it in
`game/tools/qa/run_suites.py` (an unregistered suite fails the run).

## Boundaries

- Work on a branch and open a pull request. Merging to `main`, deploying the web build
  (`game/tools/deploy_web.sh`, which publishes to GitHub Pages), and anything else public need the Lead Designer's OK.
- The tests, `game/tools/qa/`, `scripts/check.sh` and `.github/` decide what passes. Don't change
  them to make a failure go away; if one looks wrong, say so in the pull request.
- Keep old saves loading: a new field in `GameState.to_dict()` needs a default in `from_dict()`.

## Codex

Codex also runs the studio roles in [.codex/STUDIO.md](.codex/STUDIO.md) (staffing, tickets and the
resource log). Claude works through Project threads instead and doesn't use that file.
