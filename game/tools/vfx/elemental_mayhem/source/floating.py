"""Weapons that float beside the mage and strike by themselves: python floating.py [fire ice ...] [--density 2] [--preview out.png].

Each heading is drawn from the weapon's own shape rather than turned from one picture, so outlines stay one pixel
wide at every angle. `density` is pixels per world unit: 2 for the 960x540 courtyard, higher for a sharper game."""
import argparse, json
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[4]/"assets/rebirth"
TURNS, BEATS, SUB = 64, 6, 3            # headings, flame frames, samples per pixel side
#                      ink    dark   body   mid    light  bright white-hot
PALETTES = dict(fire="1d0c26 5a1a38 a8233a ee4a22 ff9430 ffd85a fffbdc", ice="10173c 26418c 2f72c4 45a6ea 86d8ff c4f6ff ffffff",
                lightning="1a0b3a 45208c 7a3be0 a56bff 5fd0ff c8f4ff ffffff", earth="21140f 54332c 865039 c07c40 eeb045 ffdf6e fffbc8", water="0b1640 14408a 1670cc 1fa4f2 45dcf8 a6fbff ffffff")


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


def paint(out, *layers):
    """Later layers cover earlier ones. Each is (palette index, mask)."""
    for k, m in layers: out[m] = k


def diamond(x, y, cx, cy, w, h): return np.abs(x-cx)/w+np.abs(y-cy)/h


def spear(x, y, beat):
    """A long shaft of dark ice under a faceted crystal blade."""
    out = np.full(x.shape, -1); a = np.abs(y); L = 44.0; b = beat/BEATS
    # shaft: a pale ribbon of frost winds around it
    sh = (x > -23) & (x < 22); wind = (x*.32+y*.55-b) % 1.
    paint(out, (0, sh & (a < 1.9)), (2, sh & (a < 1.35)), (3, sh & (a < 1.35) & (y < -.2)), (5, sh & (a < 1.35) & (wind < .22)), (1, sh & (a < 1.35) & (y > .7)))
    for c in (-14, -3, 13): z = np.abs(x-c); paint(out, (0, (z < 1.7) & (a < 2.7)), (4, (z < 1.1) & (a < 2.2)), (6, (z < 1.1) & (a < 2.2) & (y < -1)))
    d = diamond(x, y, -24, 0, 4.6, 2.9); paint(out, (0, d < 1.25), (3, d < .95), (5, (d < .95) & (y < 0)), (6, d < .35))
    # two swept barbs, then the blade
    for s in (-1, 1):
        v = y*s; c = 17+.05*v**2+v*.35; w = np.interp(v, [0, 3, 8.5], [3.4, 2.5, 0]); m = (v > 0) & (v < 8.5); paint(out, (0, (v > 0) & (v < 9.3) & (np.abs(x-c-1.5) < w+.75)), (3, m & (np.abs(x-c-1.5) < w)), (5, m & (np.abs(x-c-1.5) < w) & (x > c+1.5+w*.25)), (1, m & (np.abs(x-c-1.5) < w) & (x < c+1.5-w*.6)))
    t = np.clip((x-19)/(L-19), 0, 1); half = np.interp(t, [0, .12, .30, .62, 1], [1.4, 3.4, 5.3, 3.2, 0]); m = (x > 19) & (x < L)
    paint(out, (0, m & (a < half+.7)), (0, (x >= L) & (x < L+.9) & (a < .5)), (4, m & (a < half)), (2, m & (a < half) & (y > 0)), (5, m & (a < half*.55) & (y < 0)), (3, m & (a < half*.55) & (y > 0)))
    cut = np.abs(x-26.6+a*1.1) < .45; paint(out, (6, m & (a < half) & cut & (y < 0)), (1, m & (a < half) & cut & (y > 0)), (6, m & (a < .5)), (6, m & (y < 0) & (a > half-.75) & (a < half)))
    glint = np.abs(x+y*.8-(20+30*b)) < 1.1; out[m & (a < half-.3) & glint] = 6
    # splinters of frost drift along it
    for k in range(4):
        q = (b+k*.25) % 1.; cx, cy = 2+k*10+q*6, (1 if k % 2 else -1)*(5.2+1.8*np.sin(q*2*np.pi)); d = diamond(x, y, cx, cy, 2.2, 1.3); paint(out, (3, d < 1), (6, d < .45))
    return out


