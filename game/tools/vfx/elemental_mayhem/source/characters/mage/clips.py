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
#            contact down  push  off | flight tuck  drive reach
RZ = keys([48, 14, -24, -60, -68, -30, 26, 58]); RH = keys([-2, 0, 0, 6, 30, 42, 30, 10]); RP = keys([16, 0, -16, -52, -78, -66, -22, 14])
RT = keys([1, .1, .3, .8, 1, 1, 1, 1]); RB = keys([10, 17, 9, 0, 10, 17, 9, 0])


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
    if arms: pose['arms'] = tuple(swing_arm(i, k_, float(SWING(p if own_left(i, k_) else p+.5)), float(SWING((p if own_left(i, k_) else p+.5)-.05)), 24, 12) for k_ in (0, 1))
    return pose


def run(i, p, k=1., arms=True, lean=18, extra=0.):
    leg = lambda q: (float(RZ(q))*1.1*k, float(RH(q))*k, float(RP(q)), float(RT(q)))
    pose = dict(legs=(leg(p), leg(p+.5)), stance=.12, drop=float(RB(p))+4+extra, tilt=.8*float(TILT(p)), w=TAU*p, lean=lean, wave=1.6)
    if arms: pose['arms'] = tuple(swing_arm(i, k_, float(SWING(p if own_left(i, k_) else p+.5)), float(SWING((p if own_left(i, k_) else p+.5)-.05)), 46, 78) for k_ in (0, 1))
    return pose


def blend(a, b, t):
    """Between two poses that both give their arms relative to rest."""
    z = lambda x: x if x is not None else dict(elbow=(0, 0), hand=(0, 0)); m = lambda u, v: tuple(np.array(u, float)*(1-t)+np.array(v, float)*t)
    out = {}
    for n, d in dict(stance=1., drop=0., lean=0., tilt=0., wave=1.).items(): out[n] = a.get(n, d)*(1-t)+b.get(n, d)*t
    L = ((0, 0, 0, 1),)*2; out['legs'] = tuple(m(u, v) for u, v in zip(a.get('legs', L), b.get('legs', L))); out['w'] = b.get('w', 0)
    out['arms'] = tuple(dict(elbow=m(z(u)['elbow'], z(v)['elbow']), hand=m(z(u)['hand'], z(v)['hand'])) for u, v in zip(a.get('arms', (None, None)), b.get('arms', (None, None)))); return out


def lunge(i, fwd, back=None, lead=None, heel=0.):
    """Planted fighting stance. The lead leg is the one opposite the sword hand unless told otherwise."""
    back = fwd if back is None else back
    if i == 2: fwd, back = min(fwd, 36), back+max(0, fwd-36)*.5       # toward the camera there is only so much ground below her
    if i == 6: fwd, back = fwd+max(0, back-36)*.5, min(back, 36)
    f, b = (fwd, 0, 0, 1), (-back, 0, -heel, .5); return (f, b) if lead != 'right' else (b, f)


def back_arm(i, k, s): return swing_arm(i, k, s, s, 26, 18)


def body(i, f, n, name):
    t = f/max(n-1, 1); u = f/n; w = TAU*u
    if name == 'idle': return dict(w=w, breath=[0, 0, 1, 1, 1, 1, 0, 0, 0, 0][f], wave=.75, blink=f == 8)
    if name == 'walk': return walk(i, u)
    if name == 'run': return run(i, u)
    if name == 'sprint': return run(i, u, 1.1, lean=28, extra=5)
    if name == 'dash':
        # crouch, drive off the back foot, stay low and long in the air, land and rise
        a = [.35, .8, 1, 1, 1, 1, 1, .86, .7, .55][f]; air = [0, 4, 12, 16, 15, 10, 4, 0, 0, 0][f]
        arm = swing_arm(i, 0, -1.7*a, -1, 40, 10), swing_arm(i, 1, -1.7*a, -1, 40, 10)
        return dict(legs=((58*a, air+8*a, -8*a, 1), (-72*a, air+4, -64*a, .9)), stance=.25*(1-a), drop=30*a-air*.4, lean=38*a, w=1.2+f*.5, wave=1+.9*a, arms=arm)
    if name == 'start': return blend(dict(drop=6), run(i, .06+f*.035, .6, lean=14), (f+1)/4.5)
    if name == 'turn': return dict(legs=((16-10*f, 0, 0, 1), (-18+8*f, 0, -18+6*f, .5)), stance=.5, drop=14-4*f, lean=[-6, 2, 8][f], tilt=[-.7, 0, .7][f], w=f*.7, wave=1.4, arms=(back_arm(i, 0, .5-.5*f), back_arm(i, 1, -.5+.5*f)))
    if name == 'stop':
        a = [1, .85, .55, .25, .06][f]; return dict(legs=((44*a, 0, 14*a, 1), (-26*a, 0, -22*a, .5)), stance=1-.7*a, drop=17*a, lean=-14*a, w=2+f*.5, wave=1.3, arms=(back_arm(i, 0, .7*a), back_arm(i, 1, .5*a)))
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


