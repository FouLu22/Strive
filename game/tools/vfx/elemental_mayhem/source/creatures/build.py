"""Draw every picture of the four creatures and pack them: assets/rebirth/creatures/<name>.png and .json.

    python3 creatures/build.py [name ...]

A slot is [x, y, w, h, left, top, canvas w, canvas h] in drawn pixels, four to a game unit, under the path of the picture it
stands in for. The canvas keeps its middle where the old picture's middle was, so nothing in the game moves.
"""
import importlib, json, re, sys
from pathlib import Path
HERE = Path(__file__).resolve(); sys.path.insert(0, str(HERE.parent.parent))
import numpy as np
from PIL import Image
GAME = next(p for p in HERE.parents if (p / 'project.godot').exists()); OUT = GAME/'assets/rebirth/creatures'
WAY = {'east': 0, 'south-east': 45, 'south': 90, 'south-west': 135, 'west': 180, 'north-west': 225, 'north': 270, 'north-east': 315}


def sources(name):
    """(path, clip, heading, frame) of every picture that the game's own clips use"""
    text = (GAME/f'assets/characters/enemies/{name}/{name}_frames.tres').read_text(); out = []
    for path in sorted(set(re.findall(r'path="(res://[^"]+\.png)"', text))):
        part = path.split(f'/{name}/')[1]; m = re.match(r'animations/(\w+)/([\w-]+)/frame_(\d+)\.png', part)
        if m: out.append((path, m[1], WAY[m[2]], int(m[3]))); continue
        stem = Path(part).stem; m = re.fullmatch(r'frame_(\d+)', stem)
        if m: out.append((path, 'idle', 90, int(m[1]))); continue
        out.append((path, 'stand' if stem in WAY else stem, WAY.get(stem, 90), 0))
    return out


def pack(pictures, width=2048, gap=2):
    """shelves, tallest first; each picture trimmed to what is drawn; the same picture is stored once"""
    trimmed, seen = [], {}
    for key, a in pictures:
        ys, xs = np.nonzero(a[..., 3]); box = (xs.min(), ys.min(), xs.max()+1, ys.max()+1); cut = a[box[1]:box[3], box[0]:box[2]]; trimmed.append((key, cut, box, a.shape))
    slots, x, y, row, spots = {}, 0, 0, 0, []
    for key, cut, box, shape in sorted(trimmed, key=lambda t: -t[1].shape[0]):
        h, w = cut.shape[:2]; same = (cut.shape, cut.tobytes())
        if same not in seen:
            if x+w > width: x, y, row = 0, y+row+gap, 0
            seen[same] = (x, y); spots.append((x, y, cut)); x += w+gap; row = max(row, h)
        slots[key] = [int(v) for v in (*seen[same], w, h, box[0], box[1], shape[1], shape[0])]
    page = np.zeros((y+row, max(s[0]+s[2].shape[1] for s in spots), 4), np.uint8)
    for px, py, cut in spots: page[py:py+cut.shape[0], px:px+cut.shape[1]] = cut
    return page, dict(sorted(slots.items()))


def save(page, path):
    """a palette picture: every colour is exact, and the file is a third of the size"""
    flat = page.reshape(-1, 4).copy(); flat[flat[:, 3] == 0] = 0; colours, index = np.unique(flat, axis=0, return_inverse=True); assert len(colours) <= 128, len(colours)
    im = Image.fromarray(index.reshape(page.shape[:2]).astype(np.uint8), 'P'); im.putpalette(colours[:, :3].tobytes()); im.save(path, optimize=True, transparency=bytes(colours[:, 3].tolist()))


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:] or ['slime', 'wolf', 'boar', 'scarab']:
        art = importlib.import_module(f'creatures.{name}'); page, slots = pack([(p, art.frame(c, w, i)) for p, c, w, i in sources(name)])
        save(page, OUT/f'{name}.png'); (OUT/f'{name}.json').write_text(json.dumps(slots, indent=0)+'\n'); print(name, len(slots), page.shape, (OUT/f'{name}.png').stat().st_size)
