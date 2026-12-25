"""Choreography for every clip the arena plays. Each function returns poser.py poses. Hand targets are game cell pixels
(feet at 64, 108) and keep the reach the combat data was tuned for, so weapons, arrows and hits stay where they were."""
import json, math, re, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from scipy.interpolate import PchipInterpolator
from keys import FZ, FH, FP, TOE, BOB, TILT, SWING, keys

GAME = Path(__file__).resolve().parents[6]
DIRS = "E SE S SW W NW N NE".split()
COS = [round(math.cos(i*math.pi/4), 4) for i in range(8)]
SIN = [round(math.sin(i*math.pi/4), 4) for i in range(8)]
TAU = math.tau


def cell(p): return ((p[0]-64)*4+192, (p[1]-108)*4+388)


def right(i): return int(i >= 4)                    # which screen side her sword hand is on


# ---- walking and running --------------------------------------------------------------------------------------
STRIDE = 1.55


def swing_arm(i, k, s, s2, amp, bend, lift=0.):
    """Arm hanging from the shoulder, swung front to back in her own walking plane and seen from this view."""
    a, b = math.radians(amp*s), math.radians(bend+9*s2); f1, v1 = 55*math.sin(a), 55*(math.cos(a)-1); f2 = f1+38*math.sin(a+b); v2 = v1+38*(math.cos(a+b)-1)
    side = 2*k-1; lean = -side*(8.5-7*s)*abs(SIN[i])*(1 if SIN[i] > 0 else .6)
    p = lambda f, v, l: (COS[i]*f+l, .96*v+SIN[i]*f*.29-lift)
    return dict(elbow=p(f1, v1, lean*.55), hand=p(f2, v2, lean))


def own_left(i, k):                                   # is this screen side her left arm?
    return (k == 1) == (i in (0, 4) or SIN[i] > 0)


def walk(i, p, k=1., arms=True, extra=0.):
    leg = lambda q: (float(FZ(q))*STRIDE*k, float(FH(q))+3*(k > .9)*max(0, float(FH(q))) / 9, float(FP(q))*(.6+.4*k), float(TOE(q)))
    pose = dict(legs=(leg(p), leg(p+.5)), stance=0., drop=float(BOB(p))*1.25+extra+6, tilt=float(TILT(p)), w=TAU*p, lean=4)
    if arms and i in (2, 6):                              # seen end on a swing has no width: the hand ahead of her comes up and in, the one behind goes down and out
        def end_on(k_):
            q = p if own_left(i, k_) else p+.5; side = 2*k_-1; s, late = float(SWING(q)), float(SWING(q-.05)); return dict(elbow=(side*(3-2*s), -4-4*s), hand=(side*(3-9*late), -9-13*late))
        pose['arms'] = (end_on(0), end_on(1)); pose['tilt'] *= 1.5; pose['sway'] = 5.*(1 if SIN[i] > 0 else -1)*math.cos(TAU*(p-.12))
    elif arms: pose['arms'] = tuple(swing_arm(i, k_, float(SWING(p if own_left(i, k_) else p+.5)), float(SWING((p if own_left(i, k_) else p+.5)-.05)), *((34, 20) if i in (2, 6) else (24, 12))) for k_ in (0, 1))
    return pose


def cycle(v):
    """A track that repeats every step cycle: {part of the cycle: value}."""
    ts = sorted(v); f = PchipInterpolator(np.array([t+n for n in (-1, 0, 1) for t in ts]), np.array([v[t] for t in ts]*3, float)); return lambda p: float(f(p % 1))


# One leg of her run, from its own contact. The foot is down for .30 of the cycle and travels back exactly as fast as the ground (384 sheet
# pixels a cycle, 48 units), then she is in the air until the other foot lands at .50. The body is lowest just after contact and flies after push off.
GZ = cycle({0: 47, .1: 8.6, .2: -29.8, .3: -68, .38: -88, .5: -74, .62: -22, .75: 40, .86: 68, .94: 66})
GH = cycle({0: 0, .1: 0, .2: 0, .3: 4, .4: 28, .5: 46, .62: 50, .75: 36, .86: 20, .95: 5})
GP = cycle({0: 12, .06: 0, .2: -5, .3: -42, .42: -74, .55: -70, .7: -22, .86: 14})
GT = cycle({0: 1, .1: .1, .2: .2, .3: .9, .4: 1, .9: 1})
DIP = cycle({0: 10, .2: 21, .42: 10, .6: -2, .8: -11, .93: 0})                    # per step
TRAIL = cycle({0: .55, .2: .25, .45: .6, .7: 1.05, .9: .9})                       # hair lifts late: highest as she falls, lowest after the landing
TWIST = cycle({0: 1, .3: .1, .5: -1, .8: -.1})


def pump_arm(i, k, s, s2):
    """Her arm as she runs toward or away from the viewer: the fist rises to her breastbone in front and the elbow flares out behind.
    A swing seen end on has no width of its own, so these poses are set by eye instead of by the angle."""
    side = 2*k-1; t, h = (s+1)/2, (s2+1)/2; out = math.sin(math.pi*h)
    return dict(elbow=(side*(19-10*t), -17+3*t-5*out), hand=(side*(20-32*h), -30-34*h-5*out))


def run(i, p, k=1., arms=True, lean=8, extra=0., bow=13., pump=1., press=.97):
    depth = i in (2, 6); high = 1.35 if depth else 1.; leg = lambda q: (GZ(q)*k, GH(q)*k*high, GP(q), GT(q)); s = 2*p % 1
    pose = dict(legs=(leg(p), leg(p+.5)), stance=.12, drop=DIP(s)*k+4+extra, tilt=TWIST(p)*(2. if depth else .8), w=TAU*p, lean=lean, wave=1.9 if depth else 1.3,
                bow=0 if depth else (bow+2.5*math.cos(TAU*(s-.55)))*(.85 if i % 4 else 1), press=press if depth else 1., stream=TRAIL(s-.06)*k, sway=0.)
    if depth or i % 4: pose['sway'] = 9.*(1 if SIN[i] > 0 else -1)*math.cos(TAU*(p-.12))*(1 if depth else .5)       # over the foot that carries her
    if arms:
        at = lambda k_, late: float(SWING((p if own_left(i, k_) else p+.5)-late))*pump
        pose['arms'] = tuple(pump_arm(i, k_, at(k_, 0), at(k_, .07)) if depth else swing_arm(i, k_, at(k_, 0), at(k_, .07), 56, 84) for k_ in (0, 1))
        if i in (1, 3): pose['hide'] = tuple(k_ == int(i == 1) and at(k_, 0) < -.1 for k_ in (0, 1))        # the far fist passes behind her on its way back
    return pose


def blend(a, b, t):
    """Between two poses that both give their arms relative to rest."""
    z = lambda x: x if x is not None else dict(elbow=(0, 0), hand=(0, 0)); m = lambda u, v: tuple(np.array(u, float)*(1-t)+np.array(v, float)*t)
    out = {}
    for n, d in dict(stance=1., drop=0., lean=0., tilt=0., wave=1., bow=0., press=1., stream=0., sway=0.).items(): out[n] = a.get(n, d)*(1-t)+b.get(n, d)*t
    L = ((0, 0, 0, 1),)*2; out['legs'] = tuple(m(u, v) for u, v in zip(a.get('legs', L), b.get('legs', L))); out['w'] = b.get('w', 0)
    out['arms'] = tuple(dict(elbow=m(z(u)['elbow'], z(v)['elbow']), hand=m(z(u)['hand'], z(v)['hand'])) for u, v in zip(a.get('arms', (None, None)), b.get('arms', (None, None)))); return out


def lunge(i, fwd, back=None, lead=None, heel=0.):
    """Planted fighting stance. The lead leg is the one opposite the sword hand unless told otherwise."""
    back = fwd if back is None else back
    if i == 2: fwd, back = min(fwd, 36), back+max(0, fwd-36)*.5       # toward the camera there is only so much ground below her
    if i == 6: fwd, back = fwd+max(0, back-36)*.5, min(back, 36)
    f, b = (fwd, 0, 0, 1), (-back, 0, -heel, .5); return (f, b) if lead != 'right' else (b, f)


def back_arm(i, k, s): return swing_arm(i, k, s, s, 26, 18)


#         game tick: coil 0, 1 | dive 2-4 | (light) | reach 8-10 | plant 12 | slide to 19 | dash_end rises to 30
DODGE = dict(bow={0: 10, 1: 24, 2: 40, 3: 48, 4: 52, 8: 44, 10: 36, 12: 20, 14: 6, 17: -5, 20: -7, 25: -1, 30: 0},
             drop={0: 34, 1: 54, 2: 44, 3: 36, 4: 34, 8: 38, 10: 50, 12: 62, 14: 60, 17: 52, 20: 38, 24: 14, 27: 1, 30: 0},
             fwd={0: 14, 1: 22, 2: 64, 3: 84, 4: 92, 8: 92, 10: 90, 12: 92, 14: 84, 17: 70, 20: 52, 24: 22, 28: 3, 30: 0},
             lift={0: 0, 1: 4, 2: 14, 3: 18, 4: 18, 8: 14, 10: 5, 12: 0, 30: 0}, toe={0: 0, 2: 8, 4: 14, 8: 24, 10: 26, 12: 6, 14: 0, 30: 0},
             aft={0: 26, 1: 44, 2: 88, 3: 108, 4: 118, 8: 112, 10: 92, 12: 84, 14: 78, 17: 66, 20: 50, 24: 24, 28: 4, 30: 0}, kick={0: 0, 2: 2, 3: 16, 4: 30, 8: 36, 10: 16, 12: 2, 13: 0, 30: 0},
             near={0: -.3, 1: -1., 2: -1.35, 4: -1.5, 8: -1.4, 10: -.9, 12: .3, 14: .9, 17: .7, 20: .35, 26: 0, 30: 0}, far={0: .5, 1: -.2, 2: -1., 4: -1.4, 8: -1.5, 10: -1.6, 12: -1.7, 14: -1.5, 17: -1., 20: -.6, 26: -.1, 30: 0},
             stream={0: 0, 1: .3, 2: 1, 4: 1.6, 8: 1.6, 10: 1.3, 12: .7, 14: .1, 16: -.5, 19: -.35, 23: .15, 27: 0, 30: 0}, wave={0: 1.2, 3: 2, 10: 2.2, 14: 2.6, 20: 1.8, 30: .8})


