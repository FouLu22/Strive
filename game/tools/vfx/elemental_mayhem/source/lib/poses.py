"""KIANA IN EIGHT DIRECTIONS, for the previews and for the outline some spells keep clear of (never part of a spell file).
python -X utf8 lib/poses.py     builds source/kiana/<animation>/<N NE E SE S SW W NW>/ from the game's own sheets (characters/fighter/draw.py)

She always faces the direction of the cast. Each clip keeps the few pictures the spells' timelines count on, at game size. feet = sprite pixel (34, 56)"""
import os, glob
import numpy as np
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); KI = os.path.join(R, 'kiana'); SHEETS = os.path.join(R, *['..'] * 4, 'assets', 'rebirth', 'fighter')
ROWS = 'E SE S SW W NW N NE'.split(); FEET = 44                          # rows of a sheet; its feet stand this far under the middle of a cell, two sheet pixels to one of the game
COUNT = {'idle': 4, 'cast_area': 8, 'cast_charge': 4, 'cast_forward': 4, 'cast_hold': 2, 'cast_raise': 3}
load = lambda a, d: [np.array(Image.open(p).convert('RGBA')) for p in sorted(glob.glob(f'{KI}/{a}/{d}/*.png'))]


def small(cell):
    """one cell of a sheet at game size, 68 x 68 with hard edges"""
    h = cell.height // 2; a = np.array(cell.crop((h - 68, h + FEET - 112, h + 68, h + FEET + 24))).astype(np.float32); a[..., :3] *= a[..., 3:] / 255
    a = a.reshape(68, 2, 68, 2, 4).mean((1, 3)); on = a[..., 3] >= 127; b = np.zeros((68, 68, 4), np.uint8); b[on, :3] = (a[on, :3] * 255 / a[on, 3:]).round(); b[on, 3] = 255; return b


def build():
    for name, count in COUNT.items():
        page = Image.open(f'{SHEETS}/{name}.png').convert('RGBA'); s = page.height // 8; have = page.width // s
        pick = [i * have // count for i in range(count)] if name in ('idle', 'cast_charge', 'cast_hold') else [round(i * (have - 1) / (count - 1)) for i in range(count)]      # a loop leaves out its end, which is its start
        for row, d in enumerate(ROWS):
            p = f'{KI}/{name}/{d}'; os.makedirs(p, exist_ok=True); [os.remove(q) for q in glob.glob(p + '/frame_*.png')]
            for i, col in enumerate(pick): Image.fromarray(small(page.crop((col * s, row * s, col * s + s, row * s + s)))).save(f'{p}/frame_{i:03d}.png')


if __name__ == '__main__': build()
