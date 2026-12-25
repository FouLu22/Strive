"""Pictures to judge a foe by: python look.py fox_girl /tmp/look.png idle:0 windup:.3 ... [--views 0,75,180,285] [--zoom 5]"""
import argparse
import importlib
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from draw import DIRS, shot  # noqa: E402

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("foe")
ap.add_argument("out")
ap.add_argument("shots", nargs="+", help="clip:second")
ap.add_argument("--zoom", type=int, default=5)
ap.add_argument("--crop", help="x0,y0,x1,y1 of each cell")
A = ap.parse_args()
foe = importlib.import_module(A.foe)
rows = []
for s in A.shots:
    clip, t = s.split(":")
    cells = [shot(foe, clip, float(t), d) for d in DIRS]
    if A.crop:
        x0, y0, x1, y1 = map(int, A.crop.split(","))
        cells = [c[y0:y1, x0:x1] for c in cells]
    rows.append(np.concatenate(cells, 1))
im = Image.fromarray(np.concatenate(rows, 0))
back = Image.new("RGBA", im.size, (92, 80, 120, 255))
back.alpha_composite(im)
back.convert("RGB").resize((im.width * A.zoom, im.height * A.zoom), 0).save(A.out)