def gesture(i, f, n, name):
    t = f/(n-1); p = math.sin(t*math.pi); k = right(i); sg = 1 if k else -1; dx, dy = COS[i], SIN[i]; w = TAU*t; opened = True; both = None
    if name.startswith('cast') or name == 'hook': k = {1: 1, 5: 0}.get(i, k); sg = 1 if k else -1      # reach with the arm nearest the target
    if name in ("death", "respawn"):
        g = t if name == "death" else 1-t; hit = max(0, 1-abs(g-.12)/.16); one = float(np.clip((g-.18)/.27, 0, 1)); two = float(np.clip((g-.5)/.3, 0, 1)); s = lambda v: v*v*(3-2*v); one, two = s(one), s(two)
        legs = ((26*one-86*two, -3*two, -76*two, 1), (-20*hit-52*one-8*two, -2*one, -64*one-12*two, .8)); arms = tuple(swing_arm(i, q, .8*hit-.15*two, -.3, 60, 14+20*hit, 10*hit) for q in (0, 1))
        return dict(legs=legs, stance=1-.45*one, drop=54*one+26*two, lean=-22*hit+12*one+30*s(float(np.clip((g-.6)/.4, 0, 1))), w=w*.6, wave=1+hit, blink=g > .05, arms=arms), i, k
    if name == "hurt":
        a = [.6, 1, .55, .15][f]; return dict(legs=((14*a, 6*a, 16*a, 1), (-42*a, 0, -20*a, .5)), stance=1-.5*a, drop=14*a, lean=-34*a, w=1+f, wave=1.8, blink=f in (0, 1, 2), arms=(swing_arm(i, 0, 1.2*a, .4, 46, 34, 6), swing_arm(i, 1, .9*a, .4, 46, 48, 6))), i, k
    if name == "item_get": x, y = 64+sg*(17-5*t), 70-44*t; both = (128-x, y); pose = dict(breath=t, w=w)
    elif name == "self_shock": x, y = 64+sg*(22+4*(f % 2)), 52+8*(f % 2); both = (128-x, y+4); pose = dict(legs=((12, 0, 0, 1), (-14, 0, -10, .5)), drop=12+4*(f % 2), lean=12*(-1)**f, w=w*2, wave=2.)
    elif name == "cast_area":
        r = [0, .44, .8, 1, 1, .6, .35, 0][f]; x, y = 64+sg*(16+6*r), 74-42*r; both = (128-x, y); pose = dict(legs=lunge(i, 8*r, 8*r), stance=1, drop=[2, 10, 3, 0, 0, 3, 3, 0][f], breath=r, w=w, wave=1+.8*r)
    elif name in ("cast_raise", "cast_charge", "cast_queue"):
        r = t if name == "cast_raise" else .85+.15*math.sin(t*TAU); x, y = 64+sg*(16+7*r), 74-34*r; pose = dict(legs=lunge(i, 10*r, 12*r), stance=1-.15*r, drop=5*r, breath=r, w=w, wave=1.3)
    elif name in ("cast_forward", "cast_hold", "hook", "push"):
        th = [.6, 1, 1, .84][f] if name in ("cast_forward", "hook") else .86+.08*math.cos(2.4*f); x = 64+dx*28*th+sg*8*abs(dy); y = 56+dy*15*th; x, y = (64+sg*12, 54+11*th) if i == 2 else (x, y); opened = name != "hook"
        pose = dict(legs=lunge(i, 34*th, 34*th, heel=18*th), stance=.55, drop=15*th, lean=16*th, w=w, wave=1.5)
        if name == "push": pose = walk(i, f/n, .6, False, 14); pose['lean'] = 26; both = (x-sg*16*abs(dy), y-2) if abs(dy) > .1 else (x-2*dx, y-5)
    else: raise KeyError(name)
    hands = [None, None]; hands[k] = cell((x, y)); hands[1-k] = cell(both) if both else back_arm(i, 1-k, -.7 if name in ("cast_forward", "cast_hold", "hook") else -.2)
    pose['arms'] = tuple(hands); pose['open'] = tuple(opened and (q == k or both is not None) for q in (0, 1)); return pose, i, k


