#!/usr/bin/env python3
"""Makes the explosion sheet the enemies' bombs and blasts use.

    python3 game/tools/make_explosion_art.py
    -> game/assets/vfx/pixelfx/bomb-explosion/sheet.png + sheet.json
       pixelfx "small-explosion" (MIT, see assets/vfx/pixelfx/LICENSE) at 0.75 size. Downscaled here, once,
       with area averaging, instead of fractional nearest scaling in game.
"""
import json
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.join(HERE, "..")
SRC = os.path.join(GAME, "assets", "vfx", "pixelfx", "small-explosion")
DST = os.path.join(GAME, "assets", "vfx", "pixelfx", "bomb-explosion")
SCALE = 0.75
KEEP_FRAMES = 120    # the rest is faint smoke


def explosion():
    meta = json.load(open(os.path.join(SRC, "sheet.json")))
    px = meta["meta"]["pixelfx"]
    frames = meta["frames"]
    frames = list(frames.values()) if isinstance(frames, dict) else frames
    sheet = Image.open(os.path.join(SRC, "sheet.png")).convert("RGBA")
    fw, fh = px["frameSize"]
    W, H = round(fw * SCALE), round(fh * SCALE)
    pivot = [round(px["pivot"][0] * SCALE), round(px["pivot"][1] * SCALE)]
    cols = 12
    n = min(KEEP_FRAMES, len(frames))
    rows = (n + cols - 1) // cols
    big = Image.new("RGBA", (W * cols, H * rows), (0, 0, 0, 0))
    mf = []
    for k in range(n):
        r = frames[k]["frame"]
        f = sheet.crop((r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"]))
        f = f.resize((W, H), Image.Resampling.BOX)
        # keep alpha crisp: pixel art edges, no half-transparent fringe from the averaging
        a = f.getchannel("A").point(lambda v: 0 if v < 40 else v)
        f.putalpha(a)
        x, y = (k % cols) * W, (k // cols) * H
        big.paste(f, (x, y))
        mf.append({"filename": f"bomb-explosion {k}", "frame": {"x": x, "y": y, "w": W, "h": H},
                   "rotated": False, "trimmed": False, "spriteSourceSize": {"x": 0, "y": 0, "w": W, "h": H},
                   "sourceSize": {"w": W, "h": H}, "duration": 33})
    os.makedirs(DST, exist_ok=True)
    big.save(os.path.join(DST, "sheet.png"))
    json.dump({"frames": mf, "meta": {
        "app": "tools/make_explosion_art.py (pixelfx explosions/small-explosion at 0.75, MIT)", "image": "sheet.png",
        "format": "RGBA8888", "size": {"w": big.width, "h": big.height}, "scale": "1",
        "pixelfx": {"id": "explosions/small-explosion (bomb, 0.75)", "name": "Bomb explosion", "fps": 30,
                    "loop": False, "frames": n, "frameSize": [W, H], "pivot": pivot, "columns": cols}}},
        open(os.path.join(DST, "sheet.json"), "w"), indent=1)
    return W, H, pivot


if __name__ == "__main__":
    print("explosion", explosion())
