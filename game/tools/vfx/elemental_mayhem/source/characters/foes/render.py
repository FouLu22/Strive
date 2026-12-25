"""Draws the enemies for the arena: python draw.py [foe ...] [--jobs 4]

Every foe is a file here with MATERIALS, CLIPS {name: (motion, pictures, pictures a second)}, actor(clip, direction) and
build(actor, second, camera, yaw). This writes game/assets/rebirth/foes/<foe>.png, one page with every picture cut to
its edges, and the SpriteFrames of the enemy that point into it. The art has twice the game's pixels, like the mage."""
import argparse
import importlib
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clay import Cam, picture  # noqa: E402

GAME = Path(__file__).resolve().parents[6]
PAGES = GAME / "assets/rebirth/foes"
FOES = {n: f"fury/{n}" for n in ("fox_girl", "cat_girl", "bunny_girl")}   # file here -> folder in assets/characters/enemies
DIRS = {"south": 0, "east": 76, "north": 180, "west": 284}      # the sides are seen a little from the front
SLANT = .40                                                       # how steeply the arena's floor is seen
WIDE = 2048


def cell(foe):
    """Width, height, and how far the feet stand above the lower edge."""
    return getattr(foe, "CELL", (152, 144, 26))


def camera(foe, direction):
    w, h, feet = cell(foe)
    return Cam(DIRS[direction], 8., W=w, H=h, cx=w / 2, ground=h - feet, slant=SLANT)


def shot(foe, clip, t, direction):
    cam = camera(foe, direction)
    clay, stamps = foe.build(foe.actor(clip, direction), t, cam, DIRS[direction])
    return picture(clay, cam, stamps)


def one(job):
    name, clip, i, direction = job
    foe = importlib.import_module(name)
    return job, shot(foe, clip, i / foe.CLIPS[clip][2], direction)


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
    w, h, _ = cell(foe)
    subs, lines, ids = [], [], {}
    for n, key in enumerate(sorted(slots)):
        x, y, a, b = slots[key]
        ids[key] = f"p{n}"
        subs.append(f'[sub_resource type="AtlasTexture" id="p{n}"]\natlas = ExtResource("1")\nregion = Rect2({x}, {y}, {a}, {b})\n'
                    f"margin = Rect2({cuts[key][0]}, {cuts[key][1]}, {w - a}, {h - b})\n")
    for clip, (motion, count, speed) in sorted(foe.CLIPS.items()):
        for d in sorted(DIRS):
            frames = ", ".join(f'{{\n"duration": 1.0,\n"texture": SubResource("{ids[clip, i, d]}")\n}}' for i in range(count))
            lines.append(f'{{\n"frames": [{frames}],\n"loop": {int(motion.loop)},\n"name": &"{clip}_{d}",\n"speed": {float(speed)}\n}}')
    return (f'[gd_resource type="SpriteFrames" format=3]\n\n[ext_resource type="Texture2D" path="res://assets/rebirth/foes/{name}.png" id="1"]\n\n'
            + "\n".join(subs) + "\n[resource]\nanimations = [" + ", ".join(lines) + "]\nmetadata/arena_foe = true\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("foes", nargs="*", default=list(FOES))
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    PAGES.mkdir(parents=True, exist_ok=True)
    with Pool(args.jobs) as pool:
        for name in args.foes:
            foe = importlib.import_module(name)
            jobs = [(name, clip, i, d) for clip, (_, n, _) in foe.CLIPS.items() for i in range(n) for d in DIRS]
            pictures = {job[1:]: im for job, im in pool.imap_unordered(one, jobs, 4)}
            page, slots, cuts = pack(pictures)
            Image.fromarray(page).save(PAGES / f"{name}.png", optimize=True)
            folder = GAME / "assets/characters/enemies" / FOES[name]
            (folder / f"{folder.name}_frames.tres").write_text(library(foe, name, slots, cuts))
            print(name, len(jobs), "pictures,", page.shape[1], "x", page.shape[0], len(np.unique(page[page[..., 3] > 0][:, :3], axis=0)), "colours")


if __name__ == "__main__":
    main()
