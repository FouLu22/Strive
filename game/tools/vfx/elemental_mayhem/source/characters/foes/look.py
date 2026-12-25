"""Pictures to judge a foe by, white Kiana beside her at the same size:
python look.py fox_girl /tmp/look.png idle:0 windup:3 ... [--zoom 5] [--crop x0,y0,x1,y1] [--kiana]"""
import argparse
import importlib
from multiprocessing import Pool

import numpy as np
from PIL import Image

import figure

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("foe")
ap.add_argument("out")
ap.add_argument("shots", nargs="+", help="clip:picture")
ap.add_argument("--zoom", type=int, default=5)
ap.add_argument("--crop", help="x0,y0,x1,y1 of each cell")
ap.add_argument("--kiana", action="store_true", help="a row of white Kiana above")
ap.add_argument("--black", action="store_true", help="only the outline")
A = ap.parse_args()
foe = importlib.import_module(A.foe)


def one(name, k, direction):
    return figure.film(foe, name, direction, only=(k,))[k]


pool = Pool(4)
W, H, FEET = figure.CELL
rows = []
if A.kiana:
    sheet = Image.open(figure.HERE.parents[5] / "assets/rebirth/fighter/idle.png").convert("RGBA")
    s, cells = sheet.height // 8, []
    for row in (2, 1, 6, 3):
        c = Image.new("RGBA", (W, H))
        c.paste(sheet.crop((0, row * s, s, row * s + s)), (W // 2 - s // 2, H - FEET - s // 2 - 44))
        cells.append(np.array(c))
    rows.append(cells)
for shot in A.shots:
    name, k = shot.split(":")
    rows.append([np.array(c) for c in pool.starmap(one, [(name, int(k), d) for d in figure.DIRS])])
if A.crop:
    x0, y0, x1, y1 = map(int, A.crop.split(","))
    rows = [[c[y0:y1, x0:x1] for c in r] for r in rows]
im = np.concatenate([np.concatenate(r, 1) for r in rows], 0)
if A.black:
    im[im[..., 3] > 0, :3] = 0
im = Image.fromarray(im)
back = Image.new("RGBA", im.size, (92, 80, 120, 255))
back.alpha_composite(im)
back.convert("RGB").resize((im.width * A.zoom, im.height * A.zoom), 0).save(A.out)