# ---- the five conjured weapons ------------------------------------------------------------------------------------
WEAPONS = ("fire", "ice", "lightning", "earth", "water")
ARMED = dict(idle=10, walk=12, run=14, dash=10, charge=8, charge_walk=12, strike1=12, strike2=12, strike3=12, release=12, summon=8)
WINDUP = [0, .32, .76, 1, .42, 0, 0, 0, 0, 0, 0, 0]; IMPACT = [0, 0, 0, 0, .63, 1, 1, .82, .56, .28, .10, 0]; FOLLOW = [0, 0, 0, 0, 0, 0, .56, 1, .87, .43, .22, 0]


def armed(i, f, n, element, clip):
    ang = f*TAU/n; main = right(i) if element != "water" else 1-right(i); x, y = COS[i], SIN[i]; attack = clip.startswith("strike") or clip == "release"; wind, hit, follow = (WINDUP[f], IMPACT[f], FOLLOW[f]) if attack else (0, 0, 0)
    fast = element == "lightning"; heavy = element in ("fire", "earth"); smash = heavy and clip in ("strike3", "release"); charge = rising = 0; direction = -1 if clip == "strike2" else 1; lift = 0.
    if clip == "walk": pose = walk(i, f/n, .95, False)
    elif clip == "charge_walk": pose = walk(i, f/n, 1., False, 10)
    elif clip == "run": pose = run(i, f/n, 1., False)
    elif clip == "idle": pose = dict(legs=lunge(i, 14, 14), stance=.85, drop=7, w=ang, breath=[0, 0, 1, 1, 1, 1, 0, 0, 0, 0][f], wave=.8, blink=f == 8)
    elif clip == "dash": pose = body(i, f, n, "dash"); pose.pop('arms')
    elif clip == "summon": rising = [0, .18, .65, 1, 1, .62, .31, 0][f]; pose = dict(legs=lunge(i, 14, 14), stance=.85, drop=8-4*rising, breath=rising, w=ang, wave=1+.7*rising)
    elif clip == "charge": pose = dict(legs=lunge(i, 26, 30, heel=10), stance=.6, w=ang, wave=1.3)
    else:
        thrust = element == "ice" and clip != "strike3" or fast; big = 1.15 if clip in ("strike3", "release") else 1.
        go = (30*wind+58*hit+16*follow)*big; bk = (34*wind+46*hit+18*follow)*big; pose = dict(legs=lunge(i, go, bk, 'right' if thrust else None, 40*hit+10*wind), stance=1-.65*max(wind, hit, follow*.8), w=ang-.4, wave=1.2+.8*hit)
        pose['lean'] = (-16*wind+hit*(30 if thrust else 22)+8*follow)*big; pose['drop'] = 8+(12*wind+(22 if heavy else 16)*hit+10*follow)*big
        if smash: pose['drop'] -= 16*wind; lift = 2.5*wind-2*hit
        if element == "water": pose['lean'] = 5*wind-(16 if clip in ("strike3", "release") else 8)*follow; pose['drop'] = 9+5*wind+5*follow; pose['legs'] = lunge(i, 26, 26, None, 8+8*follow); pose['stance'] = .6
    if clip in ("charge", "charge_walk"):
        charge = [0, .1, .32, .6, .81, .94, 1, 1][f] if clip == "charge" else 1; pose['drop'] = pose.get('drop', 0)+(8+12*charge if clip == "charge" else 0); pose['lean'] = -9*charge
    def point(depth, lateral, height): return (64+x*depth-y*lateral, 63+y*.5*depth+(abs(x) if i == 4 else x)*.45*lateral+height-lift)      # west mirrors east, so her arm stays below her face
    if heavy:
        across = direction*(1 if element == "fire" else -1); sw = wind-follow; rz = 12-9*wind+14*hit-5*follow-7*charge; side = 6*(1-hit)+across*17*sw+11*charge; up = (4 if element == "earth" else 1)-17*rising-11*charge
        if smash: up += -24*wind+7*follow; side = side*.4+(11 if i in (0, 4) else 21)*wind
        else: up += (-10 if direction == 1 else 6)*sw
        hand = point(rz, side, up)
    elif element == "ice":
        th = wind+charge; side = 6*(1-hit)+(17*(wind-follow) if clip == "strike3" else 0); hand = point(16-12*th+10*hit, side, -4*th-16*rising-4*follow)
    elif fast:
        pair = clip in ("strike3", "strike4", "release")
        def dagger(q):
            d = hit if pair or q == direction else -hit*.48; wide = 16+6*charge+5*wind-8*hit-(16*follow if pair and clip == "strike3" else 0); h = 5-12*rising-7*wind-5*hit+4*follow-8*charge; return point(5+21*d-9*wind, q*wide, h-q*3)
        hand, other = dagger(1), dagger(-1)
    else:
        dr = max(charge, [0, .33, .74, 1, 1, 0, 0, 0, 0, 0, 0, 0][f] if attack else 0); ex = max(dr, hit); depth = 15+11*ex; up = 4*(1-ex)-14*rising+(4*dr if clip == "strike2" else -5*(dr+follow) if clip in ("strike3", "release") else 0)
        hand = point(depth, -6*(1-ex), up); other = point(depth-6-24*dr, 5*(1-ex), up)
    if heavy or element == "ice":                                 # the second hand closes on the shaft, at the angle the game draws it
        sign = -1 if i in (2, 3, 4, 5) else 1
        if attack:
            face = i*math.pi/4
            if smash: st = -math.pi/2+sign*.35; h = max(0, min(1, (f-2)/3)); a = st+((face-st+math.pi) % TAU-math.pi)*h*h*(3-2*h)
            elif element == "ice" and clip != "strike3": a = face
            else: a = face+sign*direction*[-1, -1.2, -1.35, -1.12, -.6, 0, .65, 1.12, 1.38, 1.23, .85, .42][f]
        elif element == "ice": a = math.atan2(-1.55, sign)
        else: a = math.atan2(-.75 if charge or clip == "summon" else .45, sign)
        a = round(a*16/math.pi)*math.pi/16; dist = 16 if element == "ice" else 8; other = ('shaft', a, dist)
    hands = [None, None]; hands[main] = cell(hand); hands[1-main] = other if isinstance(other[0], str) else cell(other); pose['arms'] = tuple(hands); return pose, main


