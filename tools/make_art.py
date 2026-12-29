"""Draws all the ORIGINAL art of Pahina 404 as small PNG files.

    python tools/make_art.py

Characters, portraits, Ngat, Tala, props, bookmarks and story pictures are made here.
Furniture comes from Kenney's CC0 packs (see CREDITS.md). You can open any PNG in
LibreSprite or Piskel and repaint it; just do not run this script again afterwards.
"""

import os
import random
import struct
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

sys.path.insert(0, str(Path(__file__).parent))
import tiles

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "images"
pygame.init()
pygame.display.set_mode((1, 1))

INK = (43, 36, 64)
PAPER = (244, 233, 208)
CREAM = (255, 247, 228)
GOLD = (255, 201, 92)
BLUE = (92, 140, 214)


def surf(w, h):
    return pygame.Surface((w, h), pygame.SRCALPHA)


def rect(s, color, x, y, w, h):
    pygame.draw.rect(s, color, (x, y, w, h))


def dots(s, color, points):
    for p in points:
        s.set_at(p, color)


def shade(color, amount):
    return tuple(max(0, min(255, int(c * amount))) for c in color[:3])


def outline(s, color=INK):
    """Dark edge around everything that is drawn."""
    w, h = s.get_size()
    solid = {(x, y) for x in range(w) for y in range(h) if s.get_at((x, y))[3] > 0}
    for x in range(w):
        for y in range(h):
            if (x, y) not in solid and any(
                    p in solid for p in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))):
                s.set_at((x, y), (*color, 255))
    return s


def save(s, *parts):
    path = OUT.joinpath(*parts)
    path.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(s, path)


# ------------------------------------------------------------------ people

PEOPLE = {
    "player": dict(skin=(224, 172, 128), hair=(74, 52, 60), style="messy", shirt=(236, 178, 70),
                   legs=(66, 84, 128), lanyard=(76, 170, 160), pack=(168, 84, 84)),
    "jj": dict(skin=(206, 150, 106), hair=(38, 32, 46), style="spiky", shirt=(76, 158, 214),
               legs=(60, 62, 88), lanyard=(240, 240, 240)),
    "enzo": dict(skin=(230, 180, 138), hair=(96, 58, 40), style="curly", shirt=(222, 92, 74),
                 legs=(74, 66, 80), apron=(250, 240, 220)),
    "anjela": dict(skin=(232, 184, 146), hair=(52, 34, 44), style="long", shirt=(126, 98, 186),
                   legs=(54, 50, 84), lanyard=GOLD, glasses=True),
    "juan": dict(skin=(190, 132, 90), hair=(34, 28, 38), style="curly", shirt=(110, 178, 108),
                 legs=(86, 78, 70), lanyard=(240, 240, 240)),
    "angelo": dict(skin=(226, 174, 130), hair=(48, 38, 48), style="neat", shirt=(244, 244, 248),
                   legs=(48, 56, 92), tie=(206, 66, 78)),
    "hairodin": dict(skin=(196, 142, 100), hair=(30, 28, 40), style="neat", shirt=(64, 140, 126),
                     legs=(70, 62, 66), lanyard=GOLD, beard=True),
    "bing": dict(skin=(214, 160, 116), hair=(84, 70, 80), style="bun", shirt=(238, 142, 158),
                 legs=(120, 86, 98), apron=(252, 250, 236)),
    "isko": dict(skin=(182, 126, 86), hair=(150, 146, 156), style="cap", shirt=(208, 216, 226),
                 legs=(44, 48, 76), tie=(44, 48, 76)),
    "ramil": dict(skin=(204, 150, 110), hair=(110, 104, 112), style="neat", shirt=(178, 140, 100),
                  legs=(70, 62, 70), glasses=True, tie=(92, 70, 60)),
    "dalisay": dict(skin=(222, 172, 134), hair=(122, 104, 116), style="bun", shirt=(94, 120, 166),
                    legs=(70, 74, 110), glasses=True),
    "tala": dict(skin=(214, 206, 226), hair=(92, 104, 158), style="long", shirt=(150, 178, 226),
                 legs=(120, 134, 190), star=True, faded=True),
}


