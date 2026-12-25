"""Draws the touch controls for The Legend of Kiana.
Run: python3 make_ui_art.py <game_dir>
Everything is drawn at native resolution (1 px = 1 game px). The hearts are drawn while playing
(scenes/ui/arena_badges.gd), panels and buttons by make_minimal_ui_art.py."""
import sys, os
from PIL import Image, ImageDraw

OUT = os.path.join(sys.argv[1], "assets/ui")
os.makedirs(OUT, exist_ok=True)

OUTLINE = (20, 16, 42, 255)
GOLD = (255, 214, 92, 255)
GOLD_MID = (232, 160, 48, 255)
NAVY = (36, 40, 86, 255)
NAVY_LO = (26, 28, 64, 255)
NAVY_HI = (56, 66, 128, 255)


def save(img, name):
    img.save(os.path.join(OUT, name))


def circle_button(r, fill, rim, alpha=170):
    size = r * 2
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([0, 0, size - 1, size - 1], fill=OUTLINE[:3] + (alpha,))
    d.ellipse([1, 1, size - 2, size - 2], fill=rim[:3] + (alpha,))
    d.ellipse([3, 3, size - 4, size - 4], fill=fill[:3] + (alpha,))
    d.arc([3, 3, size - 4, size - 4], 200, 290, fill=(255, 255, 255, alpha))
    return img

save(circle_button(14, NAVY, GOLD_MID), "touch_button.png")
save(circle_button(14, (92, 74, 168, 255), GOLD, 230), "touch_button_pressed.png")
save(circle_button(28, NAVY_LO, NAVY_HI, 110), "touch_stick_base.png")
save(circle_button(11, NAVY_HI, GOLD_MID, 200), "touch_stick_knob.png")
print("ok", OUT)