# ---- weapons that fight on their own ------------------------------------------------------------------------------
# She never holds these. Each clip is a short dance phrase: the hand leads, the weapon (conjured_blade.gd) follows the same arc,
# and hair, scarf and off hand settle last. A track is {time: value}; hands are (ahead of her, toward her right, height) in cell pixels.
FLOATING = ("fire",)
GESTURE_FRAMES = dict(strike1=16, strike2=18, strike3=20, dash_strike=14, release=20, summon=12, charge=10, charge_walk=16)


def track(keys_, t):
    ts = sorted(keys_); return PchipInterpolator(ts, np.array([keys_[k] for k in ts], float))(np.clip(t, ts[0], ts[-1]))


PHRASES = {
    # her right arm opens across her body, palm out, as if drawing a curtain
    'strike1': dict(lead={0: (6, -4, 6), .11: (12, -20, -4), .24: (34, 0, -12), .36: (22, 31, -14), .58: (8, 36, -9), .8: (3, 23, 3), 1: (2, 11, 13)},
                    off={0: (3, -11, 13), .14: (4, -16, 6), .34: (-16, -24, 1), .6: (-17, -23, 5), 1: (0, -11, 14)},
                    lean={0: 2, .11: -8, .26: 15, .5: 9, 1: 2}, drop={0: 5, .11: 9, .28: 17, .6: 10, 1: 5}, step={0: .2, .11: .12, .3: 1, .62: .8, 1: .25}, turn={0: 0, 1: 0}, wave={0: 1, .3: 2.1, 1: 1.1}),
    # she turns once on the ball of her foot, arms out, and the weapon circles with her
    'strike2': dict(lead={0: (4, 20, 2), .14: (4, 33, -8), .26: (30, 14, -12), .44: (24, 24, -12), .62: (26, 26, -13), .78: (20, 20, -8), 1: (3, 11, 13)},
                    off={0: (2, -12, 12), .16: (12, -22, -2), .34: (-20, -26, -8), .6: (-22, -27, -7), .8: (-12, -20, 3), 1: (0, -11, 14)},
                    lean={0: 4, .14: -4, .32: 10, .6: 2, 1: 2}, drop={0: 8, .14: 13, .34: 6, .62: 4, .84: 12, 1: 6}, step={0: .4, .14: .5, .34: .35, .62: .2, .84: .6, 1: .3}, turn={0: 0, .16: 0, .74: -8, 1: -8}, wave={0: 1.2, .4: 2.4, .8: 1.8, 1: 1.1}),
    # both hands lift the weapon high, hang for a beat, then bring it down
    'strike3': dict(lead={0: (5, 9, 6), .16: (9, 20, -16), .31: (15, 19, -33), .41: (33, 4, -8), .52: (31, 10, 6), .74: (17, 19, 9), 1: (3, 11, 13)},
                    off={0: (5, -9, 6), .19: (9, -20, -14), .33: (12, -19, -30), .43: (26, -10, -2), .55: (12, -24, 5), .78: (0, -21, 9), 1: (2, -11, 13)},
                    lean={0: 2, .16: -5, .31: -15, .43: 24, .56: 21, .8: 9, 1: 2}, drop={0: 6, .16: 12, .31: 1, .43: 25, .56: 27, .8: 13, 1: 5}, step={0: .2, .2: .15, .31: .2, .43: 1.2, .7: 1.15, 1: .3}, turn={0: 0, 1: 0}, wave={0: 1, .3: 1.6, .5: 2.6, 1: 1.2}),
    # out of a dodge: one hand sends the weapon ahead like a thrown spear
    'dash_strike': dict(lead={0: (-4, 13, 2), .12: (0, 13, -7), .28: (38, 2, -10), .5: (37, 3, -10), .78: (17, 10, 3), 1: (4, 11, 13)},
                    off={0: (-8, -12, 6), .28: (-32, -14, -6), .54: (-30, -15, -2), 1: (0, -11, 14)},
                    lean={0: 22, .28: 24, .52: 18, 1: 3}, drop={0: 24, .28: 22, .55: 17, 1: 6}, step={0: 1.1, .3: 1.3, .56: 1.1, 1: .3}, turn={0: 0, 1: 0}, wave={0: 1.9, .3: 2.4, 1: 1.2}),
    # the raised hand falls and points; the weapon dives into the ground ahead of her
    'release': dict(lead={0: (12, 16, -30), .15: (8, 18, -34), .34: (26, 6, -20), .44: (35, 3, 2), .66: (33, 4, 3), .84: (15, 9, 8), 1: (3, 11, 13)},
                    off={0: (6, -14, 4), .2: (4, -15, -10), .42: (-26, -22, -8), .68: (-22, -20, 0), 1: (0, -11, 14)},
                    lean={0: -7, .15: -13, .42: 24, .68: 20, 1: 3}, drop={0: 14, .15: 5, .43: 27, .68: 26, 1: 6}, step={0: .6, .18: .5, .43: 1.25, .7: 1.2, 1: .3}, turn={0: 0, 1: 0}, wave={0: 1.6, .45: 2.7, 1: 1.2}),
    # choosing a weapon: a small turn of the wrist
    'summon': dict(lead={0: (3, 11, 13), .35: (21, 16, -10), .62: (17, 25, -20), 1: (3, 12, 12)}, off={0: (0, -11, 14), .5: (-3, -14, 9), 1: (0, -11, 14)},
                    lean={0: 1, .5: -3, 1: 1}, drop={0: 4, .5: 1, 1: 4}, step={0: .2, 1: .2}, turn={0: 0, 1: 0}, wave={0: 1, .5: 1.7, 1: 1}),
    # gathering heat: the hand climbs and stays, open, under the hovering weapon
    'charge': dict(lead={0: (5, 14, 4), .5: (11, 17, -18), 1: (12, 16, -30)}, off={0: (3, -12, 11), .6: (6, -15, 6), 1: (6, -14, 4)},
                    lean={0: 2, 1: -7}, drop={0: 6, .4: 15, 1: 14}, step={0: .3, 1: .6}, turn={0: 0, 1: 0}, wave={0: 1, 1: 1.6}),
}


