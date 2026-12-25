#!/usr/bin/env python3
"""Draws the block sheet of the arena's tile layer from the collision shapes in its own TileSet.

    python3 game/tools/make_arena_blocks.py
    -> game/assets/tiles/arena_blocks.png   64 x 128, 16 px tiles: sand is floor, violet is solid

You see it only in the Godot editor. In the game scripts/systems/moonwell.gd hides the layer
under the painted scene and keeps its collision.
"""
import os
import re
from PIL import Image, ImageDraw

TILES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "tiles")
FLOOR, SOLID, EDGE = (214, 176, 120), (74, 62, 116), (44, 34, 78)

text = open(os.path.join(TILES, "arena_blocks.tres"), encoding="utf8").read()
sheet = Image.new("RGB", (64, 128), FLOOR)
draw = ImageDraw.Draw(sheet)
shape = r"^(\d+):(\d+)/0/physics_layer_0/polygon_\d+/points = PackedVector2Array\((.*)\)$"
for x, y, numbers in re.findall(shape, text, re.M):
    n = [float(v) for v in numbers.split(",")]
    left, top = int(x) * 16 + 8, int(y) * 16 + 8
    points = [(left + min(7, n[i]), top + min(7, n[i + 1])) for i in range(0, len(n), 2)]
    draw.polygon(points, SOLID, EDGE)
sheet.save(os.path.join(TILES, "arena_blocks.png"))