def dagger(x, y, beat):
    """A short blade in the shape of a bolt. The mage sends out two of them."""
    out = np.full(x.shape, -1); L = 25.0; tri = lambda v: 2*np.abs(v-np.floor(v+.5))-.5; b = beat/BEATS
    t = np.clip((x-2)/(L-2), 0, 1); c = 2.3*tri(x/9.+.1)*np.sin(np.pi*np.clip(t*1.05, 0, 1)); half = np.interp(t, [0, .15, .5, .8, 1], [2.3, 3.3, 2.9, 1.8, 0]); v = y-c; a = np.abs(v); m = (x > 2) & (x < L)
    # crackling light around the blade, different on every beat
    for k in range(3):
        off = 3.6+2.2*lattice(x*.55+k*9, np.full(x.shape, beat*3.7+k), 11); side = 1 if (k+beat) % 2 else -1; on = (x > 4+k*5+beat % 3) & (x < 13+k*5+beat % 3); d = np.abs(y-side*off); paint(out, (3, on & (d < .85)), (5, on & (d < .42)))
    paint(out, (0, m & (a < half+.75)), (0, (x >= L) & (x < L+1) & (a < .5)), (4, m & (a < half)), (2, m & (a < half-.75)), (1, m & (v > .4) & (a < half-.75)), (5, m & (v < 0) & (a > half-.8) & (a < half)))
    core = m & (a < .75) & (x < L-3); paint(out, (3, core), (6, core & (a < .45)), (6, m & (x > L-5) & (a < half)))
    # winged guard: two small bolts
    for s in (-1, 1):
        w = y*s; e = 1.6+w*.75-2.6*(w > 4)*1.; k = (w > 0) & (w < 8); wd = np.interp(w, [0, 4, 4.01, 8], [2.2, 1.2, 1.7, .1]); paint(out, (0, k & (np.abs(x-e) < wd+.75)), (4, k & (np.abs(x-e) < wd)), (6, k & (np.abs(x-e) < wd*.4)))
    g = (x > -7) & (x < 1); r = np.abs(y); paint(out, (0, g & (r < 1.75)), (2, g & (r < 1.2)), (1, g & (r < 1.2) & (np.floor((x+y)/1.3) % 2 == 0)))
    d = np.hypot(x+7.6, y); paint(out, (0, d < 2.3), (3, d < 1.7), (6, d < .8)); d = diamond(x, y, 1.6, 0, 2.7, 2.3); paint(out, (0, d < 1.3), (5, d < 1), (6, d < .5))
    return out


