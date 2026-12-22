"""Weapons that float beside the mage and strike by themselves: python floating.py [--density 2] [--preview out.png].

Each heading is drawn from the weapon's own shape rather than turned from one picture, so outlines stay one pixel
wide at every angle. `density` is pixels per world unit: 2 for the 960x540 courtyard, higher for a sharper game."""
import argparse, json
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[4]/"assets/rebirth"
TURNS, BEATS, SUB = 64, 6, 3            # headings, flame frames, samples per pixel side
#        ink       wine      ember     flame     amber     gold      white-hot
FIRE = "1d0c26 5a1a38 a8233a ee4a22 ff9430 ffd85a fffbdc".split()


def lattice(x, y, seed, wrap=0):
    """Smooth value noise. `wrap` repeats it along x so flames can loop."""
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x-xi, y-yi; u, v = u*u*(3-2*u), v*v*(3-2*v)
    def h(a, b):
        a = a % wrap if wrap else a; n = np.sin(a*127.1+b*311.7+seed*74.7)*43758.5453; return n-np.floor(n)
    return (h(xi, yi)*(1-u)+h(xi+1, yi)*u)*(1-v)+(h(xi, yi+1)*(1-u)+h(xi+1, yi+1)*u)*v


def greatsword(x, y, beat):
    """Palette index at blade coordinates in world units: x runs from the grip toward the tip. -1 is empty."""
    out = np.full(x.shape, -1); a = np.abs(y); L = 46.0
    t = np.clip((x-6)/(L-6), 0, 1)
    half = np.interp(t, [0, .05, .14, .60, .80, .93, 1], [2.6, 3.6, 3.3, 4.7, 4.3, 2.0, 0.])                # flares toward a broad, swept point
    inside = (x > 6) & (x < L)
    # flames stream back from the edges toward the grip
    flow = lattice(x*.22+a*.25+beat*8/BEATS, np.sign(y)*3+a*.10, 5, 8); fine = lattice(x*.5+a*.4+beat*16/BEATS, np.sign(y)*7, 8, 16)
    lick = half+(.5+4.6*flow**1.6+1.5*fine*flow)*np.sin(np.pi*np.clip(t*.90+.08, 0, 1))
    shell = inside & (a < lick); out[shell] = 3; out[shell & (a < half+(lick-half)*.55)] = 4; out[shell & (a < half+(lick-half)*.22)] = 5
    out[inside & (a < half+.5)] = 0                                                              # ink line
    out[inside & (a < half)] = 5; heat = np.clip((x-L+13)/13, 0, 1)                                # honed edge, hotter toward the point
    out[inside & (a < half) & (y < 0) & (x > 26)] = 6
    out[inside & (a < half-.85)] = 4; out[inside & (a < half-1.35+heat*.5)] = 2; out[inside & (a < half-2.1)] = 1       # dark glassy body
    # molten veins branch from the fuller
    z = np.abs((x*.5-a*.95-beat*3/BEATS) % 3.-1.5); vein = inside & (a < half-1.2) & (z < .26) & (x > 11) & (x < L-6); out[vein] = 3; out[vein & (z < .12)] = 4
    ful = inside & (a < .75) & (x < L-5); out[ful] = 3; pulse = (x-beat*40/BEATS) % 40.; out[ful & (a < .42)] = 4; out[ful & (a < .42) & ((pulse < 12) | (x < 18))] = 6
    out[inside & (heat > .62) & (a < half-.45)] = 5; out[inside & (heat > .80) & (a < half-.3)] = 6
    # winged guard sweeping toward the point
    c = 1.7+.095*a*a; w = np.clip(2.5-.16*a, .4, 3); m = (a < 11.6); out[m & (np.abs(x-c-1.6) < w+.55)] = 0; body = m & (a < 11.1) & (np.abs(x-c-1.6) < w); out[body] = 4
    out[body & (x > c+1.6+w-1.1)] = 5; out[body & (x < c+1.6-w+1.0)] = 2; out[body & (np.abs(a-6.2) < .5)] = 2
    # wrapped grip and pommel
    g = (x > -9) & (x < 1) & (a < 1.8); out[g] = 0; k = g & (a < 1.25); out[k] = np.where(np.floor((x+y*.8)/1.5) % 2 == 0, 2, 1)[k]
    p = np.hypot(x+10., y); out[p < 2.7] = 0; out[p < 2.1] = 4; out[(p < 2.1) & (y > .6)] = 2; out[p < .95] = 6
    d = np.abs(x-3.6)/4.2+a/2.9; out[d < 1.17] = 0; out[d < .94] = 5; out[(d < .94) & (y > .2)] = 3; out[d < .42] = 6      # the ember at its heart
    return out