def person(spec, facing, frame):
    """One 16x24 sprite. frame 0 = standing, 1 and 2 = steps."""
    s = surf(16, 24)
    skin, hair, shirt, legs = spec["skin"], spec["hair"], spec["shirt"], spec["legs"]
    dark = shade(shirt, 0.8)
    side = facing in ("left", "right")       # drawn facing left, flipped for right
    back = facing == "up"
    left_up, right_up = (1 if frame == 1 else 0), (1 if frame == 2 else 0)

    # legs and shoes
    if side:
        spread = 2 if frame else 0
        rect(s, shade(legs, 0.8), 7 + spread // 2, 18, 2, 4)
        rect(s, legs, 6 - spread // 2, 18, 3, 4)
        rect(s, INK, 5 - spread // 2, 21, 3, 2)
    else:
        rect(s, legs, 5, 18, 3, 4 - left_up)
        rect(s, legs, 8, 18, 3, 4 - right_up)
        rect(s, INK, 5, 21 - left_up, 3, 2)
        rect(s, INK, 8, 21 - right_up, 3, 2)
        s.set_at((8, 19), shade(legs, 0.75))

    # backpack, behind the body when seen from the front or the side
    if spec.get("pack") and side:
        rect(s, spec["pack"], 10, 11, 3, 6)

    # body
    if side:
        rect(s, shirt, 5, 11, 6, 8)
        rect(s, dark, 9, 12, 2, 7)
        rect(s, shade(shirt, 0.9), 7, 12, 2, 4)
        rect(s, skin, 7, 16, 2, 1)
    else:
        rect(s, shirt, 4, 11, 8, 8)
        rect(s, dark, 4, 17, 8, 2)
        rect(s, dark, 3, 12 + left_up, 1, 4)
        rect(s, dark, 12, 12 + right_up, 1, 4)
        s.set_at((3, 16 + left_up), skin)
        s.set_at((12, 16 + right_up), skin)
    if spec.get("apron") and not back:
        rect(s, spec["apron"], 5, 13, 5 if side else 6, 6)
    if spec.get("tie") and not back and not side:
        rect(s, spec["tie"], 7, 11, 2, 5)
    if spec.get("lanyard") and not back:
        c = spec["lanyard"]
        if side:
            dots(s, c, [(5, 12), (5, 13), (6, 14)])
        else:
            dots(s, c, [(5, 11), (10, 11), (6, 12), (9, 12), (6, 13), (9, 13), (7, 14), (8, 14)])
            rect(s, CREAM, 7, 15, 2, 2)
    if spec.get("pack") and not side:
        if back:
            rect(s, spec["pack"], 5, 11, 6, 7)
            rect(s, shade(spec["pack"], 0.75), 6, 14, 4, 3)
        else:
            dots(s, spec["pack"], [(4, 11), (4, 12), (4, 13), (11, 11), (11, 12), (11, 13)])

    # head
    rect(s, skin, 4, 2, 8, 9)
    rect(s, skin, 3, 3, 10, 7)
    style = spec["style"]
    if back:
        rect(s, hair, 3, 2, 10, 7)
        rect(s, hair, 4, 1, 8, 9)
        if style == "long":
            rect(s, hair, 3, 8, 10, 7)
    elif side:
        rect(s, hair, 4, 1, 8, 3)
        rect(s, hair, 8, 2, 5, 6)
        rect(s, hair, 3, 2, 3, 2)
        if style == "long":
            rect(s, hair, 9, 6, 4, 9)
        rect(s, INK, 4, 6, 1, 2)
        s.set_at((3, 9), shade(skin, 0.75))
        s.set_at((8, 7), shade(skin, 0.85))
        if spec.get("glasses"):
            dots(s, BLUE, [(3, 6), (3, 7), (5, 6), (5, 7), (6, 6), (7, 6), (4, 5), (4, 8)])
        if spec.get("beard"):
            rect(s, hair, 4, 10, 5, 1)
    else:
        rect(s, hair, 4, 1, 8, 3)
        rect(s, hair, 3, 2, 10, 2)
        dots(s, hair, [(3, 4), (12, 4), (3, 5), (12, 5), (4, 4), (11, 4), (5, 4)])
        if style == "long":
            rect(s, hair, 3, 4, 1, 11)
            rect(s, hair, 12, 4, 1, 11)
        if style == "messy":
            dots(s, hair, [(3, 6), (12, 6), (6, 4), (7, 4), (8, 5), (9, 4)])
        rect(s, INK, 5, 6, 1, 2)
        rect(s, INK, 10, 6, 1, 2)
        dots(s, shade(skin, 0.86), [(4, 8), (11, 8)])
        rect(s, shade(skin, 0.65), 7, 9, 2, 1)
        if spec.get("glasses"):
            dots(s, BLUE, [(4, 5), (5, 5), (6, 6), (6, 7), (4, 6), (4, 7), (5, 8), (7, 6), (8, 6),
                           (9, 6), (9, 7), (10, 5), (11, 5), (11, 6), (11, 7), (10, 8)])
        if spec.get("beard"):
            rect(s, hair, 5, 10, 6, 1)
            dots(s, hair, [(4, 9), (11, 9)])
    if style == "spiky":
        dots(s, hair, [(4, 0), (6, 0), (9, 0), (11, 0), (13, 2), (2, 2)])
    if style == "messy":
        dots(s, hair, [(5, 0), (6, 0), (10, 0), (13, 3), (2, 3)])
    if style == "curly":
        rect(s, hair, 3, 1, 10, 2)
        dots(s, hair, [(2, 3), (13, 3), (2, 4), (13, 4), (5, 0), (8, 0), (10, 0)])
    if style == "bun":
        rect(s, hair, 6, 0, 4, 2)
    if style == "cap":
        rect(s, (44, 48, 76), 3, 1, 10, 3)
        if side:
            rect(s, (30, 32, 54), 1, 3, 5, 1)
        elif not back:
            rect(s, (30, 32, 54), 3, 3, 10, 1)
            rect(s, GOLD, 7, 1, 2, 1)
    if spec.get("star") and not back:
        dots(s, GOLD, [(10, 2), (11, 1), (11, 2), (11, 3), (12, 2)])
    outline(s)
    if spec.get("faded"):
        for y in (6, 13, 16):                # missing lines, like skipped words
            for x in range(16):
                if (x + y) % 3 and s.get_at((x, y))[3]:
                    c = s.get_at((x, y))
                    s.set_at((x, y), (c[0], c[1], c[2], 60))
        s.fill((255, 255, 255, 205), special_flags=pygame.BLEND_RGBA_MULT)
    return pygame.transform.flip(s, True, False) if facing == "right" else s


def people_sheets():
    for name, spec in PEOPLE.items():
        sheet = surf(48, 96)
        for r, facing in enumerate(("down", "up", "left", "right")):
            for f in range(3):
                sheet.blit(person(spec, facing, f), (f * 16, r * 24))
        save(sheet, "sprites", f"{name}.png")


# ------------------------------------------------------------------ portraits

def portrait(spec, mood):
    s = surf(40, 40)
    skin, hair, shirt = spec["skin"], spec["hair"], spec["shirt"]
    style = spec["style"]
    if style == "long":
        rect(s, shade(hair, 0.8), 7, 10, 26, 26)
    # shoulders
    pygame.draw.ellipse(s, shirt, (4, 30, 32, 20))
    rect(s, shade(skin, 0.8), 17, 28, 6, 5)
    if spec.get("pack"):
        rect(s, spec["pack"], 8, 32, 3, 8)
        rect(s, spec["pack"], 29, 32, 3, 8)
    if spec.get("apron"):
        rect(s, spec["apron"], 12, 34, 16, 6)
    if spec.get("lanyard"):
        pygame.draw.line(s, spec["lanyard"], (14, 31), (19, 39))
        pygame.draw.line(s, spec["lanyard"], (25, 31), (20, 39))
    if spec.get("tie"):
        pygame.draw.polygon(s, spec["tie"], [(18, 32), (22, 32), (21, 39), (19, 39)])
    # face
    pygame.draw.ellipse(s, skin, (9, 7, 22, 25))
    rect(s, skin, 8, 18, 2, 5)
    rect(s, skin, 30, 18, 2, 5)
    # hair
    pygame.draw.ellipse(s, hair, (8, 4, 24, 14))
    pygame.draw.ellipse(s, skin, (11, 12, 18, 12))
    if style == "long":
        rect(s, hair, 7, 11, 4, 24)
        rect(s, hair, 29, 11, 4, 24)
        pygame.draw.polygon(s, hair, [(10, 9), (24, 8), (12, 16)])
    elif style == "messy":
        rect(s, hair, 8, 10, 3, 9)
        rect(s, hair, 29, 10, 3, 9)
        for tuft in ([(9, 10), (20, 9), (13, 17)], [(17, 9), (27, 9), (21, 15)],
                     [(25, 9), (31, 9), (29, 16)], [(13, 6), (12, 1), (19, 5)],
                     [(22, 5), (27, 1), (28, 7)]):
            pygame.draw.polygon(s, hair, tuft)
    elif style == "spiky":
        for x in range(8, 32, 5):
            pygame.draw.polygon(s, hair, [(x, 10), (x + 3, 1), (x + 6, 10)])
        rect(s, hair, 8, 10, 3, 8)
        rect(s, hair, 29, 10, 3, 8)
    elif style == "curly":
        for x, y in ((9, 9), (13, 6), (18, 5), (23, 6), (28, 8), (31, 12), (8, 13)):
            pygame.draw.circle(s, hair, (x, y), 4)
    elif style == "neat":
        pygame.draw.polygon(s, hair, [(9, 13), (12, 5), (30, 7), (31, 15), (28, 12), (14, 11)])
    elif style == "bun":
        pygame.draw.circle(s, hair, (20, 4), 4)
        rect(s, hair, 8, 10, 3, 8)
        rect(s, hair, 29, 10, 3, 8)
    elif style == "cap":
        rect(s, (44, 48, 76), 8, 5, 24, 7)
        rect(s, (30, 32, 54), 6, 12, 28, 2)
        rect(s, GOLD, 18, 7, 4, 3)
    # eyes, brows and mouth by mood
    brow = shade(hair, 0.8)
    for x, inward in ((14, 1), (24, -1)):
        if mood == "happy":
            dots(s, INK, [(x - 1, 21), (x, 20), (x + 1, 20), (x + 2, 21)])
        elif mood == "shock":
            rect(s, CREAM, x - 1, 18, 4, 5)
            rect(s, INK, x, 19, 2, 3)
        else:
            rect(s, INK, x, 19, 2, 4)
            s.set_at((x, 19), CREAM)
        if mood == "sad":
            up, down = (x + 2, x - 1) if inward > 0 else (x - 1, x + 2)
            pygame.draw.line(s, brow, (up, 15), (down, 17))
        elif mood == "shock":
            rect(s, brow, x - 1, 14, 4, 1)
        else:
            rect(s, brow, x - 1, 16, 4, 1)
    lip = shade(skin, 0.55)
    if mood == "happy":
        rect(s, lip, 17, 26, 6, 1)
        rect(s, (190, 80, 90), 18, 27, 4, 1)
        dots(s, lip, [(16, 25), (23, 25)])
        for x in (12, 26):
            rect(s, (236, 140, 130), x, 24, 2, 1)
    elif mood == "sad":
        rect(s, lip, 18, 27, 4, 1)
        dots(s, lip, [(17, 28), (22, 28)])
        dots(s, (150, 200, 250), [(26, 24), (26, 25)])
    elif mood == "shock":
        pygame.draw.ellipse(s, (120, 50, 64), (18, 25, 4, 5))
    else:
        rect(s, lip, 18, 27, 4, 1)
    if spec.get("glasses"):
        for x in (12, 22):
            pygame.draw.rect(s, BLUE, (x, 17, 7, 7), 1)
        rect(s, BLUE, 19, 19, 3, 1)
    if spec.get("beard"):
        rect(s, hair, 14, 29, 12, 2)
        rect(s, hair, 11, 25, 2, 4)
        rect(s, hair, 27, 25, 2, 4)
    if spec.get("star"):
        pygame.draw.polygon(s, GOLD, [(28, 5), (29, 8), (32, 8), (30, 10), (31, 13), (28, 11),
                                      (25, 13), (26, 10), (24, 8), (27, 8)])
    outline(s)
    if spec.get("faded"):
        rng = random.Random(7)
        for y in (9, 15, 24, 31, 36):
            x0 = rng.randint(2, 20)
            for x in range(x0, x0 + rng.randint(9, 16)):
                c = s.get_at((min(x, 39), y))
                s.set_at((min(x, 39), y), (c[0], c[1], c[2], c[3] // 5))
    return s


# ------------------------------------------------------------------ Ngat

NGAT = (52, 44, 82)
NGAT_LIGHT = (84, 74, 124)
RIBBON = (224, 86, 96)


def ngat_sprite(facing, frame):
    """A drop of ink with dog-eared page corners for ears and a bookmark-ribbon tail."""
    s = surf(16, 16)
    bob = 1 if frame == 1 else 0
    pygame.draw.ellipse(s, NGAT, (3, 5 + bob, 10, 9 - bob))
    rect(s, NGAT, 4, 12, 3, 2)
    rect(s, NGAT, 9, 12, 3, 2)
    for x, flip in ((3, 1), (10, -1)):       # folded paper ears
        tri = [(x, 6 + bob), (x + 3, 6 + bob), (x + (0 if flip > 0 else 3), 2 + bob)]
        pygame.draw.polygon(s, PAPER, tri)
        s.set_at((x + 1, 5 + bob), (200, 184, 150))
    if facing == "up":
        rect(s, RIBBON, 7, 9 + bob, 2, 4)
    else:
        ex = {"down": (5, 9), "left": (4, 7), "right": (7, 10)}[facing]
        for x in ex:
            rect(s, CREAM, x, 8 + bob, 2, 3)
            s.set_at((x + (0 if facing == "left" else 1), 9 + bob), INK)
        rect(s, NGAT_LIGHT, 6, 12, 3, 1)
        tail_x = 13 if facing != "right" else 1
        rect(s, RIBBON, tail_x, 9 + bob, 2, 3)
        s.set_at((tail_x + (0 if facing != "right" else 1), 12 + bob), RIBBON)
    return outline(s, (24, 18, 44))


def ngat_portrait(mood, big=False):
    s = surf(40, 40)
    body = (38, 30, 62) if big else NGAT
    pygame.draw.ellipse(s, body, (5, 11, 30, 30))
    rect(s, body, 5, 26, 30, 14)
    pygame.draw.polygon(s, PAPER, [(6, 16), (14, 12), (5, 2)])
    pygame.draw.polygon(s, PAPER, [(34, 16), (26, 12), (35, 2)])
    pygame.draw.polygon(s, (204, 188, 154), [(6, 16), (14, 12), (9, 9)])
    pygame.draw.polygon(s, (204, 188, 154), [(34, 16), (26, 12), (31, 9)])
    if big:
        rng = random.Random(4)
        for _ in range(26):                  # swallowed words under the skin
            x, y = rng.randint(7, 29), rng.randint(15, 38)
            rect(s, (92, 80, 140), x, y, rng.randint(2, 5), 1)
    eye = CREAM
    for x in (11, 22):
        if mood == "happy":
            pygame.draw.lines(s, eye, False, [(x, 23), (x + 3, 20), (x + 6, 23)], 2)
        elif mood == "shock":
            pygame.draw.circle(s, eye, (x + 3, 21), 5)
            rect(s, INK, x + 2, 20, 2, 2)
        else:
            pygame.draw.ellipse(s, eye, (x, 17, 7, 9))
            rect(s, INK, x + 3, 20, 3, 4)
            s.set_at((x + 3, 20), CREAM)
            if mood == "sad":
                inner, outer = (x + 6, x) if x < 20 else (x, x + 6)
                pygame.draw.polygon(s, body, [(outer - 1, 16), (outer + 1, 21), (inner, 16)])
    if mood == "happy":
        pygame.draw.arc(s, eye, (15, 24, 10, 8), 3.3, 6.1, 1)
    elif mood == "shock":
        pygame.draw.ellipse(s, (110, 90, 160), (17, 28, 6, 7))
    elif mood == "sad":
        rect(s, eye, 18, 31, 4, 1)
        dots(s, eye, [(17, 32), (22, 32)])
        rect(s, (120, 150, 240), 12, 27, 2, 4)
    else:
        rect(s, eye, 17, 30, 5, 1)
        s.set_at((22, 29), eye)
    rect(s, BLUE, 19, 34, 2, 2)              # a little stolen ink on the chin
    return outline(s, (18, 12, 36))


def big_ngat():
    """64x60: fills the aisle, but its eyes stay small and worried."""
    s = surf(64, 60)
    body = (38, 30, 62)
    pygame.draw.ellipse(s, body, (2, 12, 60, 54))
    rect(s, body, 2, 38, 60, 20)
    pygame.draw.polygon(s, PAPER, [(6, 24), (22, 14), (4, 1)])
    pygame.draw.polygon(s, PAPER, [(58, 24), (42, 14), (60, 1)])
    pygame.draw.polygon(s, (204, 188, 154), [(6, 24), (22, 14), (12, 11)])
    pygame.draw.polygon(s, (204, 188, 154), [(58, 24), (42, 14), (52, 11)])
    rng = random.Random(9)
    for _ in range(70):
        x, y = rng.randint(5, 54), rng.randint(20, 56)
        rect(s, (84, 72, 130) if rng.random() < .7 else (120, 106, 172), x, y, rng.randint(2, 6), 1)
    for x in (19, 37):
        pygame.draw.ellipse(s, CREAM, (x, 26, 9, 11))
        rect(s, INK, x + 3, 30, 4, 5)
        rect(s, CREAM, x + 3, 30, 1, 1)
        rect(s, (120, 150, 240), x + 3, 37, 2, 6)
    pygame.draw.arc(s, CREAM, (25, 43, 14, 10), 0.4, 2.7, 1)
    pygame.draw.polygon(s, RIBBON, [(28, 55), (36, 55), (36, 60), (32, 57), (28, 60)])
    return outline(s, (18, 12, 36))


def creatures():
    sheet = surf(32, 64)
    for r, facing in enumerate(("down", "up", "left", "right")):
        for f in range(2):
            sheet.blit(ngat_sprite(facing, f), (f * 16, r * 16))
    save(sheet, "sprites", "ngat.png")
    save(big_ngat(), "sprites", "bigngat.png")
    moods = ("neutral", "happy", "sad", "shock")
    for who, spec in PEOPLE.items():
        for mood in moods:
            save(portrait(spec, mood), "portraits", f"{who}_{mood}.png")
    for mood in moods:
        save(ngat_portrait(mood), "portraits", f"ngat_{mood}.png")
        save(ngat_portrait(mood, True), "portraits", f"ngatbig_{mood}.png")
    # the canteen cat
    cat = surf(16, 16)
    pygame.draw.ellipse(cat, (238, 160, 84), (3, 7, 10, 7))
    pygame.draw.circle(cat, (238, 160, 84), (6, 6), 3)
    dots(cat, (238, 160, 84), [(4, 2), (8, 2)])
    dots(cat, INK, [(5, 6), (7, 6)])
    rect(cat, CREAM, 5, 8, 3, 2)
    rect(cat, (204, 122, 60), 9, 8, 1, 4)
    rect(cat, (204, 122, 60), 11, 8, 1, 4)
    pygame.draw.lines(cat, (238, 160, 84), False, [(12, 11), (14, 9), (14, 6)])
    save(outline(cat), "sprites", "cat.png")
    # a loose page
    page = surf(16, 16)
    pygame.draw.polygon(page, PAPER, [(3, 5), (11, 3), (13, 11), (5, 13)])
    for i in range(3):
        pygame.draw.line(page, (150, 130, 130), (5, 6 + i * 2), (10, 5 + i * 2))
    save(outline(page), "sprites", "page.png")
    crumbs = surf(16, 16)
    for x, y in ((3, 9), (6, 11), (9, 8), (12, 12), (7, 6), (11, 5), (4, 13)):
        rect(crumbs, INK, x, y, 2, 1)
        crumbs.set_at((x, y - 1), INK)
    save(crumbs, "sprites", "crumbs.png")


def bookmarks():
    """The save point: an open ribbon bookmark that floats and glows. Four frames."""
    sheet = surf(64, 24)
    for f in range(4):
        s = surf(16, 24)
        lift = (0, 1, 2, 1)[f]
        glow = surf(16, 24)
        for r, a in ((7, 36), (5, 56)):
            pygame.draw.circle(glow, (255, 214, 120, a), (8, 11 - lift), r)
        s.blit(glow, (0, 0))
        top = 5 - lift
        pygame.draw.polygon(s, (255, 122, 96), [(5, top), (11, top), (11, top + 12), (8, top + 9),
                                                (5, top + 12)])
        rect(s, (255, 170, 130), 5, top, 2, 10)
        dots(s, CREAM, [(7, top + 2), (8, top + 2), (9, top + 2), (6, top + 3), (10, top + 3),
                        (7, top + 4), (8, top + 4), (9, top + 4)])      # a small open eye
        dots(s, INK, [(8, top + 3)])
        rect(s, GOLD, 5, top - 1, 6, 1)
        if f % 2 == 0:
            dots(s, (255, 244, 200), [(2, 6), (13, 9), (3, 15)])
        else:
            dots(s, (255, 244, 200), [(13, 4), (2, 11), (12, 16)])
        rect(s, (0, 0, 0, 60), 6, 21, 4, 1)
        sheet.blit(s, (f * 16, 0))
    save(sheet, "sprites", "bookmark.png")


# ------------------------------------------------------------------ tiles

THEME_COLORS = {          # floor, floor line, wall cap, wall, trim
    "hall": ((206, 178, 146), (188, 158, 126), (70, 60, 92), (226, 206, 176), (150, 98, 78)),
    "canteen": ((224, 204, 170), (206, 150, 116), (72, 58, 74), (248, 222, 160), (204, 98, 70)),
    "classrooms": ((186, 144, 106), (166, 124, 90), (62, 66, 92), (196, 216, 204), (92, 132, 118)),
    "council": ((150, 112, 124), (136, 98, 112), (58, 48, 82), (214, 196, 222), (120, 84, 146)),
    "faculty": ((172, 180, 188), (154, 162, 172), (60, 64, 88), (214, 220, 222), (104, 122, 146)),
    "library": ((128, 96, 88), (112, 82, 76), (44, 38, 66), (122, 108, 142), (82, 66, 104)),
}


def theme_row(name):
    floor, line, cap, wall, trim = THEME_COLORS[name]
    row = surf(16 * 6, 16)
    a, b = surf(16, 16), surf(16, 16)
    for s, c in ((a, floor), (b, shade(floor, 0.965))):
        s.fill(c)
        if name in ("classrooms", "library", "council"):      # wooden planks
            for y in (0, 5, 10, 15):
                rect(s, line, 0, y, 16, 1)
            off = 4 if s is a else 11
            rect(s, line, off, 0, 1, 5)
            rect(s, line, (off + 7) % 16, 5, 1, 5)
            rect(s, line, off, 10, 1, 5)
        else:                                                 # square tiles
            rect(s, line, 0, 0, 16, 1)
            rect(s, line, 0, 0, 1, 16)
            rect(s, shade(c, 1.05), 1, 1, 15, 1)
    if name == "canteen":
        b.fill((232, 160, 122))
        rect(b, line, 0, 0, 16, 1)
        rect(b, line, 0, 0, 1, 16)
    c = surf(16, 16)
    c.fill(cap)
    top, low = surf(16, 16), surf(16, 16)
    top.fill(wall)
    rect(top, shade(cap, 1.3), 0, 0, 16, 2)
    rect(top, shade(wall, 0.9), 0, 2, 16, 1)
    low.fill(wall)
    rect(low, trim, 0, 6, 16, 9)
    rect(low, shade(trim, 1.2), 0, 6, 16, 1)
    rect(low, shade(trim, 0.7), 0, 15, 16, 1)
    rect(low, shade(trim, 0.88), 7, 8, 1, 6)
    rug = surf(16, 16)
    rug.fill(shade(trim, 1.05))
    for i in range(0, 16, 4):
        rect(rug, shade(trim, 1.2), i, i, 2, 2)
    for i, s in enumerate((a, b, c, top, low, rug)):
        row.blit(s, (i * 16, 0))
    return row


def prop(name, w, h):
    s = surf(w * 16, h * 16)
    if name == "door":
        rect(s, (96, 60, 50), 1, 2, 14, 30)
        rect(s, (150, 96, 66), 2, 3, 12, 29)
        rect(s, (128, 80, 56), 4, 14, 8, 8)
        rect(s, (128, 80, 56), 4, 24, 8, 7)
        rect(s, (190, 226, 236), 4, 5, 8, 7)
        rect(s, GOLD, 11, 19, 2, 2)
    elif name == "blackboard":
        rect(s, (128, 84, 56), 0, 2, 64, 26)
        rect(s, (52, 92, 80), 2, 4, 60, 22)
        chalk = (220, 236, 226)
        for i, (x, y, n) in enumerate(((6, 7, 24), (6, 11, 30), (6, 15, 18), (6, 19, 26))):
            for k in range(0, n, 4):
                rect(s, chalk, x + k, y, 3 if (k + i) % 3 else 2, 1)
        pygame.draw.ellipse(s, chalk, (44, 13, 12, 7), 1)         # the carabao
        dots(s, chalk, [(43, 12), (42, 11), (46, 20), (53, 20), (57, 17)])
        rect(s, CREAM, 28, 27, 5, 1)
    elif name == "laptop":
        rect(s, (60, 60, 80), 3, 3, 10, 7)
        rect(s, (150, 210, 240), 4, 4, 8, 5)
        rect(s, CREAM, 5, 5, 4, 1)
        rect(s, GOLD, 7, 7, 4, 1)
        rect(s, (176, 180, 194), 2, 10, 12, 3)
    elif name == "vending":
        rect(s, (200, 70, 80), 1, 1, 14, 30)
        rect(s, (240, 244, 250), 2, 3, 9, 16)
        for y in range(4, 18, 4):
            for x, c in ((3, (240, 180, 80)), (6, (110, 190, 120)), (9, (110, 150, 230))):
                rect(s, c, x, y, 2, 3)
        rect(s, INK, 12, 6, 2, 5)
        rect(s, INK, 3, 23, 8, 4)
    elif name == "bin":
        rect(s, (96, 130, 110), 4, 5, 8, 10)
        rect(s, (72, 100, 86), 3, 4, 10, 2)
        rect(s, (72, 100, 86), 6, 7, 1, 7)
        rect(s, (72, 100, 86), 9, 7, 1, 7)
    elif name == "mic":
        rect(s, (70, 70, 90), 7, 8, 2, 21)
        rect(s, (70, 70, 90), 4, 29, 8, 2)
        pygame.draw.ellipse(s, (150, 154, 172), (5, 2, 6, 8))
        rect(s, (110, 114, 134), 5, 5, 6, 1)
    elif name in ("poster", "sign240", "ac_note"):
        rect(s, PAPER if name != "ac_note" else (250, 232, 130), 3, 2, 10, 12)
        rect(s, {"poster": (206, 90, 90), "sign240": INK, "ac_note": BLUE}[name], 4, 4, 8, 3)
        for y in (9, 11):
            rect(s, (150, 130, 130), 5, y, 6, 1)
    elif name == "board":
        rect(s, (128, 84, 56), 0, 1, 32, 14)
        rect(s, (214, 172, 122), 1, 2, 30, 12)
        for x, y, c in ((3, 3, CREAM), (10, 4, (190, 226, 200)), (17, 3, PAPER), (24, 5, (250, 210, 190))):
            rect(s, c, x, y, 5, 7)
            s.set_at((x + 2, y), (206, 60, 70))
    elif name == "review":
        rect(s, (128, 84, 56), 0, 1, 32, 14)
        rect(s, (60, 104, 88), 1, 2, 30, 12)
        for y, n in ((4, 20), (7, 26), (10, 14)):
            for k in range(0, n, 5):
                rect(s, (226, 240, 230), 3 + k, y, 3, 1)
        dots(s, GOLD, [(26, 10), (25, 11), (26, 11), (27, 11), (26, 12)])
    elif name in ("window", "bigwindow"):
        W = w * 16
        rect(s, (110, 78, 66), 1, 2, W - 2, 26)
        rect(s, (255, 190, 120), 3, 4, W - 6, 22)
        rect(s, (255, 214, 150), 3, 4, W - 6, 9)
        pygame.draw.circle(s, (255, 240, 200), (W // 2 + 4, 13), 4)
        for x in range(16, W - 4, 16):
            rect(s, (110, 78, 66), x - 1, 4, 2, 22)
        rect(s, (110, 78, 66), 3, 14, W - 6, 1)
        rect(s, (140, 102, 84), 0, 27, W, 2)
    elif name == "flag":
        rect(s, (150, 120, 80), 3, 1, 1, 30)
        rect(s, (92, 66, 150), 4, 3, 10, 14)
        rect(s, GOLD, 4, 9, 10, 2)
        dots(s, CREAM, [(8, 5), (9, 5), (7, 6), (10, 6), (8, 7), (9, 7)])
    elif name == "aircon":
        rect(s, (236, 240, 244), 1, 3, 30, 10)
        rect(s, (190, 200, 210), 3, 9, 26, 2)
        rect(s, (110, 210, 150), 26, 5, 2, 1)
    elif name == "cabinet":
        rect(s, (124, 138, 156), 1, 4, 14, 27)
        for y in (6, 14, 22):
            rect(s, (150, 164, 182), 2, y, 12, 7)
            rect(s, (70, 80, 98), 6, y + 3, 4, 1)
            rect(s, CREAM, 6, y + 1, 4, 1)
    elif name == "monobloc":
        rect(s, (244, 246, 250), 4, 3, 8, 6)
        rect(s, (206, 212, 224), 5, 4, 1, 4)
        rect(s, (206, 212, 224), 8, 4, 1, 4)
        rect(s, (228, 232, 240), 3, 9, 10, 2)
        rect(s, (206, 212, 224), 4, 11, 1, 4)
        rect(s, (206, 212, 224), 11, 11, 1, 4)
    elif name == "stack":
        for i in range(5):
            x = 3 + i // 2
            rect(s, (244, 246, 250), x, 22 - i * 4, 10, 3)
            rect(s, (200, 208, 222), x, 25 - i * 4, 10, 1)
        rect(s, (206, 212, 224), 4, 26, 1, 5)
        rect(s, (206, 212, 224), 11, 26, 1, 5)
    elif name == "cooler":
        rect(s, (90, 160, 214), 1, 2, 14, 29)
        rect(s, (206, 238, 250), 3, 5, 10, 18)
        for y in (6, 12, 18):
            for x, c in ((4, (236, 120, 90)), (7, (250, 210, 90)), (10, (130, 200, 120))):
                rect(s, c, x, y, 2, 4)
    elif name == "starbox":
        rect(s, (176, 128, 86), 2, 6, 12, 9)
        rect(s, (204, 156, 108), 1, 4, 14, 3)
        dots(s, GOLD, [(8, 8), (6, 9), (7, 9), (8, 9), (9, 9), (10, 9), (7, 10), (9, 10), (8, 10)])
    elif name == "globe":
        pygame.draw.circle(s, (92, 156, 220), (8, 6), 5)
        rect(s, (120, 190, 120), 5, 4, 3, 3)
        rect(s, (120, 190, 120), 9, 7, 2, 2)
        s.set_at((10, 5), GOLD)
        rect(s, (128, 84, 56), 7, 11, 2, 2)
        rect(s, (128, 84, 56), 5, 13, 6, 1)
    elif name == "stickers":
        rect(s, (240, 200, 220), 3, 7, 10, 7)
        for x, c in ((4, GOLD), (7, (110, 190, 220)), (10, (240, 120, 130))):
            pygame.draw.circle(s, c, (x + 1, 7), 2)
    elif name == "lamp":
        glow = surf(16, 32)
        pygame.draw.circle(glow, (255, 224, 140, 60), (8, 8), 8)
        s.blit(glow, (0, 0))
        pygame.draw.polygon(s, (90, 150, 120), [(4, 10), (12, 10), (10, 4), (6, 4)])
        rect(s, GOLD, 5, 10, 6, 1)
        rect(s, (128, 96, 64), 7, 11, 2, 18)
        rect(s, (128, 96, 64), 4, 29, 8, 2)
    elif name == "papers":
        rect(s, PAPER, 3, 6, 7, 8)
        rect(s, CREAM, 6, 4, 7, 8)
        for y in (6, 8, 10):
            rect(s, (150, 130, 130), 7, y, 5, 1)
    elif name == "mug":
        rect(s, CREAM, 5, 6, 6, 7)
        rect(s, (96, 64, 50), 6, 6, 4, 1)
        dots(s, CREAM, [(11, 8), (12, 9), (11, 10)])
        rect(s, (206, 90, 90), 6, 9, 3, 1)
    elif name == "tray":
        rect(s, (206, 110, 90), 2, 6, 12, 8)
        pygame.draw.ellipse(s, CREAM, (4, 7, 6, 5))
        rect(s, (150, 190, 100), 6, 8, 2, 2)
        rect(s, (250, 220, 130), 11, 8, 2, 4)
    elif name == "suggest":
        rect(s, (150, 104, 160), 3, 5, 10, 10)
        rect(s, INK, 5, 7, 6, 1)
        rect(s, CREAM, 5, 10, 6, 3)
    elif name == "bench":
        rect(s, (170, 116, 78), 1, 5, 30, 4)
        rect(s, (196, 142, 98), 1, 5, 30, 1)
        rect(s, (120, 80, 58), 3, 9, 2, 5)
        rect(s, (120, 80, 58), 27, 9, 2, 5)
    return outline(s) if name not in ("lamp", "window", "bigwindow", "blackboard") else s


def tileset():
    sheet = surf(tiles.COLS * 16, tiles.rows() * 16)
    for r, name in enumerate(tiles.THEMES):
        sheet.blit(theme_row(name), (0, r * 16))
    for name, (c, r, w, h) in tiles.layout().items():
        sheet.blit(prop(name, w, h), (c * 16, r * 16))
    save(sheet, "tiles", "pahina_tiles.png")


# ------------------------------------------------------------------ story pictures

W, H = 240, 120


def gradient(top, bottom):
    s = surf(W, H)
    for y in range(0, H, 4):                 # chunky bands, like dithered pixel skies
        t = y / H
        rect(s, tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)), 0, y, W, 4)
    return s


def put(s, who, x, y, facing="down", scale=1, frame=0, alpha=255, dark=None):
    im = ngat_sprite(facing, 0) if who == "ngat" else person(PEOPLE[who], facing, frame)
    if dark:
        shadow = surf(*im.get_size())
        for i in range(im.get_width()):
            for j in range(im.get_height()):
                if im.get_at((i, j))[3]:
                    shadow.set_at((i, j), (*dark, 255))
        im = shadow
    im = pygame.transform.scale(im, (im.get_width() * scale, im.get_height() * scale))
    im.set_alpha(alpha)
    s.blit(im, (x, y - im.get_height()))


def tint(s, color, amount):
    veil = surf(W, H)
    veil.fill((*color, amount))
    s.blit(veil, (0, 0))
    return s


def window_big(s, x, y, w, h, light=(255, 206, 140)):
    rect(s, (92, 66, 66), x - 2, y - 2, w + 4, h + 4)
    rect(s, light, x, y, w, h)
    rect(s, shade(light, 1.1), x, y, w, h // 3)
    for i in range(1, 4):
        rect(s, (92, 66, 66), x + w * i // 4 - 1, y, 2, h)
    rect(s, (92, 66, 66), x, y + h // 2, w, 2)


def shelf(s, x, y, w, h, seed=1):
    rng = random.Random(seed)
    rect(s, (96, 64, 56), x, y, w, h)
    for yy in range(y + 3, y + h - 8, 13):
        rect(s, (62, 42, 44), x + 2, yy, w - 4, 10)
        xx = x + 3
        while xx < x + w - 6:
            bw, bh = rng.randint(2, 4), rng.randint(6, 9)
            rect(s, rng.choice([(176, 82, 80), (90, 130, 160), (206, 164, 90), (110, 146, 106),
                                (146, 110, 160)]), xx, yy + 10 - bh, bw, bh)
            xx += bw + 1


def chair(s, x, y, color=(244, 246, 250)):
    rect(s, color, x + 1, y - 14, 8, 7)
    rect(s, shade(color, .85), x, y - 7, 10, 2)
    rect(s, shade(color, .75), x, y - 5, 1, 5)
    rect(s, shade(color, .75), x + 9, y - 5, 1, 5)


def pictures():
    # 1. people listening to each other
    s = gradient((255, 214, 160), (242, 168, 130))
    rect(s, (170, 122, 104), 40, 30, 160, 56)
    rect(s, (200, 150, 122), 40, 30, 160, 4)
    pygame.draw.polygon(s, (132, 84, 84), [(34, 30), (206, 30), (120, 8)])
    for x in range(48, 190, 22):
        rect(s, (255, 230, 170), x, 44, 10, 16)
    rect(s, (110, 70, 72), 112, 62, 16, 24)
    rect(s, (128, 168, 110), 0, 86, W, 34)
    rect(s, (214, 184, 146), 100, 86, 40, 34)
    for a, b, x in (("jj", "enzo", 20), ("anjela", "hairodin", 150), ("juan", "bing", 84)):
        put(s, a, x, 114, "right")
        put(s, b, x + 20, 114, "left")
        rect(s, CREAM, x + 6, 80, 18, 7)
        dots(s, INK, [(x + 10, 83), (x + 14, 83), (x + 18, 83)])
    save(s, "pictures", "intro_1.png")

    # 2. the Reading Club and the open door
    s = gradient((104, 80, 112), (150, 104, 104))
    rect(s, (120, 86, 84), 0, 92, W, 28)
    shelf(s, 6, 10, 60, 82, 2)
    window_big(s, 84, 14, 64, 48)
    rect(s, (60, 42, 56), 178, 26, 40, 66)
    rect(s, (255, 226, 160), 182, 30, 32, 62)
    pygame.draw.polygon(s, (255, 226, 160), [(182, 92), (214, 92), (232, 120), (150, 120)])
    pygame.draw.polygon(s, (150, 96, 72), [(178, 26), (164, 34), (164, 100), (178, 92)])
    for x in (76, 94, 112, 130):
        chair(s, x, 104)
    solid = dict(PEOPLE["tala"], faded=False, skin=(236, 190, 150), hair=(70, 60, 92))
    im = person(solid, "right", 0)
    s.blit(pygame.transform.scale(im, (32, 48)), (150, 56))
    save(s, "pictures", "intro_2.png")

    # 3. everyone is busy, nodding at phones
    s = gradient((150, 150, 170), (112, 112, 140))
    rect(s, (92, 92, 118), 0, 96, W, 24)
    rng = random.Random(3)
    for i, x in enumerate(range(4, 232, 26)):
        put(s, list(PEOPLE)[i % 11], x, 112 - (i % 2) * 8, rng.choice(("down", "left", "right")),
            2 if i % 2 else 1, frame=i % 3, dark=(66 + i * 3, 66 + i * 3, 96 + i * 2))
        rect(s, (190, 230, 250), x + 10, 84 - (i % 2) * 16, 5, 7)
    for x in range(10, 230, 34):
        rect(s, (200, 200, 216), x, 14 + (x % 3) * 8, 18, 1)
        rect(s, (200, 200, 216), x, 18 + (x % 3) * 8, 10, 1)
    save(s, "pictures", "intro_3.png")

    # 4. she tries to say something important
    s = gradient((52, 46, 82), (88, 70, 108))
    pygame.draw.polygon(s, (255, 224, 160), [(100, 0), (140, 0), (176, 120), (64, 120)])
    tint(s, (52, 46, 82), 110)
    rect(s, (70, 56, 88), 0, 104, W, 16)
    im = person(solid, "down", 0)
    s.blit(pygame.transform.scale(im, (48, 72)), (96, 34))
    rect(s, PAPER, 114, 78, 14, 16)
    for y in range(81, 92, 3):
        rect(s, (120, 100, 110), 116, y, 10, 1)
    for x in (10, 38, 176, 204):
        put(s, "jj", x, 118, "left" if x < 100 else "right", 2, dark=(38, 32, 60))
    save(s, "pictures", "intro_4.png")

    # 5. no one read it to the end
    s = gradient((60, 54, 84), (44, 38, 66))
    pygame.draw.polygon(s, PAPER, [(74, 10), (160, 4), (170, 112), (84, 118)])
    pygame.draw.polygon(s, (214, 198, 168), [(160, 4), (170, 112), (173, 110), (163, 4)])
    for i, y in enumerate(range(20, 104, 10)):
        fade = max(0, 200 - i * 24)
        c = tuple(int(p + (i_ - p) * fade / 220) for p, i_ in zip(PAPER, INK))
        x = 84 + i
        while x < 150:
            n = 5 + (x * 7 + y) % 9
            rect(s, c, x, y, n, 2)
            x += n + 3
    rect(s, (214, 60, 70), 176, 18, 40, 14)
    rect(s, CREAM, 180, 22, 20, 2)
    rect(s, CREAM, 180, 26, 12, 2)
    save(s, "pictures", "intro_5.png")

    # 6. the words had to go somewhere
    s = gradient((30, 24, 50), (20, 14, 36))
    rng = random.Random(12)
    for i in range(90):
        t = rng.random()
        x = int(120 + (rng.random() - .5) * 210 * (1 - t) + rng.randint(-3, 3))
        y = int(4 + t * 74)
        rect(s, shade((190, 176, 226), .4 + t * .6), x, y, rng.randint(2, 6), 1)
    n = pygame.transform.scale(ngat_sprite("down", 0), (48, 48))
    s.blit(n, (96, 66))
    rect(s, (12, 8, 24), 0, 112, W, 8)
    save(s, "pictures", "intro_6.png")

    # 7. a new student arrives
    s = gradient((255, 190, 130), (238, 134, 120))
    pygame.draw.circle(s, (255, 236, 190), (172, 46), 18)
    rect(s, (96, 66, 92), 0, 92, W, 28)
    for x in (56, 176):
        rect(s, (72, 50, 78), x, 24, 14, 72)
        rect(s, (96, 66, 92), x - 3, 20, 20, 6)
    rect(s, (72, 50, 78), 66, 26, 114, 12)
    for i in range(18):
        if i % 5 != 4:
            rect(s, (255, 214, 150), 76 + i * 5, 30, 3, 4)
    put(s, "player", 104, 116, "up", 2)
    save(s, "pictures", "intro_7.png")

    # endings
    def club(light, floor):
        q = gradient(light, shade(light, .8))
        rect(q, floor, 0, 88, W, 32)
        shelf(q, 4, 12, 46, 76, 5)
        shelf(q, 190, 12, 46, 76, 6)
        window_big(q, 76, 10, 88, 48)
        return q

    s = club((206, 156, 128), (150, 104, 88))
    for i, (who, x) in enumerate((("jj", 8), ("enzo", 30), ("juan", 54), ("anjela", 162), ("angelo", 182),
                                  ("hairodin", 202), ("bing", 220))):
        put(s, who, x, 114 if i % 2 else 104, "right" if i < 3 else "left", 1)
    im = person(dict(PEOPLE["tala"], faded=False, skin=(236, 190, 150), hair=(70, 60, 92)), "down", 0)
    s.blit(pygame.transform.scale(im, (32, 48)), (104, 46))
    put(s, "player", 141, 104, "left")
    put(s, "ngat", 80, 112, "right")
    for x, y in ((90, 20), (150, 26), (118, 14), (70, 40), (172, 44)):
        dots(s, GOLD, [(x, y - 1), (x - 1, y), (x, y), (x + 1, y), (x, y + 1)])
    save(s, "pictures", "end_every_word.png")

    s = club((128, 118, 158), (96, 80, 104))
    put(s, "tala", 104, 100, "down", 2, alpha=130)
    chair(s, 84, 108)
    chair(s, 146, 108)
    put(s, "player", 60, 112, "right")
    put(s, "juan", 170, 112, "left")
    put(s, "ngat", 44, 112, "right")
    save(s, "pictures", "end_gets_mo_na.png")

    s = surf(W, H)
    s.fill((240, 236, 230))
    for x in range(20, 220, 28):
        chair(s, x, 98, (226, 222, 216))
    rect(s, (228, 224, 218), 0, 98, W, 1)
    n = pygame.transform.scale(ngat_sprite("down", 0), (32, 32))
    n.set_alpha(120)
    s.blit(n, (104, 72))
    save(s, "pictures", "end_blank_page.png")

    # title: the hallway at dusk with one open door
    s = surf(320, 180)
    for y in range(0, 180, 4):
        t = y / 180
        rect(s, (int(34 + 40 * t), int(28 + 22 * t), int(60 + 34 * t)), 0, y, 320, 4)
    pygame.draw.polygon(s, (54, 44, 78), [(0, 180), (320, 180), (200, 104), (120, 104)])
    rect(s, (24, 20, 44), 138, 62, 44, 44)
    rect(s, (255, 214, 140), 144, 66, 32, 40)
    pygame.draw.polygon(s, (116, 88, 96), [(144, 106), (176, 106), (222, 180), (98, 180)])
    rng = random.Random(8)
    for _ in range(40):
        x, y = rng.randint(4, 312), rng.randint(6, 170)
        rect(s, (124, 108, 164) if rng.random() < .8 else GOLD, x, y, rng.randint(2, 6), 1)
    im = pygame.transform.scale(person(PEOPLE["tala"], "down", 0), (32, 48))
    s.blit(im, (144, 60))
    save(s, "pictures", "title.png")


def fonts_and_icon():
    icon = surf(32, 32)
    icon.blit(pygame.transform.scale(ngat_sprite("down", 0), (32, 32)), (0, 0))
    save(icon, "icon.png")
    # Windows icon for the built game: an .ico file may simply wrap one 256 x 256 PNG.
    big = OUT / "icon256.png"
    pygame.image.save(pygame.transform.scale(icon, (256, 256)), big)
    png = big.read_bytes()
    big.unlink()
    (OUT / "icon.ico").write_bytes(
        struct.pack("<HHH", 0, 1, 1) + struct.pack("<BBBBHHII", 0, 0, 0, 0, 1, 32, len(png), 22) + png)


if __name__ == "__main__":
    people_sheets()
    creatures()
    bookmarks()
    tileset()
    pictures()
    fonts_and_icon()
    print("Art written to", OUT)