def dodge(i, t):
    """One unbroken movement: she winds up, throws herself forward, and rides the landing out in a low slide."""
    q = {k: float(track(v, t)) for k, v in DODGE.items()}; depth = i in (2, 6); toward = SIN[i]; tip = max(q['bow'], 0)/50; rise = float(np.clip((t-18)/12, 0, 1))
    if i % 4: q['aft'], q['kick'] = q['aft']*.62, q['kick']*.8+6*tip                      # seen at an angle, her trailing leg must not fold away behind the other
    if i == 2: q['fwd'], q['aft'], q['kick'] = q['fwd']*.45, q['aft']*.3, q['kick']*.3
    if i == 6: q['fwd'], q['aft'] = q['fwd']*.9, q['aft']*.6
    near, far = q['near'], q['far']; arms = [None, None]
    if depth:
        for k, s in ((0, near), (1, far)): side = 2*k-1; out = min(abs(s), 1.6); arms[k] = dict(elbow=(side*(4+15*out), -15*out*out), hand=(side*(5+30*out), -30*out*out))       # flung out to her sides, clear of her face
    elif i % 4: k = int(COS[i] < 0); back = min(far, near, 0); arms[k] = swing_arm(i, k, back, back, 40, 16); arms[1-k] = swing_arm(i, 1-k, .75*abs(back), .5, 40, 30)      # one trails and one leads, so neither crosses her chest
    else: k = int(i == 4); arms[k] = swing_arm(i, k, near, near, 34, 26); arms[1-k] = swing_arm(i, 1-k, far, far, 34, 26)
    return dict(legs=((q['fwd'], q['lift'], q['toe'], 1), (-q['aft'], q['kick'], -.6*q['aft'], .8)), stance=max(rise, .5 if depth else 0), drop=q['drop'], lean=.35*q['bow'],
                bow=q['bow']*(.28 if depth else .85 if i % 4 else 1), press=1-tip*(.3 if toward > .9 else .12 if toward < -.5 else 0), stream=q['stream'], tilt=.8*tip*depth, w=1.2+.42*t, wave=q['wave'], arms=tuple(arms))


def body(i, f, n, name):
    t = f/max(n-1, 1); u = f/n; w = TAU*u
    if name == 'idle':                                    # she breathes in quicker than out; her shoulders lead, her knees give a little as the air leaves, and the hair never stops
        q = cycle({0: 0, .16: .55, .36: 1.2, .46: 1.25, .7: .45, .88: .02}); return dict(w=w, breath=q(u), drop=3.*(1-q(u)/1.25), wave=.8, blink=f in (8, 9))
    if name == 'walk': return walk(i, u)
    if name == 'run': return run(i, u)
    if name == 'sprint': return run(i, u, 1., lean=12, extra=5, bow=25., pump=1.22, press=.93)
    if name in ('dash', 'dash_end'): return dodge(i, f if name == 'dash' else 20+f*1.25)
    if name == 'start': return blend(dict(drop=8), {**walk(i, .03+f*.055), 'bow': 0 if i in (2, 6) else 5.}, (f+1.4)/4.4)
    if name == 'run_start': return blend(dict(drop=19, lean=4, bow=0 if i in (2, 6) else 9), run(i, .05+f*.065, .9, lean=12, bow=19.), (f+1.4)/4.4)       # she falls into the run: the body goes first and the hair is late
    if name in ('turn', 'run_turn'):                      # she was going the other way: the foot behind her stops that, her hips sink, and she drives off it into the new stride. The hair comes round last.
        hard = 1. if name == 'run_turn' else .55; brace = dict(legs=((14*hard, 0, 0, 1), (-62*hard, 0, -34*hard, .5))[::-1 if i in (3, 7) else 1], stance=1-.7*hard, drop=(52 if i == 2 else 36)*hard, lean=5*hard, bow=0 if i in (2, 6) else 17*hard, press=1-.05*hard*(i in (2, 6)), sway=0, w=0., arms=(back_arm(i, 0, 1.1*hard), back_arm(i, 1, -.8*hard)))
        on = run(i, .03+f*.055, .9, lean=12, bow=19.) if hard == 1 else {**walk(i, .02+f*.05), 'bow': 0 if i in (2, 6) else 5.}
        return {**blend(brace, on, [0, .16, .45, .78, 1][f]), 'stream': [-.7, -.35, .5, 1, .8][f]*hard, 'wave': 1.8}
    if name in ('stop', 'run_stop'):
        a = [1, .85, .55, .25, .06][f]; hard = 1. if name == 'run_stop' else .5; tip = ([5, -9, -9, -5, -1] if hard == 1 else [-3, -5, -4, -2, 0])[f]*(1 if i % 4 == 0 else .8)       # heels in, weight back, and what trailed behind her swings past
        return dict(legs=((26*a+36*a*hard, 0, 17*a, 1), (-30*a, 0, -24*a, .5))[::-1 if i in (3, 7) else 1], stance=1-.8*a, drop=[24, 26, 18, 8, 2][f]*(.4+.6*hard), lean=-9*a*(hard < 1 or f > 0), bow=0 if i in (2, 6) else tip, stream=[.8, .35, -.3, -.45, -.12][f]*hard, tilt=.5*a, w=2+f*.5, wave=1.5,
                    arms=(back_arm(i, 0, .9*a), back_arm(i, 1, (.55-1.1*(hard == 1 and f == 0))*a)))
    raise KeyError(name)


# ---- hands measured from the combat data ------------------------------------------------------------------------
CATALOG = GAME/"assets/vfx/mayhem/directional"
BOW = json.loads((CATALOG/"FFF_bow.json").read_text()); SWORD = json.loads((CATALOG/"FFF_sword.json").read_text())
TRACKS = {n: [tuple(map(float, v.split(","))) for v in re.findall(r"Vector4\(([^)]+)\)", b)] for n, b in re.findall(r'&"([^"]+)": \[([^\]]+)\]', (GAME/"scripts/player/sword_anchors.gd").read_text())}


def relative(p, o=(0, 0)): return (64+2*(p[0]-o[0]), 108+2*(p[1]-o[1]))


def grip(name, i, f):
    d = DIRS[i]
    if i not in (0, 4):
        south = i < 4; d = "S" if south else "N"; x = TRACKS[name+"_"+d][f][0]
        if (south if name == "magic_spin" else (x < 0) != south): d = "SW" if south else "NE"
    return relative(TRACKS[name+"_"+d][f])


def weapon(i, f, n, name):
    """Returns the pose, the view it is seen from, and which hand holds the item."""
    t = f/(n-1); p = math.sin(t*math.pi); w = TAU*t; d = i; arm = right(d); other = None; pose = {}
    if name in ("charge", "charge_walk"):
        pos = grip("magic_spin", i, 0); pose = walk(i, f/n, .75, False, 10) if name == "charge_walk" else dict(legs=lunge(i, 20, 26, heel=8), stance=.7, drop=17+1.5*math.sin(w), w=w, lean=-4)
    elif name == "imbue_sword":
        data = SWORD[DIRS[i]+"/infuse"]; pos = relative(data["anchors_per_frame"]["sword_grip"][f*2], data["anchors"]["caster_feet"]); pos = (128-pos[0], pos[1]) if i in (1, 2, 5, 6) else pos
        other = (64+(-1 if arm else 1)*(16-9*p), 72-19*p); pose = dict(legs=lunge(i, 10), stance=.9, drop=6*p, w=w, breath=p)
    elif name.startswith("magic_slash") or name in ("attack", "spin", "magic_spin"):
        spin = name in ("spin", "magic_spin"); src = "magic_spin" if spin else "magic_slash_1" if name == "attack" else name; ix = round(t*21) if name == "spin" else round(t*13) if name == "attack" else f; pos = grip(src, i, ix)
        if spin: d = (i+round(8*max(0, min(1, (t-.09)/.81)))) % 8; arm = right(d)
        other = (64+(-1 if arm else 1)*(15+8*p), 74-14*p); pose = dict(legs=lunge(d, 12+30*p, 14+30*p, heel=30*p), stance=.8-.4*p, drop=5+15*p, lean=26*p-8*math.sin(2*t*math.pi), w=w, wave=1.5)
    elif name in ("magic_bow", "imbue_bow", "bow"):
        arm = 1-right(i); data = BOW[DIRS[i]+"/charge"]["anchors"]; pos = relative(data["bow_hand"], data["caster_feet"]); ix = [1, 1, 2, 2, 2, 1][f] if name == "imbue_bow" else round(t*3); dr = [.05, .5, 1, .21][ix]
        other = (64-COS[i]*12*dr+(1 if arm == 0 else -1)*5, 62-dr*13+SIN[i]*4); pose = dict(legs=lunge(i, 22, 22, heel=6), stance=.7, drop=9, lean=-6*dr, w=w)
    else:
        arm = 1-right(i); tr = {"shield": t, "shield_lower": 1-t, "parry": 1+.4*p, "shield_hit": 1-.32*p}.get(name, 1); pos = (64+18*COS[i]*tr, 62+16*(1-tr)+11*SIN[i]*tr); lean = (tr-1)*26
        pose = walk(i, f/n, .7, False, 10) if name == "shield_walk" else dict(legs=lunge(i, 18*min(tr, 1), 26*min(tr, 1), heel=8), stance=.75, drop=15*min(tr, 1), w=w); pose['lean'] = lean+4
    hands = [None, None]; hands[arm] = cell(pos)
    if other: hands[1-arm] = cell(other)
    elif 'legs' in pose: hands[1-arm] = back_arm(d, 1-arm, -.5)
    pose['arms'] = tuple(hands); return pose, d, arm


#             frame at 36 a second: thrown out at once, past the pose by frame 1, held to 4, then given back
THRUST = dict(reach={0: .8, 1: 1.12, 2: 1.1, 4: 1, 7: .9, 9: .6, 11: .25}, up={0: 1, 7: 1, 11: 0}, bow={0: 9, 1: 17, 2: 15, 4: 9, 7: 5, 9: 2, 11: 0}, drop={0: 18, 1: 29, 2: 28, 4: 23, 7: 18, 11: 5},
              step={0: 34, 1: 62, 4: 60, 7: 48, 9: 26, 11: 6}, off={0: .7, 1: 1.25, 3: 1.4, 7: 1, 11: .1}, stream={0: 0, 1: .5, 2: 1, 4: .7, 7: -.25, 9: -.3, 11: 0}, wave={0: 1.2, 2: 2.2, 7: 1.5, 11: 1})


#            frame at 30 a second
BURST = dict(up={0: .35, 1: .85, 2: 1.05, 3: 1, 6: .9, 8: .45, 10: .1, 13: 0}, out={0: .2, 1: .8, 2: 1.1, 3: 1, 6: 1.05, 8: 1, 10: .5, 13: 0}, drop={0: 30, 1: 8, 2: -5, 3: -4, 5: 0, 8: 20, 9: 21, 11: 10, 13: 2},
             bow={0: 14, 1: -8, 2: -17, 3: -16, 6: -9, 8: 8, 9: 9, 11: 3, 13: 0}, step={0: 26, 2: 20, 6: 22, 9: 24, 13: 4}, stream={0: 0, 1: .2, 2: .7, 4: 1.1, 6: .5, 8: -.4, 10: -.2, 13: 0}, wave={0: 1.2, 2: 2.2, 6: 1.8, 13: 1})

