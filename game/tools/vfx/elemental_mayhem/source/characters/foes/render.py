"""Draws the enemies for the arena: python render.py [foe ...] [--jobs 4]

Every foe is a file here with OUTFIT, LOCKS and CLIPS on Kiana's figure (figure.py). This writes
game/assets/rebirth/foes/<foe>.png, one page with every picture cut to its edges, and the SpriteFrames of the enemy
that point into it. The art has twice the game's pixels, like Kiana."""
import argparse
import importlib
import subprocess
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import figure  # noqa: E402

GAME = Path(__file__).resolve().parents[6]
PAGES = GAME / "assets/rebirth/foes"
FOES = {"fox_girl": "fury/fox_girl", "cat_girl": "fury/cat_girl"}         # file here -> folder in assets/characters/enemies
WIDE = 2048


def one(job):
    name, clip, direction = job
    return clip, direction, figure.film(importlib.import_module(name), clip, direction)


def pack(pictures):
    """Shelves of cut-out pictures. Returns the page, and for each picture its place there and its cut."""
    cuts = {}
    for key, im in pictures.items():
        ys, xs = np.nonzero(im[..., 3])
        assert ys.min() > 0 and xs.min() > 0 and ys.max() < im.shape[0] - 1 and xs.max() < im.shape[1] - 1, f"{key} leaves the canvas"
        cuts[key] = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    x = y = tall = 0
    slots = {}
    for key in sorted(cuts, key=lambda k: -(cuts[k][3] - cuts[k][1])):
        w, h = cuts[key][2] - cuts[key][0], cuts[key][3] - cuts[key][1]
        if x + w > WIDE:
            x, y, tall = 0, y + tall + 1, 0
        slots[key] = (x, y, w, h)
        x, tall = x + w + 1, max(tall, h)
    page = np.zeros((y + tall, WIDE, 4), np.uint8)
    for key, (x, y, w, h) in slots.items():
        x0, y0, x1, y1 = cuts[key]
        page[y:y + h, x:x + w] = pictures[key][y0:y1, x0:x1]
    return page, slots, cuts


def library(foe, name, slots, cuts):
    """The SpriteFrames as Godot writes them."""
    w, h, _ = figure.CELL
    subs, lines, ids = [], [], {}
    for n, key in enumerate(sorted(slots)):
        x, y, a, b = slots[key]
        ids[key] = f"p{n}"
        subs.append(f'[sub_resource type="AtlasTexture" id="p{n}"]\natlas = ExtResource("1")\nregion = Rect2({x}, {y}, {a}, {b})\n'
                    f"margin = Rect2({cuts[key][0]}, {cuts[key][1]}, {w - a}, {h - b})\n")
    for clip, c in sorted(foe.CLIPS.items()):
        for d in sorted(figure.DIRS):
            frames = ", ".join(f'{{\n"duration": 1.0,\n"texture": SubResource("{ids[clip, i, d]}")\n}}' for i in range(c["n"]))
            lines.append(f'{{\n"frames": [{frames}],\n"loop": {int(c.get("loop", False))},\n"name": &"{clip}_{d}",\n"speed": {round(c["n"] / c["long"], 3)}\n}}')
    return (f'[gd_resource type="SpriteFrames" format=3]\n\n[ext_resource type="Texture2D" path="res://assets/rebirth/foes/{name}.png" id="1"]\n\n'
            + "\n".join(subs) + "\n[resource]\nanimations = [" + ", ".join(lines) + "]\nmetadata/arena_foe = true\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("foes", nargs="*", default=list(FOES))
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    PAGES.mkdir(parents=True, exist_ok=True)
    if len(args.foes) > 1:                    # a foe dresses the figure for good, so each gets a run of its own
        for name in args.foes:
            subprocess.run([sys.executable, __file__, name, "--jobs", str(args.jobs)], check=True)
        return
    name = args.foes[0]
    foe = importlib.import_module(name)
    with Pool(args.jobs) as pool:
        films = pool.map(one, [(name, clip, d) for clip in foe.CLIPS for d in figure.DIRS], 1)
    pictures = {(clip, i, d): im for clip, d, film in films for i, im in enumerate(film)}
    page, slots, cuts = pack(pictures)
    Image.fromarray(page).save(PAGES / f"{name}.png", optimize=True)
    folder = GAME / "assets/characters/enemies" / FOES[name]
    (folder / f"{folder.name}_frames.tres").write_text(library(foe, name, slots, cuts))
    colours = len(np.unique(page[page[..., 3] > 0][:, :3], axis=0))
    print(name, len(pictures), "pictures,", page.shape[1], "x", page.shape[0], colours, "colours")


if __name__ == "__main__":
    main()
