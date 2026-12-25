"""Sheets of a foe's clips to judge them by: python film.py fox_girl folder [clip ...]   One row for each side."""
import importlib
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

import figure

foe = importlib.import_module(sys.argv[1])


def one(job):
    return np.concatenate(figure.film(foe, *job), 1)


if __name__ == "__main__":
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    names = sys.argv[3:] or list(foe.CLIPS)
    with Pool(4) as pool:
        rows = pool.map(one, [(n, d) for n in names for d in figure.DIRS], 1)
    for k, n in enumerate(names):
        im = Image.fromarray(np.concatenate(rows[4 * k:4 * k + 4], 0))
        back = Image.new("RGBA", im.size, (92, 80, 120, 255))
        back.alpha_composite(im)
        back.convert("RGB").resize((im.width * 2, im.height * 2), 0).save(out / f"{n}.png")