#           the hand goes up to gather magic (from standing), and calls one more element (from the gathered stance)
LIFT = dict(up={0: .1, .25: -.05, .6: 1.12, .8: 1.05, 1: 1}, drop={0: 12, .25: 25, .6: 8, .8: 14, 1: 17}, bow={0: 5, .25: 12, .6: -12, .8: -8, 1: -6}, step={0: 16, .4: 34, 1: 34}, stream={0: 0, .25: .2, .6: -.3, .8: .5, 1: .3}, wave={0: 1.2, .6: 2, 1: 1.6})
CALL = dict(up={0: .55, .15: .25, .45: 1.25, .65: 1.15, 1: 1}, drop={0: 24, .15: 28, .45: 3, .65: 9, 1: 17}, bow={0: 6, .15: 10, .45: -15, .65: -11, 1: -6}, step={0: 36, .45: 32, 1: 34}, stream={0: .2, .15: .1, .45: -.4, .65: .7, 1: .3}, wave={0: 1.7, .45: 2.3, 1: 1.6})


FALL = dict(hit={0: 1, .08: 1, .22: .3, .34: 0, 1: 0}, one={0: 0, .12: 0, .34: 1, 1: 1}, two={0: 0, .26: 0, .42: 1, 1: 1}, land={0: 0, .4: 0, .45: 7, .54: 0, 1: 0}, bow={0: -16, .08: -22, .24: -8, .42: 10, .5: 5, .58: 12, .76: 52, .84: 60, .91: 55, 1: 57},
            look={0: -.4, .15: -.4, .4: .1, .6: -.1, .8: -.4, 1: -.4}, stream={0: -.5, .1: -.6, .3: .3, .42: -.4, .6: .1, .72: .4, .84: -.4, 1: -.5}, limp={0: 0, .6: 0, .72: -6, .8: 10, .88: 38, .94: 52, 1: 48})


def flung(i, k, s):
    """The free arm, thrown back as the other goes out."""
    if i not in (2, 6): return swing_arm(i, k, -s, -s*.6, 44, 20)
    side = 2*k-1; return dict(elbow=(side*20*s, -10*s), hand=(side*(32 if i == 2 else 42)*s, -20*s))


def gesture(i, f, n, name):
    t = f/(n-1); p = math.sin(t*math.pi); k = right(i); sg = 1 if k else -1; dx, dy = COS[i], SIN[i]; w = TAU*t; opened = True; both = None
    if name.startswith('cast') or name == 'hook': k = {1: 1, 5: 0}.get(i, k); sg = 1 if k else -1      # reach with the arm nearest the target
    if name in ("death", "respawn"):          # struck, her knees go, she lands on them, and only then does the rest of her fold
        g = t if name == "death" else 1-t; q = {j: float(track(v, g)) for j, v in FALL.items()}; one, two, hit = q['one'], q['two'], q['hit']; depth = i in (2, 6)
        legs = ((26*one-86*two, 6*two, -76*two, 1), (-20*hit-52*one-8*two, 6*one, -64*one-12*two, .8)); limp = max(q['bow'], 0)/60
        arms = tuple(swing_arm(i, j, 1.1*hit+limp*(1 if not depth else .1)-.12*two, -.3*(1-limp), 60, 14+20*hit, 10*hit) for j in (0, 1))
        if depth:                             # seen end on, a fold is a body that gets shorter over her knees, with one hand down to hold it
            down = lambda j, o: dict(elbow=((2*j-1)*(10+8*limp)*o, 6*limp*o), hand=((2*j-1)*((20 if i == 2 else 26)*o), (40 if j == k else 6)*limp*o)); arms = tuple({a: tuple(np.array(arms[j][a])*(1-limp)+np.array(down(j, 1)[a])*limp) for a in ('elbow', 'hand')} for j in (0, 1))
            j = 1; o = 1; wide = lambda s_, up: dict(elbow=(s_*17*hit, -(26 if up else 3)*hit), hand=(s_*(44 if up else 36)*hit, -(74 if up else 12)*hit)); fling = lambda r, q: {a: tuple(np.array(r[a], float)*(1-hit)+np.array(q[a])) for a in r}      # the blow knocks her off balance: one arm flies up, the other out, and her weight goes over one foot
            arms = tuple(fling(arms[q_], wide(2*q_-1, q_ == j)) for q_ in (0, 1)); off = tuple(np.array(v_) for v_ in legs); stagger = [np.array((-34*hit, 0, -14*hit, 0)), np.array((26*hit, 7*hit, 14*hit, 0))]; legs = tuple(tuple(u+v_) for u, v_ in zip(off, stagger[::1 if j else -1]))
        else: o = 0
        return dict(tilt=1.1*hit*o*(1 if i == 2 else -1), sway=-17*hit*o, legs=legs, stance=1-.45*one-.35*hit*depth-(.45*two if i == 2 else 0), drop=54*one+(40 if i == 2 else 26)*two+q['land']+15*hit*depth, lean=-14*hit+8*one, limp=q['limp']*(.35 if depth else .6 if i % 4 else 1), bow=-8*hit*o*depth+q['bow']*(-.2*SIN[i] if depth else .9 if i % 4 else 1), press=1-(.0078 if i == 2 else .0068)*max(q['bow'], 0)*depth, look=q['look']*(1 if not depth else 1.5), stream=q['stream'],
                    w=w*.6, wave=1+hit, blink=g > .05, arms=arms), i, k
    if name == "hurt":                        # the first frame is already the blow; the rest is getting over it
        a = [1, 1, .92, .76, .54, .32, .14, .03][f]; late = [1, .9, .5, 0, -.35, -.4, -.2, 0][f]; depth = i in (2, 6)
        return dict(legs=((26*a, 8*a*(f < 3), 18*a, 1), (-58*a, 0, -24*a, .5))[::-1 if i in (3, 7) else 1], stance=1-.6*a, drop=(34 if depth else 22)*a, lean=-20*a, bow=9*SIN[i]*a if depth else -20*a*(.8 if i % 4 else 1), press=1-.05*a*depth, look=.35-.9*a, stream=-.55*late, tilt=.9*a*depth, w=1+.7*f, wave=1.8,
                    blink=f < 5, sway=(16*SIN[i]*a if depth else 0), arms=(dict(elbow=(-22*a, -8*a), hand=(-46*a, -26*a)), dict(elbow=(20*a, -14*a), hand=(40*a, -50*a))) if depth else (swing_arm(i, 0, 1.35*a, .4, 46, 34, 6*a), swing_arm(i, 1, 1.05*a, .4, 46, 48, 6*a))), i, k
    if name == "item_get": x, y = 64+sg*(17-5*t), 70-44*t; both = (128-x, y); pose = dict(breath=t, w=w)
    elif name == "self_shock": x, y = 64+sg*(22+4*(f % 2)), 52+8*(f % 2); both = (128-x, y+4); pose = dict(legs=((12, 0, 0, 1), (-14, 0, -10, .5)), drop=12+4*(f % 2), lean=12*(-1)**f, w=w*2, wave=2.)
    elif name == "cast_area":                 # it bursts from her as the button goes down: out of a crouch she throws arms and chest open, hangs there, and drops back into her knees
        q = {j: float(track(v, f)) for j, v in BURST.items()}; depth = i in (2, 6); a = q['up']; x, y = 64+sg*(15+13*q['out']), 76-44*a+q['drop']*.2; both = (128-x+(sg*7 if i in (5, 7) else 0), y+3)      # from behind, the far hand stays hidden instead of showing a scrap
        pose = dict(legs=lunge(i, q['step'], q['step']*.9, lead='right' if i in (3, 7) else None, heel=.5*q['step']), stance=1-.006*q['step'], drop=q['drop'], bow=0 if depth else q['bow']*(.8 if i % 4 else 1), press=1+.002*q['bow']*(i == 2), breath=max(a, 0), look=.35, stream=q['stream'], w=.7*f, wave=q['wave'])
    elif name in ("cast_raise", "cast_charge", "cast_queue"):
        # one planted stance for all three: she sinks and draws the hand in, drives it up out of her knees, then stands under the gathered magic
        swell = math.sin(TAU*f/n); q = dict(up=1+.05*swell, drop=17-3.5*swell, bow=-6-1.5*swell, step=34, stream=.25+.12*math.sin(TAU*f/n-1.2), wave=1.6) if name == "cast_charge" else {j: float(track(v, t)) for j, v in (LIFT if name == "cast_raise" else CALL).items()}
        if i % 4 == 0: k = 1-k                # from the side it is the arm nearest the viewer: the far one would seem to grow out of her neck
        depth = i in (2, 6); a = q['up']; x, y = (64+dx*(18+6*a), 78-32*a+.2*q['drop']) if i % 4 == 0 else (64+sg*(17+7*a), 78-34*a+.2*q['drop']); w = TAU*f/n if name == "cast_charge" else t*3
        pose = dict(legs=lunge(i, q['step'], q['step']*.8, lead='right' if i in (3, 7) else None, heel=.4*q['step']), stance=1-.007*q['step'], drop=q['drop'], bow=sg*.35*q['bow'] if depth else q['bow']*(.85 if i % 4 else 1), press=1-.004*max(q['bow'], 0)*depth,
                    breath=max(a-.3, 0), look=.3*a, stream=q['stream'], w=w, wave=q['wave'])
    elif name in ("cast_forward", "cast_hold"):          # the spell leaves with the button, so there is no wind up: she snaps past the pose, settles, and lets it go
        q = {j: float(track(v, f if name == "cast_forward" else 7)) for j, v in THRUST.items()}; depth = i in (2, 6); th = q['reach']; sway = .3*math.sin(TAU*f/n) if name == "cast_hold" else 0
        if i % 4 == 0: k = 1-k                # as above
        x = 64+dx*28*th+sg*8*abs(dy); y = 56+dy*15*th+sway*3; x, y = (64+sg*(13-7*th), 76-3*th) if i == 2 else (64+sg*19, 78-36*th) if i == 6 else (x, y); y += (1-min(q['up'], 1))*12*(i != 2)
        pose = dict(legs=lunge(i, q['step'], q['step']*.8, lead='right' if i in (3, 7) else None, heel=.42*q['step']), stance=1-.0085*q['step'], drop=q['drop']*(.7 if i == 2 else 1)+sway*4, lean=.35*q['bow'], bow=sg*.3*q['bow'] if depth else q['bow']*(.85 if i % 4 else 1),
                    press=1-.007*q['bow'] if i == 2 else 1, stream=q['stream'], w=w if name == "cast_hold" else .8*f, wave=q['wave'])
    elif name in ("hook", "push"):
        th = [.6, 1, 1, .84][f] if name == "hook" else .86+.08*math.cos(2.4*f); x = 64+dx*28*th+sg*8*abs(dy); y = 56+dy*15*th; x, y = (64+sg*12, 54+11*th) if i == 2 else (x, y); opened = name != "hook"
        pose = dict(legs=lunge(i, 34*th, 34*th, heel=18*th), stance=.55, drop=15*th, lean=16*th, w=w, wave=1.5)
        if name == "push": pose = walk(i, f/n, .6, False, 14); pose['lean'] = 26; both = (x-sg*16*abs(dy), y-2) if abs(dy) > .1 else (x-2*dx, y-5)
    else: raise KeyError(name)
    hands = [None, None]; hands[k] = cell((x, y)); hands[1-k] = cell(both) if both else flung(i, 1-k, q['off']) if name in ("cast_forward", "cast_hold") else flung(i, 1-k, .35+.45*q['up']) if name in ("cast_raise", "cast_charge", "cast_queue") else back_arm(i, 1-k, -.7 if name == "hook" else -.2)
    if i == 2 and name in ("cast_forward", "cast_hold"):      # palms to the viewer, on both sides of where the spell leaves her
        for j in (0, 1): o = 2*j-1; hands[j] = (cell((64+o*(19+3*th), 73-3*th)), cell((64+o*(17-4*th), 78-14*th+(o == sg))))
    pose['arms'] = tuple(hands); pose['open'] = tuple(opened and (q == k or both is not None or i == 2 and name in ("cast_forward", "cast_hold")) for q in (0, 1)); return pose, i, k


