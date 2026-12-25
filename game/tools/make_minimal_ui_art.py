#!/usr/bin/env python3
"""Minimal UI frames (Dec 2026 UI redesign): flat panels with a 1 px border and
chamfered corners, plus the button states, as small 9-slice textures.

Colours and states follow the PixelLab UI kit "kiana_ui_minimal_kit"
(template c2e06ce1-46ca-4239-800b-d243f2974b52, states job fbceb12f): selected =
lighter face with a gold edge, pressed = ink face with a gold edge, disabled =
flat face with a dim edge. The kit draws them at 256 px; here they are redrawn at
native size with 1 px lines so they match the approved mockup.

    python3 game/tools/make_minimal_ui_art.py

Every pixel is fully opaque or fully transparent. The subtle panel transparency is
applied in the theme (StyleBoxTexture modulate), not in the art.
"""
import os
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "ui", "min")

INK = (20, 16, 42, 255)
FILL = (26, 28, 64, 255)
RAISE = (36, 40, 86, 255)
LINE = (56, 66, 128, 255)
MUTED = (92, 106, 168, 255)
GOLD = (255, 214, 92, 255)
TEAL = (78, 240, 208, 255)
CLEAR = (0, 0, 0, 0)


def frame(fill, line, size=6):
    """size x size: 1 px border, corner pixels cut. 9-slice margins: 2 px."""
    im = Image.new("RGBA", (size, size), fill)
    for i in range(size):
        for p in ((i, 0), (i, size - 1), (0, i), (size - 1, i)):
            im.putpixel(p, line)
    for p in ((0, 0), (size - 1, 0), (0, size - 1), (size - 1, size - 1)):
        im.putpixel(p, CLEAR)
    return im


def save(im, name):
    im.save(os.path.join(OUT, name))


def main():
    os.makedirs(OUT, exist_ok=True)
    save(frame(FILL, LINE), "panel.png")            # every panel and box
    save(frame(RAISE, LINE), "panel_raised.png")    # slots, chips, portrait frame, key hints
    save(frame(LINE, GOLD), "button_selected.png")  # focus / hover
    save(frame(INK, GOLD), "button_pressed.png")
    save(frame(FILL, LINE), "button_disabled.png")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