def floating(i, f, n, clip):
    """Returns the pose, the view it is seen from, and her leading hand."""
    main = right(i); x, y = COS[i], SIN[i]; walking = clip == 'charge_walk'; P = PHRASES['charge' if walking else clip]; t = 1. if walking else f/(n-1); w = TAU*(f/n if walking else t)
    v = {k: track(P[k], t) for k in P}; view = (i+int(round(float(v['turn'])))) % 8; spun = abs(float(v['turn'])) > .5 and view != i
    if walking: pose = walk(i, f/n, 1., False, 8); pose['lean'] = float(v['lean'])
    else:
        step = float(v['step'])*(.55 if spun else 1); pose = dict(legs=lunge(view, 34*step, 30*step, heel=26*max(0, step-.3)), stance=1-.5*min(step, 1), drop=float(v['drop']), lean=float(v['lean'])*(.3 if spun else 1), w=w*1.5-.4)
    pose['wave'] = float(v['wave'])
    def at(p, side):
        d, l, h = p; h = h-1.2*math.sin(w) if walking else h
        if i in (1, 2, 3) and side < 0: h += (.7 if i != 2 else .45)*max(0, -d); l *= 1-.5*min(1, max(0, -d)/16)       # an arm swept behind her stays below her face
        if spun:                                                       # mid-turn her arms stay out to either side, whichever way she faces
            out = side*(-np.sign(SIN[view]) if abs(SIN[view]) > .3 else COS[view])*28; return (64+out, 61+h*.7+(3 if side < 0 else -3)*abs(COS[view]))
        return (64+x*d-y*l, 62+y*.42*d+(abs(x) if i == 4 else x)*.40*l+h)
    hands = [None, None]; m = right(view) if spun else main; hands[m] = cell(at(v['lead'], 1)); hands[1-m] = cell(at(v['off'], -1)); pose['arms'] = tuple(hands); pose['open'] = (True, True); return pose, view, m


BODY = dict(idle=10, walk=24, run=16, sprint=16, dash=10, start=4, turn=3, stop=5)
HELD = dict(charge=4, charge_walk=8, imbue_sword=8, magic_slash_1=14, magic_slash_2=14, magic_slash_3=18, magic_spin=22, magic_bow=4, imbue_bow=6, shield=4, shield_walk=8, shield_hit=4, parry=4, shield_lower=4, attack=6, spin=8, bow=6)
GESTURES = dict(death=10, respawn=10, cast_area=8, cast_charge=4, cast_forward=4, cast_hold=2, cast_queue=4, cast_raise=3, hook=4, hurt=4, item_get=3, push=6, self_shock=8)
CLIPS = {**{k: ('body', n) for k, n in BODY.items()}, **{k: ('held', n) for k, n in HELD.items()}, **{k: ('gesture', n) for k, n in GESTURES.items()}, **{f'arsenal_{e}_{c}': ('armed', n) for e in WEAPONS if e not in FLOATING for c, n in ARMED.items()}, **{f'arsenal_{e}_{c}': ('floating', n) for e in FLOATING for c, n in GESTURE_FRAMES.items()}, 'arsenal_lightning_strike4': ('armed', 12)}