# ---- weapons that fight on their own ------------------------------------------------------------------------------
# She never holds these. Each clip is a short dance phrase: the hand leads, the weapon (conjured_blade.gd) follows the same arc,
# and hair, scarf and off hand settle last. A track is {time: value}; hands are (ahead of her, toward her right, height) in cell pixels.
GESTURE_FRAMES = dict(fire=dict(strike1=16, strike2=18, strike3=20, dash_strike=14, release=20, summon=12, charge=10, charge_walk=16),
                      ice=dict(strike1=14, strike2=14, strike3=18, dash_strike=12, release=18, summon=12, charge=10, charge_walk=16),
                      lightning=dict(strike1=12, strike2=12, strike3=12, strike4=16, dash_strike=10, release=14, summon=12, charge=8, charge_walk=16),
                      earth=dict(strike1=18, strike2=18, strike3=20, dash_strike=16, release=22, summon=12, charge=10, charge_walk=16),
                      water=dict(strike1=14, strike2=14, strike3=16, dash_strike=12, release=18, summon=12, charge=10, charge_walk=16))


def track(keys_, t):
    ts = sorted(keys_); return PchipInterpolator(ts, np.array([keys_[k] for k in ts], float))(np.clip(t, ts[0], ts[-1]))


#           a full turn: she coils, tips into it, and hair and scarf stream out behind and swing past when she stops
SPIN = dict(bow={0: 3, .12: -7, .3: 30, .62: 26, .8: 8, .92: -3, 1: 0}, fly={0: 0, .16: 0, .32: .9, .6: 1.25, .78: .5, .88: -.35, 1: 0})

FIRE = {
    # wound up to her left, she steps in and her whole body opens to the right, palm out, as if drawing a curtain
    'strike1': dict(lead={0: (6, -4, 6), .115: (4, -12, 1), .2: (33, 7, -9), .27: (31, 14, -8), .34: (22, 30, -6), .45: (9, 37, -5), .62: (-4, 36, 0), .82: (0, 24, 8), 1: (2, 11, 13)},
                    off={0: (3, -11, 13), .115: (-11, -17, 9), .24: (-13, -24, 13), .4: (-17, -25, 11), .66: (-12, -22, 12), 1: (0, -11, 14)},
                    lean={0: 2, .115: -10, .21: 20, .36: 17, .6: 9, 1: 2}, drop={0: 6, .1: 20, .21: 28, .45: 25, .7: 11, 1: 5}, step={0: .3, .1: .35, .2: 1.7, .5: 1.6, .76: .7, 1: .25}, turn={0: 0, 1: 0}, wave={0: 1, .3: 2.1, 1: 1.1},
                    bow={0: 4, .115: -11, .2: 23, .34: 20, .58: 8, .8: -2, 1: 0}, roll={0: 0, .115: -9, .3: 10, .6: 8, .85: 0, 1: 0}, twist={0: 0, .04: -1, .15: -1, .19: 0, .26: 0, .31: 1, .6: 1, .72: 0, 1: 0},
                    S=dict(lead={0: (6, -4, 6), .115: (4, -15, 0), .2: (19, 15, 9), .27: (17, 29, 1), .34: (12, 36, -3), .5: (6, 37, -4), .66: (0, 33, 1), .82: (0, 24, 8), 1: (2, 11, 13)}, drop={0: 6, .1: 20, .21: 38, .45: 34, .7: 14, 1: 5}),
                    # away to the left her own body would hide the swept arm, so it stays out ahead of her
                    NW=dict(lead={0: (6, -4, 6), .115: (4, -12, 1), .2: (33, 7, -9), .3: (36, 0, -8), .42: (35, -5, -5), .56: (30, -8, 0), .74: (17, -3, 6), 1: (2, 11, 13)}),
                    N=dict(lead={0: (6, -4, 6), .115: (4, 10, 4), .2: (30, 27, -9), .27: (27, 31, -5), .34: (20, 34, -2), .5: (9, 37, -3), .66: (0, 35, 0), .82: (0, 24, 8), 1: (2, 11, 13)}, drop={0: 6, .1: 22, .21: 36, .45: 30, .7: 13, 1: 5})),
    # she turns once on the ball of her foot, low, arms out, and the weapon circles with her
    'strike2': dict(lead={0: (0, 30, 1), .14: (4, 33, -8), .26: (30, 14, -12), .44: (24, 24, -12), .62: (26, 26, -13), .78: (20, 20, -8), 1: (3, 11, 13)},
                    off={0: (2, -12, 12), .16: (12, -22, -2), .34: (-20, -26, -8), .6: (-22, -27, -7), .8: (-12, -20, 3), 1: (0, -11, 14)},
                    lean={0: 4, .14: -4, .32: 10, .6: 2, 1: 2}, drop={0: 9, .12: 25, .3: 24, .5: 16, .64: 17, .82: 24, 1: 6}, step={0: .4, .14: .7, .34: 1.5, .62: 1.4, .84: .9, 1: .3}, turn={0: 0, .16: 0, .74: -8, 1: -8}, wave={0: 1.2, .4: 2.4, .8: 1.8, 1: 1.1}, **SPIN),
    # both hands lift the weapon high, hang for a beat, then bring it down
    'strike3': dict(lead={0: (5, 9, 6), .16: (9, 20, -16), .31: (15, 19, -33), .41: (33, 4, -8), .52: (31, 10, 6), .74: (17, 19, 9), 1: (3, 11, 13)},
                    off={0: (5, -9, 6), .19: (9, -20, -14), .33: (12, -19, -30), .43: (26, -10, -2), .55: (12, -24, 5), .78: (0, -21, 9), 1: (2, -11, 13)},
                    lean={0: 2, .16: -5, .31: -15, .43: 24, .56: 21, .8: 9, 1: 2}, drop={0: 6, .16: 12, .31: 1, .43: 25, .56: 27, .8: 13, 1: 5}, step={0: .2, .2: .15, .31: .2, .43: 1.2, .7: 1.15, 1: .3}, turn={0: 0, 1: 0}, wave={0: 1, .3: 1.6, .5: 2.6, 1: 1.2},
                    S=dict(lead={0: (5, 9, 6), .16: (9, 20, -16), .31: (14, 19, -33), .37: (18, 12, -12), .42: (20, 5, 14), .55: (20, 6, 15), .74: (12, 14, 12), 1: (3, 11, 13)}, off={0: (5, -9, 6), .19: (9, -20, -14), .32: (12, -19, -31), .38: (4, -26, -14), .43: (-14, -27, 0), .56: (-14, -26, 4), .76: (-4, -19, 11), 1: (2, -11, 13)},
                           drop={0: 6, .16: 14, .31: -2, .43: 44, .56: 46, .8: 20, 1: 5}),
                    N=dict(lead={0: (5, 9, 6), .16: (9, 20, -16), .31: (15, 21, -33), .36: (24, 21, -14), .42: (24, 21, 15), .56: (22, 22, 19), .74: (12, 20, 12), 1: (3, 11, 13)}, off={0: (5, -9, 6), .19: (9, -20, -14), .33: (12, -21, -32), .38: (24, -21, -12), .44: (24, -21, 16), .57: (22, -22, 20), .78: (6, -21, 12), 1: (2, -11, 13)},
                           drop={0: 6, .16: 14, .31: -2, .43: 42, .56: 44, .8: 18, 1: 5}, step={0: .2, .2: .15, .31: .2, .43: 1.9, .7: 1.7, 1: .3})),
    # out of a dodge: one hand sends the weapon ahead like a thrown spear
    'dash_strike': dict(lead={0: (-6, 13, 5), .12: (-9, 14, 7), .17: (0, 13, 3), .28: (38, 2, -10), .5: (37, 3, -10), .78: (17, 10, 3), 1: (4, 11, 13)},
                    off={0: (-8, -12, 6), .26: (-32, -14, -4), .36: (-31, -15, 0), .56: (-22, -15, 8), .78: (-9, -13, 13), 1: (0, -11, 14)},
                    lean={0: 22, .28: 24, .52: 18, 1: 3}, drop={0: 24, .28: 22, .55: 17, 1: 6}, step={0: 1.1, .3: 1.3, .56: 1.1, 1: .3}, turn={0: 0, 1: 0}, wave={0: 1.9, .3: 2.4, 1: 1.2}),
    # the raised hand falls and points; the weapon dives into the ground ahead of her
    'release': dict(lead={0: (12, 16, -30), .15: (8, 18, -34), .34: (26, 6, -20), .44: (35, 3, 2), .66: (33, 4, 3), .84: (15, 9, 8), 1: (3, 11, 13)},
                    off={0: (6, -14, 4), .2: (4, -15, -10), .42: (-26, -22, -8), .68: (-22, -20, 0), 1: (0, -11, 14)},
                    lean={0: -7, .15: -13, .42: 24, .68: 20, 1: 3}, drop={0: 14, .15: 5, .43: 27, .68: 26, 1: 6}, step={0: .6, .18: .5, .43: 1.25, .7: 1.2, 1: .3}, turn={0: 0, 1: 0}, wave={0: 1.6, .45: 2.7, 1: 1.2}),
    # choosing a weapon: a small turn of the wrist
    'summon': dict(lead={0: (3, 11, 13), .18: (5, 14, 15), .4: (16, 22, -10), .58: (16, 26, -25), .78: (15, 23, -17), 1: (3, 12, 12)}, off={0: (0, -11, 14), .18: (7, -13, 9), .5: (-14, -20, 4), .75: (-12, -19, 7), 1: (0, -11, 14)},
                    lean={0: 2, .18: 11, .55: -10, .78: -6, 1: 1}, drop={0: 6, .18: 21, .55: -1, .78: 8, 1: 5}, step={0: .25, .2: .8, .7: .8, 1: .25}, turn={0: 0, 1: 0}, wave={0: 1, .5: 1.7, 1: 1}),
    # gathering heat: the hand climbs and stays, open, under the hovering weapon
    'charge': dict(lead={0: (5, 14, 4), .5: (11, 17, -18), 1: (12, 16, -30)}, off={0: (3, -12, 11), .6: (6, -15, 6), 1: (6, -14, 4)},
                    lean={0: 2, 1: -7}, drop={0: 6, .4: 15, 1: 14}, step={0: .3, 1: .6}, turn={0: 0, 1: 0}, wave={0: 1, 1: 1.6}),
}