def hammer(x, y, beat):
    """A block of the mountain, banded in gold, on a thick haft."""
    out = np.full(x.shape, -1); a = np.abs(y); b = beat/BEATS; glow = .5+.5*np.sin(b*2*np.pi); X = 28.0
    hf = (x > -16) & (x < 24); paint(out, (0, hf & (a < 2.35)), (2, hf & (a < 1.75)), (3, hf & (a < 1.75) & (y < -.5)), (1, hf & (a < 1.75) & (y > .8)))
    wrap = hf & (x < 6) & (a < 1.75) & ((x+y*.9) % 3.2 < 1.3); out[wrap] = 1
    for c in (-15.5, 7, 16): z = np.abs(x-c); paint(out, (0, (z < 1.9) & (a < 3.1)), (4, (z < 1.3) & (a < 2.5)), (6, (z < 1.3) & (a < 2.5) & (y < -1.2)))
    d = np.hypot(x+18, y); paint(out, (0, d < 3.1), (4, d < 2.5), (3, (d < 2.5) & (y > .5)), (6, d < 1.))
    # the head: broad faces, cut corners, rough stone
    hw = np.interp(a, [0, 6.5, 7, 12.5, 14.6], [6.6, 6.0, 7.6, 7.6, 4.6]); z = np.abs(x-X); m = a < 14.6; rock = lattice(x*.42, y*.42, 21)+.5*lattice(x*.9, y*.9, 4)
    paint(out, (0, (a < 15.4) & (z < hw+.8)), (2, m & (z < hw)), (1, m & (z < hw) & (rock < .55)), (3, m & (z < hw) & (rock > .95)))
    paint(out, (3, m & (z < hw) & (x > X+hw-1.3)), (1, m & (z < hw) & (x < X-hw+1.2)), (4, m & (z < hw) & (x > X+hw-.7)))
    band = m & (z < hw) & (np.abs(a-8.1) < 1.15); paint(out, (0, m & (z < hw) & (np.abs(a-8.1) < 1.7)), (4, band), (5, band & (x > X+2)), (3, band & (x < X-4)))
    face = m & (z < hw) & (a > 13.2); paint(out, (3, face), (5, face & (a > 13.9)))
    # runes of molten gold, and the heart stone
    for s in (-1, 1): v = y*s-11; r = (np.abs(np.abs(v)-(x-X)*.35-.6) < .45) & (z < 4) & (np.abs(v) < 1.9); paint(out, (4 if glow < .4 else 5, r), (6, r & (glow > .75)))
    d = diamond(x, y, X, 0, 5., 4.6); paint(out, (0, d < 1.2), (4, d < 1), (3, (d < 1) & (y > 0)), (5, d < .62), (6, d < .3+.2*glow))
    cr = np.abs(a-4.4-1.2*np.sin(x*.9)) < .35; out[m & (z < hw-1) & cr & (a > 3.4)] = 5 if glow > .5 else 4
    top = (x > X+6) & (x < X+11) & (a < (X+11-x)*.62); paint(out, (0, (x > X+5.8) & (x < X+12.2) & (a < (X+12.2-x)*.66)), (4, top), (6, top & (y < 0) & (a < (X+11-x)*.3)))
    # stones it carries along
    for k in range(4):
        q = 2*np.pi*(b+k/4.); cx, cy = X-9-2.4*np.sin(q)-(k % 2)*4, (1 if k < 2 else -1)*(11.4+1.5*np.cos(q)); d = np.maximum(np.abs(x-cx)*.9+np.abs(y-cy)*.45, np.abs(y-cy)); paint(out, (0, d < 1.9), (2, d < 1.25), (4, (d < 1.25) & (y < cy)))
    return out


def bow(x, y, beat):
    """Two waves meeting at the grip. The string and the arrow are drawn live, because they move."""
    out = np.full(x.shape, -1); a = np.abs(y); b = beat/BEATS; ys = [0, 4, 9, 15, 19.5, 23.5]
    mid = np.interp(a, np.linspace(0, 23.5, 60), np.poly1d(np.polyfit(ys, [0, 1.9, 1.3, -3.4, -6.2, -4.4], 4))(np.linspace(0, 23.5, 60))); sl = np.interp(a, [0, 4, 9, 15, 19.5, 23.5], [.97, .99, .92, .78, .88, .86])
    w = np.interp(a, ys, [2.3, 3.0, 2.7, 2.1, 1.6, .5]); d = (x-mid)*sl; m = a < 23.5
    # spray thrown off the outer edge
    run = lattice(a*.38-beat*6/BEATS, np.sign(y)*5+0*x, 9, 6); crest = w+(.6+4.4*run**1.5)*np.sin(np.pi*np.clip(a/22., 0, 1)); f = m & (d > 0) & (d < crest) & (a > 3)
    paint(out, (0, m & (np.abs(d) < w+.75)), (2, f), (4, f & (d < w+(crest-w)*.62)), (5, f & (d < w+(crest-w)*.28)), (0, m & (np.abs(d) < w+.1)), (3, m & (np.abs(d) < w-.3)), (1, m & (d < -.2) & (np.abs(d) < w-.3)), (4, m & (d > w*.2) & (d < w-.3)))
    flow = m & (np.abs(d-.2) < .6) & (a > 4); paint(out, (4, flow), (6, flow & (((a*.22-b) % 1.) < .3)))
    for s in (-1, 1):
        for cy, r in ((8.2, 2.1), (23.2, 2.4)): cx = np.interp(cy, [8.2, 23.2], [1.6, -4.6]); q = np.hypot(x-cx, y*s-cy); paint(out, (0, q < r+.7), (3, q < r), (5, (q < r) & (y*s < cy)), (6, np.hypot(x-cx-.4, y*s-cy+.6) < r*.45))
        q = (b+(.5 if s > 0 else 0)) % 1.; e = np.hypot(x-5.5-3*q, y*s-13-5*q); paint(out, (4, e < 1.5*(1-q)+.5), (6, e < .6*(1-q)+.2))
    g = (a < 4.2) & (np.abs(x-.3) < 2.2); paint(out, (0, g), (2, (a < 4.2) & (np.abs(x-.3) < 1.6)), (4, (a < 4.2) & (np.abs(x-.3) < 1.6) & ((y+x*.5) % 2.2 < .8)))
    return out


