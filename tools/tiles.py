"""Names and positions of tiles, shared by make_art.py and make_maps.py."""

THEMES = ["hall", "canteen", "classrooms", "council", "faculty", "library"]
COLS = 16

# column of each tile inside a theme row
FLOOR_A, FLOOR_B, CAP, FACE_TOP, FACE_LOW, RUG = range(6)

# original props drawn by make_art.py: name -> (width, height) in tiles
PROPS = {
    "door": (1, 2), "blackboard": (4, 2), "laptop": (1, 1), "vending": (1, 2), "bin": (1, 1),
    "mic": (1, 2), "poster": (1, 1), "board": (2, 1), "review": (2, 1), "window": (2, 2),
    "bigwindow": (4, 2), "flag": (1, 2), "aircon": (2, 1), "cabinet": (1, 2), "monobloc": (1, 1),
    "cooler": (1, 2), "starbox": (1, 1), "globe": (1, 1), "stickers": (1, 1), "lamp": (1, 2),
    "stack": (1, 2), "papers": (1, 1), "mug": (1, 1), "tray": (1, 1), "sign240": (1, 1),
    "suggest": (1, 1), "ac_note": (1, 1), "bench": (2, 1),
}


def layout():
    """name -> (col, row, w, h). Rows 0-5 are the themes; props are packed below them."""
    out, col, row = {}, 0, len(THEMES)
    for name, (w, h) in PROPS.items():
        if col + w > COLS:
            col, row = 0, row + 2
        out[name] = (col, row, w, h)
        col += w
    return out


def rows():
    return max(r for _, r, _, _ in layout().values()) + 2
