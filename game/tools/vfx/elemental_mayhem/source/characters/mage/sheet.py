"""Contact sheets for review: python characters/mage/sheet.py <folder> <directions|all> <clip>[:frame.frame...] ... [--scale .3]

One picture per clip at full detail: a row for every direction, a column for every frame, a red line for the ground.
Read down a column to compare directions and along a row to follow the motion. Nothing in the game is changed."""
import argparse, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from PIL import Image, ImageDraw
import clips, render, small

BOX = (70, 20, 450, 480)            # the part of her 512 px cell that is shown
GROUND = 432


def one(job): clip, i, f = job; return job, small.blocks(render.draw(clip, i, f, True)[0], s=1)[:, :, 0]


def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument('out'); ap.add_argument('directions'); ap.add_argument('clips', nargs='+'); ap.add_argument('--scale', type=float, default=.3); ap.add_argument('--jobs', type=int, default=4); A = ap.parse_args()
    views = range(8) if A.directions == 'all' else [clips.DIRS.index(d) for d in A.directions.split(',')]; w, h = int((BOX[2]-BOX[0])*A.scale), int((BOX[3]-BOX[1])*A.scale); out = Path(A.out); out.mkdir(parents=True, exist_ok=True)
    for name in A.clips:
        clip, _, chosen = name.partition(':'); frames = [int(f) for f in chosen.split('.')] if chosen else range(clips.CLIPS[clip][1])
        with Pool(A.jobs) as pool: drawn = dict(pool.map(one, [(clip, i, f) for i in views for f in frames], chunksize=2))
        sheet = Image.new('RGB', (w*len(frames), h*len(views)), (150, 146, 140)); pen = ImageDraw.Draw(sheet)
        for r, i in enumerate(views):
            for c, f in enumerate(frames): im = Image.fromarray(drawn[clip, i, f]).crop(BOX).resize((w, h), Image.Resampling.BOX if A.scale < 1 else Image.Resampling.NEAREST); sheet.paste(im, (c*w, r*h), im); pen.text((c*w+3, r*h+2), f'{clips.DIRS[i]} {f}', fill=(20, 20, 60))
            y = int((GROUND-BOX[1])*A.scale)+r*h; pen.line((0, y, sheet.width, y), fill=(120, 60, 60))
        path = out/f'{clip}.png'; sheet.save(path); print(path, sheet.size)


if __name__ == '__main__': main()