STILL = {0: 0, 1: 0}
FLIPS = {(1, 2), (2, 1), (2, 3), (3, 2), (5, 6), (6, 5)}      # neighbouring views whose hair or scarf blows to the other side: swapping between them reads as a jump
# The spear darts. She sends it with two fingers, one straight line from shoulder to fingertip, and stands tall and cold.
ICE = {
    'strike1': dict(lead={0: (4, 14, 2), .12: (-8, 17, -8), .25: (37, 3, -11), .48: (38, 2, -11), .76: (14, 11, 2), 1: (3, 11, 13)}, off={0: (4, -11, 10), .12: (14, -8, -6), .27: (-22, -20, -6), .52: (-24, -19, -3), 1: (0, -11, 14)},
                    lean={0: 1, .12: -9, .26: 17, .5: 14, 1: 2}, drop={0: 5, .12: 8, .26: 14, .55: 11, 1: 5}, step={0: .3, .12: .2, .27: 1.15, .55: 1, 1: .25}, turn=STILL, wave={0: 1, .28: 2.1, 1: 1.1}),
    # the other hand sends the second dart, so her shoulders swing through
    'strike2': dict(lead={0: (6, 14, 4), .13: (12, 9, -5), .28: (-18, 24, -4), .55: (-20, 23, -1), 1: (3, 11, 13)}, off={0: (0, -12, 10), .13: (-8, -17, -8), .27: (36, -3, -13), .5: (37, -2, -13), .78: (14, -10, 3), 1: (0, -11, 14)},
                    lean={0: 3, .13: -7, .28: 19, .52: 15, 1: 2}, drop={0: 7, .13: 9, .28: 16, .55: 12, 1: 5}, step={0: .5, .13: .4, .28: 1.25, .55: 1.05, 1: .25}, turn=STILL, wave={0: 1.2, .3: 2.2, 1: 1.1}),
    # a full turn on one foot while the spear draws a circle around her
    'strike3': dict(lead={0: (3, 20, 2), .13: (2, 32, -6), .3: (28, 14, -12), .5: (24, 24, -14), .68: (22, 24, -12), .84: (14, 17, -2), 1: (3, 11, 13)}, off={0: (2, -13, 12), .15: (10, -22, -3), .36: (-20, -26, -12), .66: (-20, -26, -10), 1: (0, -11, 14)}, **SPIN,
                    lean={0: 3, .13: -4, .34: 6, .7: 2, 1: 2}, drop={0: 7, .12: 24, .3: 20, .5: 9, .66: 10, .85: 22, 1: 5}, step={0: .4, .13: .7, .36: 1.2, .66: 1.1, .86: .8, 1: .25}, turn={0: 0, .1: 0, .7: 8, 1: 8}, wave={0: 1.2, .4: 2.5, .8: 1.8, 1: 1.1}),
    'dash_strike': dict(lead={0: (-6, 14, -2), .13: (-8, 14, -9), .27: (39, 2, -12), .55: (38, 3, -12), .8: (16, 10, 2), 1: (4, 11, 13)}, off={0: (-10, -12, 5), .27: (-32, -13, -10), .56: (-30, -14, -6), 1: (0, -11, 14)},
                    lean={0: 20, .27: 25, .55: 19, 1: 3}, drop={0: 22, .27: 20, .56: 16, 1: 6}, step={0: 1.1, .28: 1.35, .58: 1.1, 1: .3}, turn=STILL, wave={0: 1.9, .3: 2.4, 1: 1.2}),
    # one hand sweeps up from the ground and the ice answers
    'release': dict(lead={0: (10, 16, -26), .18: (-4, 18, 8), .3: (4, 15, 12), .42: (34, 5, -10), .58: (30, 8, -26), .78: (20, 14, -20), 1: (3, 11, 13)}, off={0: (6, -14, 0), .22: (12, -14, 8), .42: (-24, -20, -8), .6: (-18, -24, -16), 1: (0, -11, 14)},
                    lean={0: -5, .22: 8, .42: 20, .6: 2, .8: -3, 1: 2}, drop={0: 10, .24: 26, .42: 20, .6: 4, 1: 5}, step={0: .5, .2: .5, .42: 1.3, .66: 1.1, 1: .3}, turn=STILL, wave={0: 1.4, .45: 2.6, 1: 1.2}),
    'summon': dict(lead={0: (3, 11, 13), .2: (6, 13, 15), .42: (15, 18, -14), .6: (15, 21, -30), .8: (15, 20, -21), 1: (3, 12, 12)}, off={0: (0, -11, 14), .2: (4, -13, 12), .55: (-16, -17, 6), .8: (-13, -17, 8), 1: (0, -11, 14)},
                   lean={0: 2, .2: 10, .58: -11, .8: -6, 1: 1}, drop={0: 6, .2: 19, .58: -3, .8: 6, 1: 4}, step={0: .25, .22: .75, .72: .75, 1: .25}, turn=STILL, wave={0: 1, .5: 1.8, 1: 1}),
    'charge': dict(lead={0: (4, 14, 4), .5: (0, 19, -10), 1: (-6, 19, -14)}, off={0: (3, -12, 11), .5: (18, -8, -6), 1: (26, -5, -11)},
                   lean={0: 2, 1: -8}, drop={0: 6, .5: 16, 1: 16}, step={0: .3, 1: .95}, turn=STILL, wave={0: 1, 1: 1.5}),
}
# The daggers dance. Quick flicks of the wrist, one hand then the other, light on her feet.
LIGHTNING = {
    'strike1': dict(lead={0: (5, 17, 2), .08: (3, 26, -6), .2: (32, 2, -12), .36: (25, -10, -6), .7: (17, 7, -4), 1: (4, 13, 9)}, off={0: (5, -14, 6), .2: (-8, -22, -4), .5: (-8, -22, -2), .72: (-8, -21, 2), 1: (4, -13, 9)},
                    lean={0: 5, .2: 15, .45: 11, .72: 1, 1: 4}, drop={0: 10, .2: 14, .45: 15, .72: 21, 1: 9}, step={0: .5, .2: 1.15, .72: 1.05, 1: .4}, turn=STILL, wave={0: 1.3, .25: 2.1, 1: 1.3},
                    # toward the viewer the guard is one hand up at her shoulder and one low behind: two low hands sit on her hips
                    S=dict(lead={0: (5, 17, 2), .08: (3, 26, -6), .2: (32, 2, -12), .36: (25, -10, -6), .7: (10, 22, -13), 1: (4, 13, 9)}, off={0: (5, -14, 6), .2: (-8, -22, -4), .5: (-12, -24, 0), .72: (-14, -22, 3), 1: (4, -13, 9)})),
    'strike2': dict(lead={0: (15, 10, -2), .2: (-9, 23, -4), .5: (-8, 23, -2), .72: (-6, 21, 2), 1: (4, 13, 9)}, off={0: (-6, -21, 0), .08: (0, -26, -5), .2: (32, -2, -13), .36: (25, 10, -7), .7: (17, -7, -4), 1: (4, -13, 9)},
                    lean={0: 1, .2: 16, .45: 12, .72: 3, 1: 4}, drop={0: 20, .2: 14, .45: 16, .72: 21, 1: 9}, step={0: 1, .2: 1.2, .72: 1.05, 1: .4}, turn=STILL, wave={0: 1.4, .25: 2.1, 1: 1.3},
                    # facing the viewer a jab is a dip and a tilt; on the diagonal her shoulders go in behind it
                    S=dict(lead={0: (10, 22, -13), .2: (-9, 23, -4), .5: (-12, 24, 0), .72: (-14, 22, 3), 1: (4, 13, 9)}, off={0: (-14, -22, 3), .08: (0, -26, -5), .2: (32, -2, -13), .36: (25, 10, -7), .7: (10, -22, -13), 1: (4, -13, 9)}, drop={0: 20, .07: 20, .2: 36, .46: 32, .75: 23, 1: 9}, roll={0: 0, .07: 6, .2: -11, .5: -8, .8: 0, 1: 0}, step={0: 1, .2: 1.6, .55: 1.4, .75: 1.1, 1: .4}),
                    SE=dict(lean={0: 1, .07: -5, .2: 25, .46: 20, .75: 7, 1: 4}, drop={0: 20, .07: 21, .2: 28, .5: 24, .75: 21, 1: 9}, step={0: 1, .2: 1.7, .55: 1.5, .78: 1.05, 1: .4}, twist={0: 0, .12: -1, .5: -1, .6: 0, 1: 0}, off={0: (-6, -21, 0), .08: (-6, -20, 0), .2: (36, -2, -12), .42: (35, 0, -10), .7: (17, -6, -3), 1: (4, -13, 9)})),
    # arms cross, then fly apart
    'strike3': dict(lead={0: (0, 18, 2), .1: (18, -10, -8), .24: (22, 28, -14), .5: (8, 34, -12), .8: (6, 28, 0), 1: (4, 13, 9)}, off={0: (14, -8, -2), .1: (18, 10, -5), .24: (22, -28, -12), .5: (8, -34, -10), .8: (6, -28, 0), 1: (4, -13, 9)},
                    lean={0: 6, .1: 16, .26: -6, .5: -5, .8: 3, 1: 4}, drop={0: 21, .1: 25, .26: 7, .5: 11, .8: 20, 1: 9}, step={0: 1, .12: .9, .26: 1.15, .8: 1, 1: .4}, turn=STILL, wave={0: 1.4, .28: 2.4, 1: 1.3},
                    # from the side arms thrown wide have no width: one stays out ahead, the other behind, and she sinks back into her knees
                    **{d: dict(lead={0: (0, 18, 2), .1: (18, -10, -8), .24: (22, 28, -14), .5: (22, 26, -9), .8: (23, 12, 3), 1: (4, 13, 9)}, off={0: (14, -8, -2), .1: (18, 10, -5), .24: (-14, -28, -12), .5: (-18, -26, -8), .8: (-12, -20, 0), 1: (4, -13, 9)},
                                   drop={0: 21, .1: 26, .26: 9, .5: 14, .8: 24, 1: 9}, step={0: 1, .12: .9, .26: 1.3, .8: 1.2, 1: .4}) for d in 'EW'}),
    # she coils over her back foot, hands gathered at the hip, and both shoot at the target
    'strike4': dict(lead={0: (4, 22, 2), .14: (-6, 20, 6), .24: (-7, 19, 6), .36: (36, 8, -14), .6: (36, 8, -13), .82: (14, 13, 0), 1: (4, 13, 9)}, off={0: (4, -24, 0), .14: (4, 4, 8), .24: (3, 5, 8), .36: (36, -8, -14), .6: (36, -8, -13), .82: (14, -13, 0), 1: (4, -13, 9)},
                    lean={0: 2, .15: -9, .24: -11, .37: 24, .62: 18, 1: 4}, drop={0: 19, .14: 25, .24: 28, .37: 20, .62: 18, 1: 8}, step={0: .9, .2: .8, .37: 1.5, .64: 1.2, 1: .4}, turn=STILL, wave={0: 1.4, .3: 2.6, 1: 1.3},
                    # from the side her far hand stays below her chin while she coils
                    **{d: dict(lead={0: (22, 12, 5), .14: (10, 14, 13), .24: (8, 14, 14), .36: (36, 8, -10), .6: (36, 8, -9), .82: (22, 13, 6), 1: (4, 13, 9)}, off={0: (-12, -20, 1), .14: (-6, -10, 9), .24: (-6, -10, 9), .36: (36, -8, -8), .6: (36, -8, -7), .82: (14, -13, 6), 1: (4, -13, 9)}) for d in 'EW'},
                    N=dict(lead={0: (4, 22, 2), .14: (-6, 20, 6), .24: (-7, 19, 6), .36: (34, 14, 5), .6: (34, 14, 6), .82: (14, 13, 7), 1: (4, 13, 9)}, off={0: (4, -20, 2), .14: (4, -20, 8), .24: (3, -20, 8), .36: (34, -14, 5), .6: (34, -14, 6), .82: (14, -13, 7), 1: (4, -13, 9)}, drop={0: 19, .14: 14, .24: 8, .36: 42, .64: 38, .84: 18, 1: 8})),
    'dash_strike': dict(lead={0: (-6, 14, 2), .2: (36, 5, -12), .5: (36, 6, -11), 1: (4, 13, 9)}, off={0: (-6, -14, 2), .2: (32, -9, -15), .5: (33, -9, -14), 1: (4, -13, 9)},
                    lean={0: 24, .22: 26, .55: 19, 1: 5}, drop={0: 25, .22: 23, .56: 17, 1: 9}, step={0: 1.15, .24: 1.35, .56: 1.1, 1: .4}, turn=STILL, wave={0: 2, .3: 2.5, 1: 1.3}),
    # she becomes the bolt: low, long, arms swept back
    'release': dict(lead={0: (8, 16, -6), .12: (12, 14, -8), .26: (-26, 18, -8), .66: (-28, 18, -6), .82: (14, 22, -8), 1: (4, 13, 9)}, off={0: (8, -16, -6), .12: (12, -14, -8), .26: (-26, -18, -8), .66: (-28, -18, -6), .82: (14, -22, -8), 1: (4, -13, 9)},
                    lean={0: 8, .14: 12, .3: 34, .66: 32, .84: -6, 1: 4}, drop={0: 16, .14: 24, .3: 24, .66: 26, .84: 18, 1: 9}, step={0: .6, .14: .7, .3: 1.6, .66: 1.6, .84: 1.1, 1: .4}, turn=STILL, wave={0: 1.6, .35: 2.9, .7: 2.8, 1: 1.3}),
    'summon': dict(lead={0: (3, 11, 13), .3: (16, 4, -2), .6: (12, 26, -16), 1: (4, 12, 11)}, off={0: (0, -11, 14), .3: (16, -4, -2), .6: (12, -26, -16), 1: (1, -11, 13)},
                   lean={0: 2, .25: 13, .58: -8, .8: -4, 1: 2}, drop={0: 6, .25: 22, .58: 8, .8: 14, 1: 6}, step={0: .25, .28: .95, .75: 1, 1: .3}, turn=STILL, wave={0: 1, .5: 1.9, 1: 1.1}),
    'charge': dict(lead={0: (6, 15, 4), .5: (4, 24, -10), 1: (0, 27, -13)}, off={0: (6, -15, 4), .5: (4, -24, -10), 1: (0, -27, -13)},
                   lean={0: 5, 1: 12}, drop={0: 10, .5: 20, 1: 21}, step={0: .4, 1: 1.05}, turn=STILL, wave={0: 1.2, 1: 1.9}),
}
# The hammer is heavy, and she lets it show: both hands, wide feet, her whole back in every blow.
HEAVE = dict(lean={0: 1, .18: -16, .33: 27, .52: 21, .76: 8, 1: 2}, drop={0: 7, .17: 27, .27: 14, .35: 31, .56: 26, .78: 12, 1: 6}, step={0: .4, .18: .5, .35: 1.6, .66: 1.4, 1: .3}, twist={0: 0, .06: 1, .22: 1, .27: 0, .4: 0, .45: -1, .66: -1, .72: 0, 1: 0}, wave={0: 1, .36: 2.7, 1: 1.1})
EARTH = {
    'strike1': dict(lead={0: (4, 14, 4), .18: (0, 30, -8), .33: (30, 8, -4), .46: (24, -14, 0), .72: (12, -8, 5), 1: (3, 11, 13)}, off={0: (5, -6, 7), .18: (4, 14, -2), .33: (28, -8, 1), .46: (14, -26, 3), .72: (4, -18, 8), 1: (0, -11, 14)},
                    lean={0: 1, .18: -12, .34: 20, .52: 14, 1: 2}, drop={0: 7, .18: 15, .34: 22, .56: 18, 1: 6}, step={0: .4, .18: .6, .35: 1.2, .66: 1, 1: .3}, turn=STILL, wave={0: 1, .36: 2.3, 1: 1.1},
                    # seen from behind: shoulders wound up one way and thrown round the other, knees doing the lifting
                    NW=dict(lead={0: (4, 14, 4), .18: (-4, 26, -4), .33: (34, 8, -8), .42: (34, -2, 2), .6: (27, -6, 7), .76: (14, -4, 7), 1: (3, 11, 13)}, **HEAVE), NE={**HEAVE, 'twist': {0: 0, .06: 1, .22: 1, .27: 0, 1: 0}},
                    # facing right the hammer comes from below and ends above her
                    E=dict(lead={0: (4, 6, 9), .1: (-2, 6, 15), .24: (0, 6, 17), .34: (26, 4, 6), .44: (30, 2, -10), .56: (20, 2, -24), .72: (12, 6, -10), 1: (3, 11, 13)}, off={0: (2, -8, 11), .1: (-8, -6, 14), .24: (-7, -6, 16), .34: (18, -6, 8), .44: (24, -6, -5), .56: (14, -6, -18), .72: (6, -8, -4), 1: (0, -11, 14)},
                           lean={0: 5, .12: 11, .24: 12, .36: 10, .5: -7, .72: -3, 1: 2}, drop={0: 9, .14: 24, .25: 25, .4: 12, .54: 4, .74: 8, 1: 6})),
    # from low on her left it heaves upward
    'strike2': dict(lead={0: (10, -6, 8), .19: (4, -14, 14), .35: (30, 4, -10), .5: (18, 20, -30), .74: (12, 20, -19), 1: (5, 13, 5)}, off={0: (6, -14, 8), .19: (-2, -25, 12), .35: (28, -10, -4), .5: (12, 2, -26), .74: (9, -8, -14), 1: (3, -12, 6)},
                    lean={0: 5, .19: 12, .36: 10, .52: -12, .75: -5, 1: 2}, drop={0: 13, .19: 27, .36: 16, .52: 0, .76: 5, 1: 6}, step={0: .6, .19: .8, .36: 1.15, .6: .9, 1: .3}, turn=STILL, wave={0: 1.2, .4: 2.4, 1: 1.1},
                    # from behind only the leading hand heaves; both go up once, for the last blow
                    N=dict(off={0: (6, -14, 8), .19: (-2, -25, 12), .35: (28, -10, 2), .5: (12, -10, -4), .74: (9, -10, 0), 1: (3, -12, 6)}),
                    # facing right it falls from above first
                    E=dict(lead={0: (8, 4, -10), .1: (4, 4, -26), .22: (6, 4, -28), .32: (30, 3, -4), .4: (29, 3, 4), .54: (18, 8, -26), .74: (12, 12, -17), 1: (5, 13, 5)}, off={0: (4, -6, -6), .1: (0, -6, -22), .22: (2, -6, -23), .32: (25, -6, 0), .4: (24, -6, 7), .54: (12, -4, -22), .74: (9, -6, -12), 1: (3, -12, 6)},
                           lean={0: -2, .1: -9, .22: -11, .33: 17, .42: 14, .55: -10, .75: -5, 1: 2}, drop={0: 8, .1: 6, .22: 5, .33: 24, .42: 22, .56: 2, .76: 5, 1: 6})),
    'strike3': dict(lead={0: (9, 16, -10), .2: (6, 20, -22), .3: (8, 16, -36), .41: (32, 7, 2), .6: (30, 9, 8), .8: (16, 14, 9), 1: (3, 11, 13)}, off={0: (8, -14, -8), .2: (6, -18, -21), .3: (8, -14, -35), .41: (31, -7, 3), .6: (29, -9, 9), .8: (14, -14, 10), 1: (2, -11, 13)},
                    lean={0: 1, .2: -8, .3: -18, .41: 27, .62: 24, .84: 10, 1: 2}, drop={0: 7, .18: 18, .3: -2, .41: 30, .64: 31, .84: 15, 1: 6}, step={0: .3, .2: .4, .3: .3, .41: 1.3, .72: 1.2, 1: .3}, turn=STILL, wave={0: 1, .29: 1.7, .5: 2.8, 1: 1.2}),
    # both palms shove it ahead of her
    'dash_strike': dict(lead={0: (-8, 14, 2), .12: (-6, 14, -2), .27: (32, 8, -6), .52: (32, 8, -5), .8: (14, 11, 5), 1: (3, 11, 13)}, off={0: (-8, -14, 2), .12: (-6, -14, -2), .27: (32, -8, -6), .52: (32, -8, -5), .8: (14, -11, 6), 1: (0, -11, 14)},
                    lean={0: 20, .27: 28, .55: 22, 1: 3}, drop={0: 25, .27: 26, .56: 20, 1: 7}, step={0: 1.1, .28: 1.4, .58: 1.2, 1: .3}, turn=STILL, wave={0: 1.8, .3: 2.4, 1: 1.2}),
    'release': dict(lead={0: (4, 17, -34), .2: (2, 19, -37), .36: (6, 17, -37), .45: (24, 12, 10), .66: (22, 14, 13), .85: (12, 14, 10), 1: (3, 11, 13)}, off={0: (4, -17, -32), .2: (2, -19, -35), .36: (6, -17, -36), .45: (24, -12, 10), .66: (22, -14, 13), .85: (10, -14, 11), 1: (0, -11, 14)},
                    lean={0: -8, .2: -14, .36: -18, .46: 24, .68: 22, 1: 3}, drop={0: 8, .2: 14, .36: -3, .46: 38, .68: 37, .86: 18, 1: 7}, step={0: .5, .3: .4, .46: 1.4, .74: 1.35, 1: .3}, turn=STILL, wave={0: 1.5, .4: 1.9, .5: 3, 1: 1.2}),
    'summon': dict(lead={0: (3, 11, 13), .35: (15, 14, 12), .68: (14, 17, -14), 1: (3, 12, 12)}, off={0: (0, -11, 14), .35: (13, -12, 13), .68: (12, -15, -12), 1: (0, -11, 14)},
                   lean={0: 2, .32: 14, .66: -10, .82: -6, 1: 1}, drop={0: 6, .32: 27, .66: 0, .82: 9, 1: 5}, step={0: .25, .32: .95, .75: .9, 1: .25}, turn=STILL, wave={0: 1, .6: 1.7, 1: 1},
                   S=dict(lead={0: (3, 11, 13), .32: (13, 12, 14), .5: (13, 20, -10), .66: (13, 24, -26), .82: (11, 21, -14), 1: (3, 12, 12)}, off={0: (0, -11, 14), .32: (12, -12, 14), .5: (13, -20, -9), .66: (13, -24, -24), .82: (11, -21, -12), 1: (0, -11, 14)})),
    'charge': dict(lead={0: (4, 14, 4), .5: (6, 19, -20), 1: (4, 17, -34)}, off={0: (4, -13, 6), .5: (6, -18, -18), 1: (4, -17, -32)},
                   lean={0: 2, 1: -8}, drop={0: 7, .5: 17, 1: 12}, step={0: .4, 1: .9}, turn=STILL, wave={0: 1, 1: 1.5}),
}
# The bow is drawn on air. One hand aims, the other pulls a string that is not there and opens.
WATER = {
    'strike1': dict(lead={0: (12, 6, 0), .14: (30, 3, -12), .3: (35, 2, -13), .55: (34, 3, -11), .8: (16, 9, 3), 1: (3, 11, 13)}, off={0: (12, -5, 2), .13: (20, -3, -10), .29: (-14, -10, -13), .36: (-26, -18, -14), .56: (-26, -20, -8), 1: (0, -11, 14)},
                    lean={0: 1, .29: -5, .38: 4, 1: 1}, drop={0: 6, .16: 14, .3: 19, .37: 9, .5: 11, 1: 5}, step={0: .5, .3: 1.15, .6: .95, 1: .25}, turn=STILL, wave={0: 1, .4: 2.2, 1: 1.1},
                    bow={0: 2, .14: -5, .3: -13, .37: 12, .5: 8, .7: 2, 1: 0},
                    # toward the viewer the bow arm goes up and out to the side, so the draw can be seen across her chest
                    S=dict(lead={0: (4, 9, 0), .14: (8, 22, -14), .3: (6, 29, -20), .5: (6, 28, -19), .78: (4, 20, -2), 1: (3, 11, 13)}, off={0: (6, -4, 2), .13: (12, 8, -8), .29: (4, -13, -8), .36: (-6, -30, -12), .54: (-6, -28, -6), .8: (0, -18, 8), 1: (0, -11, 14)},
                           drop={0: 6, .16: 20, .3: 34, .37: 16, .5: 20, .8: 10, 1: 5}, roll={0: 0, .14: -4, .3: -10, .38: 8, .55: 5, .8: 0, 1: 0}, step={0: .5, .3: 1.6, .6: 1.3, 1: .25}),
                    # from behind the draw is her weight going over the far foot, and the shot throws it back
                    N=dict(lead={0: (12, 6, 4), .14: (26, 10, -4), .3: (27, 12, -7), .37: (33, 20, -22), .55: (32, 18, -19), .8: (16, 11, 3), 1: (3, 11, 13)}, drop={0: 6, .16: 24, .3: 36, .37: 14, .5: 19, .8: 11, 1: 5}, roll={0: 0, .16: -8, .3: -14, .38: 11, .55: 7, .8: 0, 1: 0}, step={0: .5, .3: 1.5, .6: 1.2, 1: .25})),
    # low and to the other side
    'strike2': dict(lead={0: (14, -4, 4), .14: (28, -6, -4), .3: (35, 0, -8), .55: (35, 0, -7), .8: (16, 8, 4), 1: (3, 11, 13)}, off={0: (8, -6, 4), .13: (18, 6, -5), .29: (-12, 14, -8), .36: (-20, 22, -6), .56: (-18, 23, -2), .8: (0, 2, 8), 1: (0, -11, 14)},
                    lean={0: 4, .3: 7, .42: 11, 1: 2}, bow={0: 3, .14: 6, .3: -6, .38: 18, .55: 13, .8: 3, 1: 0}, drop={0: 12, .3: 24, .5: 20, 1: 6}, step={0: .6, .3: 1.25, .6: 1.1, 1: .25}, turn=STILL, wave={0: 1.2, .4: 1.9, 1: 1.1},
                    N=dict(lead={0: (14, 10, 6), .14: (24, 16, -10), .3: (24, 20, -20), .37: (34, 8, -8), .55: (33, 8, -6), .8: (16, 10, 4), 1: (3, 11, 13)}, drop={0: 12, .3: 14, .38: 38, .55: 33, .8: 16, 1: 6}, roll={0: 0, .16: 6, .3: 12, .38: -12, .55: -9, .8: 0, 1: 0}, step={0: .6, .3: 1.3, .38: 1.6, .6: 1.3, 1: .25}),
                    **{d: dict(off={0: (8, -6, 4), .13: (14, 6, 4), .29: (-14, 10, 3), .36: (-23, 14, -2), .56: (-20, 14, 3), .8: (-4, 2, 10), 1: (0, -11, 14)}) for d in 'EW'}),     # the drawing arm stays under her chin
    # she rises onto her toes, draws from the sky and lets three waves go
    'strike3': dict(lead={0: (10, 10, -8), .14: (18, 10, -32), .32: (34, 4, -17), .58: (33, 5, -15), .82: (15, 11, 2), 1: (3, 11, 13)}, off={0: (8, -8, -4), .14: (12, -13, -28), .32: (-18, -10, -17), .39: (-32, -16, -22), .6: (-30, -20, -14), 1: (0, -11, 14)},
                    lean={0: 0, .14: -8, .32: -10, .4: 8, .62: 5, 1: 2}, bow={0: 0, .14: -9, .32: -15, .4: 16, .52: 11, .75: 2, 1: 0}, drop={0: 6, .14: -2, .32: 8, .42: 12, 1: 5}, step={0: .4, .14: .3, .32: 1.1, .62: 1, 1: .25}, turn=STILL, wave={0: 1.1, .4: 2.4, 1: 1.1}),
    'dash_strike': dict(lead={0: (14, 6, 0), .24: (37, 2, -11), .55: (36, 3, -10), 1: (4, 11, 13)}, off={0: (10, -6, 2), .22: (-14, -10, -12), .3: (-30, -16, -14), .56: (-29, -17, -9), 1: (0, -11, 14)},
                    lean={0: 14, .24: 8, .5: 8, 1: 3}, drop={0: 26, .24: 27, .55: 20, 1: 6}, step={0: 1.2, .26: 1.45, .58: 1.2, 1: .3}, turn=STILL, wave={0: 1.9, .3: 2.3, 1: 1.2}),
    'release': dict(lead={0: (32, 3, -13), .3: (34, 3, -15), .4: (37, 2, -14), .64: (35, 4, -20), .84: (16, 12, -4), 1: (3, 11, 13)}, off={0: (-14, -10, -12), .3: (-20, -10, -16), .4: (-20, -10, -16), .47: (-34, -18, -26), .68: (-28, -24, -22), 1: (0, -11, 14)},
                    lean={0: -6, .38: -12, .48: 10, .7: 4, 1: 2}, drop={0: 14, .38: 18, .5: 12, 1: 5}, step={0: 1, .4: 1.2, .7: 1.1, 1: .3}, turn=STILL, wave={0: 1.4, .5: 2.8, 1: 1.2}),
    'summon': dict(lead={0: (3, 11, 13), .3: (14, -6, 4), .65: (26, 14, -12), 1: (3, 12, 12)}, off={0: (0, -11, 14), .3: (10, -10, 8), .65: (-8, -18, 2), 1: (0, -11, 14)},
                   lean={0: 2, .25: 9, .62: -8, .82: -4, 1: 1}, drop={0: 6, .25: 19, .62: 5, .82: 11, 1: 5}, step={0: .25, .3: .8, .72: .9, 1: .25}, turn=STILL, wave={0: 1, .5: 1.9, 1: 1},
                   S=dict(lead={0: (3, 11, 13), .28: (10, 4, 10), .46: (13, 18, -10), .62: (14, 25, -25), .8: (12, 22, -14), 1: (3, 12, 12)})),
    'charge': dict(lead={0: (14, 7, 2), .4: (31, 3, -11), 1: (32, 3, -13)}, off={0: (12, -5, 4), .4: (20, -3, -9), 1: (-14, -10, -12)},
                   lean={0: 1, 1: -6}, drop={0: 6, 1: 14}, step={0: .4, 1: 1}, turn=STILL, wave={0: 1, 1: 1.5}),
}
PHRASES = dict(fire=FIRE, ice=ICE, lightning=LIGHTNING, earth=EARTH, water=WATER)


