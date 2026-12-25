"""Faces are drawn by hand, pixel by pixel, and laid on the clay head in whole pixels. Only skin takes them, so hair
falls over them. One drawing for the front and one for three quarters (looking right; the left one is its mirror).

D lash, w white, P dark iris, I light iris, s soft skin shadow, b brow, m mouth, r blush, h glint, . nothing"""
import numpy as np

from clay import hexes

EYES = {
    "open": (["b.bb.....bb.b",
              ".............",
              "D...........D",
              "DDDDD...DDDDD",
              "DwPPw...wPPwD",
              ".wIIw...wIIw.",
              "..ss.....ss..",
              "rr....s....rr",
              ".............",
              "......mm....."],
             ["b.bbb....bb",
              "...........",
              "D..........",
              "DDDDD..DDDD",
              "DwPPw..PPwD",
              ".wIIw..IIw.",
              "..ss....s..",
              "rr.....s..r",
              "...........",
              "......mm..."]),
    "fierce": (["bb.........bb",
                "..bb.....bb..",
                "DD..b...b..DD",
                ".DDDD...DDDD.",
                "..PPw...wPP..",
                "..IIw...wII..",
                "..ss.....ss..",
                "......s......",
                "....mmmmm....",
                ".....wmw....."],
               ["bb.........",
                "..bb.....bb",
                "DD..b...b..",
                ".DDDD...DDD",
                "..PPw...PP.",
                "..IIw...II.",
                "..ss....s..",
                "........s..",
                ".....mmmm..",
                "......wm..."]),
    "hurt": (["...........",
              "..bb.....bb..",
              "bb.........bb",
              ".DD.......DD.",
              "...DD...DD...",
              ".DD.......DD.",
              ".............",
              "rr....s....rr",
              ".....mmm.....",
              ".....mmm....."],
             ["...........",
              "..bb....b..",
              "bb.......bb",
              ".DD......D.",
              "...DD...D..",
              ".DD......D.",
              "...........",
              "rr......s..",
              "......mmm..",
              "......mmm.."]),
    "shut": (["..bb.....bb..",
              "bb.........bb",
              ".............",
              ".............",
              "D...D...D...D",
              ".DDD.....DDD.",
              ".............",
              "rr....s....rr",
              ".............",
              ".....mm......"],
             ["..bb.....b.",
              "bb........b",
              "...........",
              "...........",
              "D...D...D.D",
              ".DDD.....D.",
              "...........",
              "rr......s..",
              "...........",
              ".......mm.."]),
}
ORDER = ["open", "fierce", "hurt", "shut"]


def face(clay, b, cam, look, colours, turn, up=1.0, move=None):
    """A stamp for `picture`. look: index into ORDER. colours: letter -> hex. turn: where the head looks on the screen."""
    turn = (turn + 180) % 360 - 180
    if abs(turn) > 100:
        return None
    side = abs(turn) > 18
    rows = EYES[ORDER[int(round(look))]][int(side)]
    if side and turn < 0:
        rows = [r[::-1] for r in rows]
    spot = b.head + b.skull @ np.array([0, -up, 6.6 if side else 9.0])
    if move is not None:
        spot = move(spot)
    x, y, near = cam(spot)
    skin = clay.parts["face"]
    pal = {k: hexes(v)[0] for k, v in colours.items()}

    def stamp(z, part, out):
        wide = max(map(len, rows))
        x0, y0 = int(round(x - wide / 2)), int(round(y - 5))
        for j, row in enumerate(rows):
            for i, c in enumerate(row):
                px, py = x0 + i, y0 + j
                if c in pal and 0 <= py < out.shape[0] and 0 <= px < out.shape[1] and part[py, px] // 2 == skin:
                    out[py, px, :3] = pal[c]
    return stamp