def tile(turn, beat, density):
    n = int(124*density); c = n//2; g = (np.arange(n*SUB)+.5)/SUB-c; X, Y = np.meshgrid(g, g); an = turn*np.pi*2/TURNS; u, v = np.cos(an), np.sin(an)
    X, Y = X/density, Y/density; Y = Y/(1-.10*abs(v))                                             # lies slightly toward the ground when it points up or down
    ix = greatsword(X*u+Y*v, -X*v+Y*u, beat).reshape(n, SUB, n, SUB).transpose(0, 2, 1, 3).reshape(n, n, SUB*SUB)
    votes = np.stack([(ix == k).sum(2) for k in range(-1, 7)], 2).astype(float); votes[..., 1] *= 1.12; votes[..., 7] *= 1.25     # ink and highlights win close calls
    best = votes.argmax(2)-1; best[votes[..., 0] >= SUB*SUB*.5] = -1
    m = best >= 0; near = sum(np.roll(m, s, ax).astype(int) for s in (1, -1) for ax in (0, 1)); best[m & (near == 0)] = -1; return best


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--density", type=float, default=2); ap.add_argument("--preview"); A = ap.parse_args()
    pal = np.array([[int(c[i:i+2], 16) for i in (0, 2, 4)]+[255] for c in FIRE]+[[0]*4], np.uint8)
    if A.preview:
        rows = [np.hstack([pal[tile(k, b, A.density)] for k in (0, 5, 11, 16, 24, 32, 41, 48, 57)]) for b in (0, 2)]; im = Image.fromarray(np.vstack(rows)); bg = Image.new("RGBA", im.size, (120, 124, 150, 255)); bg.alpha_composite(im); bg.save(A.preview); return
    # shelf packing: every picture is trimmed, and its grip stays on a whole pixel
    W = 2048; x = y = shelf = 0; sheet = np.zeros((4096, W), int)-1; cells = []; c = int(124*A.density)//2
    for beat in range(BEATS):
        for turn in range(TURNS):
            t = tile(turn, beat, A.density); ys, xs = np.nonzero(t >= 0); t = t[ys.min():ys.max()+1, xs.min():xs.max()+1]; h, w = t.shape; assert xs.min() > 0 and ys.min() > 0
            if x+w+1 > W: x, y, shelf = 0, y+shelf+1, 0
            sheet[y:y+h, x:x+w] = t; cells.append([x, y, w, h, int(xs.min())-c, int(ys.min())-c]); x += w+1; shelf = max(shelf, h)
    sheet = sheet[:y+shelf]; im = Image.fromarray(np.where(sheet < 0, 7, sheet).astype(np.uint8), "P"); im.putpalette(pal[:, :3].ravel().tolist()); im.save(ROOT/"floating_fire.png", transparency=7, optimize=True)
    (ROOT/"floating_fire.json").write_text(json.dumps(dict(density=A.density, turns=TURNS, beats=BEATS, cells=cells), separators=(",", ":"))+"\n"); print("floating_fire", im.size)


if __name__ == "__main__": main()