def floating(i, f, n, element, clip):
    """Returns the pose, the view it is seen from, and her leading hand."""
    main = right(i); m_ = main; x, y = COS[i], SIN[i]; walking = clip == 'charge_walk'; P = PHRASES[element]['charge' if walking else clip]; P = {**P, **P.get({0: 'E', 1: 'E', 2: 'S', 4: 'W', 5: 'NW', 6: 'N', 7: 'NE'}.get(i), {}), **(P.get('SE', {}) if i == 1 else {})}; P = {k: q for k, q in P.items() if k not in ('E', 'S', 'W', 'N', 'NW', 'NE', 'SE')}; t = 1. if walking else f/(n-1); w = TAU*(f/n if walking else t)
    if clip == 'summon': t = min(1, t+.2*max(0, t-.6)/.31)          # she is back at rest on the last frame but one: standing takes over there
    v = {k: track(P[k], t) for k in P}
    dash = max(0, 1-t/.13) if clip == 'strike1' else 0; v['step'], v['drop'] = max(float(v['step']), 1.1*dash), max(float(v['drop']), 15*dash)       # it often starts out of a run: feet apart and weight forward, never standing up first
    view = (i+int(round(float(v['turn'])))) % 8; spun = abs(float(v['turn'])) > .5 and view != i
    if 'twist' in P and not walking:                       # her shoulders and hips go with the blow: an eighth of a turn, drawn from the next view
        near_ = (i+int(round(float(v['twist'])))) % 8; view = i if (i, near_) in FLIPS else near_
    if walking: pose = walk(i, f/n, 1., False, 8); pose['lean'] = float(v['lean'])
    else:
        foot = 1 if spun or i in (2, 6) else 1 if i in (0, 4) else 1.3 if view == i else .75      # her feet stay where they were planted
        step = float(v['step'])*(.55 if spun and 'fly' not in P else 1); wide = (30*step, (21 if view == 2 else 32)*step) if view in (2, 6) else (34*step*foot, 30*step*foot); pose = dict(legs=lunge(view, *wide, lead='right' if view in (3, 7) else None, heel=26*max(0, step-.3)), stance=1-(-.25 if view in (2, 6) else .5)*min(step, 1), drop=float(v['drop']), lean=float(v['lean'])*(.3 if spun else 1), w=w*1.5-.4)
        # Her torso tips with the blow. A clip without a track of its own takes the tip from its lean, and the sideways tilt from her leading hand.
        tips = lambda q: float(track(P['bow'], q)) if 'bow' in P else 1.15*float(track(P['lean'], q))
        bow = tips(t)*(.35 if spun else 1)+max(0, 15-tips(t))*dash; roll = float(v['roll']) if 'roll' in P else float(np.clip(.32*(v['lead'][1]-11), -9, 10))*(not spun); depth = view in (2, 6); late = lambda q: tips(float(np.clip(q, 0, 1)))
        pose['bow'] = -SIN[view]*roll if depth else bow*(.85 if view % 4 else 1); pose['press'] = 1-max(bow, 0)*(.005 if view == 2 else .002)*depth
        pose['sway'] = -SIN[i]*roll*(.9 if view == i else .3)
        pose['stream'] = float(np.clip(.035*(late(t-.03)-late(t-.15)), -.6, 1.2)) if 'fly' not in P else float(v['fly'])                 # hair and scarf answer what her body did a moment ago
    pose['wave'] = float(v['wave']); bow = 0 if walking or spun else bow
    if view == 6 and not walking and not spun and 'N' in PHRASES[element][clip]: pose['drop'] *= 1+.15*float(np.clip((bow-8)/12, 0, 1))      # from behind the knees don't show, so the drop has to say it all
    if view in (2, 6) and not walking and not spun and 'drop' not in PHRASES[element][clip].get('SN'[view//4], {}):       # toward the viewer and away a lean doesn't show at all: she stretches up in the wind-up, dives into her knees with the blow, and her weight goes over one foot
        hit, back = (float(np.clip(q, 0, 1)) for q in ((bow-6)/11, -bow/10)); pose['drop'] = pose['drop']*(1-.55*back)+hit*max((40 if view == 6 else 34)-pose['drop'], 8); pose['sway'] = pose['sway']*1.5+8*hit*(1 if m_ else -1); pose['bow'] += 7*hit*(1 if m_ else -1)
    sink = max(pose['drop']-10, 0)*.25; ramp = lambda q, a, b: (lambda v: v*v*(3-2*v))(float(np.clip((q-a)/(b-a), 0, 1)))
    def at(p, side):
        d, l, h = p; h = h-1.2*math.sin(w) if walking else h; flat = not walking and not spun; tip = max(bow, 0)
        if view in (1, 3) and side < 0: h += .7*max(0, -d); l *= 1-.5*min(1, max(0, -d)/16)       # an arm swept behind her stays below her face
        if spun:                                                       # mid-turn her arms stay out to either side, whichever way she faces
            out = side*(-np.sign(SIN[view]) if abs(SIN[view]) > .3 else COS[view])*28; return (64+out, 61+h*.7+(3 if side < 0 else -3)*abs(COS[view]))
        k = m if side > 0 else 1-m; out = 2*k-1
        if view in (5, 6, 7) and side*l < 0 and d < 26: l *= .3; h += 5            # arms crossed in front of her are out of sight from behind
        px, py = 64+x*d-y*l, 62+y*.42*d+(abs(x) if i == 4 else x)*.40*l+h
        if flat and d > 20: px += .25*tip*x; py += .1*tip*y                                  # leaning into it takes her shoulder along, so the hand goes further too
        if flat and SIN[view] < -.3: py += (sink+.28*tip*(view != 6))*ramp(h, -15, -4)      # a hand that isn't held high comes down with her body
        if i in (1, 2, 3):                       # never in front of her face: past it to the side, or below it, whichever is nearer. A torso tipped back takes the face along.
            high = h <= -16 and d < 18; fx = 72-4*i+x*(.25*pose['lean']+.38*bow*.85); clear = 19 if element == 'fire' else 17; aside, below = clear-abs(px-fx), 60+sink-py
            if aside > 0 and below > 0:
                if below <= 1.3*aside and not high: py = 60+sink
                else: px = fx+(1 if (out > 0 if high else px > fx) else -1)*clear
        if flat:                                                       # a hand that points at the viewer hangs lower than her shoulder instead of folding into it
            near_ = math.hypot(px-64-out*8, py-54); py += .55*max(0, 20-near_)*(SIN[view] > .3)*(h > -16)
            if view == 2:                                              # thrown at the viewer: low in front of her; swept back: out to the side, never on her hips
                q = ramp(d, 14, 26); px += (64+out*(15 if side < 0 else min(max(out*(px-64), 5), 8))-px)*q; py += (75+.2*max(h, 0)+sink-(5 if side < 0 else 0)-py)*q
                q = ramp(-d, 4, 16); px += (64+out*30-px)*q; py += (69+.5*h-py)*q
            if view == 6:
                px = 64+out*max(out*(px-64), 19); q = ramp(tip, 8, 20)*ramp(h, -10, -2)*ramp(d, 14, 24); px += (64+out*20-px)*q; py += (53+sink+17*ramp(h, -2, 4)-py)*q    # both hands stay out ahead of her, on the weapon's side                                          # seen from behind, her hair would hide a hand that stays close
            if view == 6 and side < 0 and out < 0: q = ramp(h, -25, -17) if clip == 'strike3' else float(h > -18); px, py = px*(1-q)+min(px, 43)*q, py*(1-q)+max(py, 81+.5*sink)*q       # below her scarf, or it hides the arm
            if view in (5, 7) and i == view and side < 0 and element == 'lightning' and h > -8: px = 64+out*max(out*(px-64), 19); py = max(py, 74+.6*sink)       # the hand held back shows beside her hip
            if i == 1 == view and side > 0 and d > 24: px, py = px+6, py-5
            if i in (0, 4) and view != i and side > 0 and t > .25: px = 64+x*max(x*(px-64), 24)              # the open hand stays out in front as her body turns past it
            if view == 7 and side > 0: q = ramp(h, -28, -14); px = max(px, min(67+.95*d, 95)); py = max(py, py*(1-q)+(53 if d > 8 else 64)*q)       # past her cheek, and behind her hip while it winds up
            if side < 0 and i == 1 == view and not far: q = ramp(-h, 8, 20); px, py = max(px, 83*(1-q)+(fx+clear)*q), max(py, 77*(1-q)+py*q)      # the far arm balances outside her hip, where it can be seen
            if side < 0 and i == 5 == view and d < 10: px = min(px, 45)
        return (px, py)
    hands = [None, None]; far = False; m = right(view); lead, off = np.array(v['lead'], float), np.array(v['off'], float)
    farthest = lambda n_: max(p_[0] for p_ in P[n_].values()); ahead = (i in (0, 4) or i == 1 and clip != 'summon') and farthest('lead') >= farthest('off')
    if ahead and not any(P[q_][k_] for q_ in ('turn', 'twist') if q_ in P for k_ in P[q_]):      # From the side the far arm goes out and the near one swings back, so both show. The near one would seem to grow out of her neck, or cross her chest.
        far = True; m = 1-m; lead[1] *= -1; off[1] *= -1          # Not where she turns: there it would change arms between two frames.
    if i == 5 == view:                                                 # from behind, her body hides the far arm: the near one throws, and the far one swings back
        k = 1. if clip.startswith('charge') else ramp(lead[0], 14, 26)*ramp(lead[0]-off[0], -2, 8)
        lead, off = lead*(1-k)+np.array((-4, 20, 10))*k, off*(1-k)+np.array((lead[0]+4, -6-4*walking, min(lead[2], -4)))*k
    if i == 7 == view:
        k = ramp(off[0], 14, 26)*ramp(off[0]-lead[0], -2, 8); lead, off = lead*(1-k)+np.array((off[0], abs(off[1]), off[2]))*k, off*(1-k)+np.array((-8, -14, 10))*k
    hands[m] = cell(at(lead, 1)); hands[1-m] = cell(at(off, -1)); pose['arms'] = tuple(hands); pose['open'] = (True, True)
    if clip == 'summon' and i in (1, 5):                                # the weapon rises on the side of her nearest hand here (conjured_blade.gd), so that hand calls it
        m = 1-m
        for k, p in ((m, v['lead']), (1-m, v['off'])):
            q = float(np.clip((13-p[2])/36, 0, 1)); hands[k] = cell((64+(2*k-1)*(18+7*q), 77-34*q+.2*pose['drop']))
        pose['arms'] = tuple(hands)
    if view == 1 and i == 0 and not spun: hide = [False, False]; hide[1-m] = bool(v['off'][0] < -5); pose['hide'] = tuple(hide)      # the far arm swung back goes behind her
    return pose, view, m


BODY = dict(idle=24, walk=24, run=16, sprint=16, dash=20, dash_end=8, start=4, run_start=4, turn=5, run_turn=5, stop=5, run_stop=5)
HELD = dict(charge=4, charge_walk=8, imbue_sword=8, magic_slash_1=14, magic_slash_2=14, magic_slash_3=18, magic_spin=22, magic_bow=4, imbue_bow=6, shield=4, shield_walk=8, shield_hit=4, parry=4, shield_lower=4, attack=6, spin=8, bow=6)
GESTURES = dict(death=16, respawn=10, cast_area=14, cast_charge=16, cast_forward=12, cast_hold=2, cast_queue=8, cast_raise=6, hook=4, hurt=8, item_get=3, push=6, self_shock=8)
CLIPS = {**{k: ('body', n) for k, n in BODY.items()}, **{k: ('held', n) for k, n in HELD.items()}, **{k: ('gesture', n) for k, n in GESTURES.items()}, **{f'arsenal_{e}_{c}': ('floating', n) for e, v in GESTURE_FRAMES.items() for c, n in v.items()}}