SHAPES = dict(fire=greatsword, ice=spear, lightning=dagger, earth=hammer, water=bow)
SCALE = dict(fire=1., ice=1.14, lightning=1.3, earth=1., water=1.2)


def tile(shape, turn, beat, density):
    n = int(124*density); c = n//2; g = (np.arange(n*SUB)+.5)/SUB-c; X, Y = np.meshgrid(g, g); an = turn*np.pi*2/TURNS; u, v = np.cos(an), np.sin(an)
    X, Y = X/density/SCALE[shape], Y/density/SCALE[shape]; Y = Y/(1-.10*abs(v))                                             # lies slightly toward the ground when it points up or down
    ix = SHAPES[shape](X*u+Y*v, -X*v+Y*u, beat).reshape(n, SUB, n, SUB).transpose(0, 2, 1, 3).reshape(n, n, SUB*SUB)
    votes = np.stack([(ix == k).sum(2) for k in range(-1, 7)], 2).astype(float); votes[..., 1] *= 1.12; votes[..., 7] *= 1.25     # ink and highlights win close calls
    best = votes.argmax(2)-1; best[votes[..., 0] >= SUB*SUB*.5] = -1
    m = best >= 0; near = sum(np.roll(m, s, ax).astype(int) for s in (1, -1) for ax in (0, 1)); best[m & (near == 0)] = -1; return best


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("shapes", nargs="*"); ap.add_argument("--density", type=float, default=2); ap.add_argument("--preview"); A = ap.parse_args(); shapes = A.shapes or list(SHAPES)
    colours = {k: np.array([[int(c[i:i+2], 16) for i in (0, 2, 4)]+[255] for c in v.split()]+[[0]*4], np.uint8) for k, v in PALETTES.items()}
    if A.preview:
        rows = [np.hstack([colours[k][tile(k, h, b, A.density)] for h in (0, 5, 11, 16, 24, 32, 41, 48, 57)]) for k in shapes for b in (0, 2)]; im = Image.fromarray(np.vstack(rows)); bg = Image.new("RGBA", im.size, (214, 178, 120, 255)); bg.alpha_composite(im); bg.save(A.preview); return
    for shape in shapes:
        # shelf packing: every picture is trimmed, and its grip stays on a whole pixel
        W = 2048; x = y = shelf = 0; sheet = np.zeros((4096, W), int)-1; cells = []; c = int(124*A.density)//2
        for beat in range(BEATS):
            for turn in range(TURNS):
                t = tile(shape, turn, beat, A.density); ys, xs = np.nonzero(t >= 0); t = t[ys.min():ys.max()+1, xs.min():xs.max()+1]; h, w = t.shape; assert xs.min() > 0 and ys.min() > 0
                if x+w+1 > W: x, y, shelf = 0, y+shelf+1, 0
                sheet[y:y+h, x:x+w] = t; cells.append([x, y, w, h, int(xs.min())-c, int(ys.min())-c]); x += w+1; shelf = max(shelf, h)
        sheet = sheet[:y+shelf]; im = Image.fromarray(np.where(sheet < 0, 7, sheet).astype(np.uint8), "P"); im.putpalette(colours[shape][:, :3].ravel().tolist()); im.save(ROOT/f"floating_{shape}.png", transparency=7, optimize=True)
        (ROOT/f"floating_{shape}.json").write_text(json.dumps(dict(density=A.density, turns=TURNS, beats=BEATS, cells=cells), separators=(",", ":"))+"\n"); print("floating_"+shape, im.size)


if __name__ == "__main__": main()
