"""Builds the starting Tiled maps in data/maps/*.tmx.

    python tools/make_maps.py

The .tmx files are normal Tiled maps: open them in Tiled to move furniture, characters and
collisions. The game only reads the .tmx files. Running this script again REPLACES them.

Object layers:
  collision   solid rectangles
  entities    type = npc / thing / door / spawn / bookmark, with custom properties:
              scene, sprite, facing, show_if, target, spawn, solid
"""

import sys
from pathlib import Path
from xml.sax.saxutils import quoteattr

sys.path.insert(0, str(Path(__file__).parent))
import tiles

ROOT = Path(__file__).resolve().parent.parent
T = 16
SHEETS = [("pahina_tiles", tiles.COLS, tiles.rows(), 0),
          ("kenney_indoor", 26, 18, 1), ("kenney_rpg", 57, 31, 1)]
FIRST = {}
_gid = 1
for _name, _c, _r, _s in SHEETS:
    FIRST[_name] = _gid
    _gid += _c * _r
LAYOUT = tiles.layout()


def indoor(c, r):
    return FIRST["kenney_indoor"] + r * 26 + c


def rpg(c, r):
    return FIRST["kenney_rpg"] + r * 57 + c


class Map:
    LAYERS = ("floor", "walls", "furniture", "items", "over")

    def __init__(self, name, w, h):
        self.name, self.w, self.h = name, w, h
        self.layers = {k: [[0] * w for _ in range(h)] for k in self.LAYERS}
        self.solid = [[False] * w for _ in range(h)]
        self.objects = []
        theme = tiles.THEMES.index(name) * tiles.COLS + FIRST["pahina_tiles"]
        self.theme = theme
        for y in range(h):
            for x in range(w):
                self.layers["floor"][y][x] = theme + (tiles.FLOOR_B if (x + y) % 2 else tiles.FLOOR_A)
        self.wall_cap(0, 0, w, 1)
        self.wall_face(1, 1, w - 2)
        self.wall_cap(0, 0, 1, h)
        self.wall_cap(w - 1, 0, 1, h)
        self.wall_cap(0, h - 1, w, 1)

    def wall_cap(self, x, y, w, h):
        for j in range(y, y + h):
            for i in range(x, x + w):
                self.layers["walls"][j][i] = self.theme + tiles.CAP
                self.solid[j][i] = True

    def wall_face(self, x, y, w):
        for i in range(x, x + w):
            self.layers["walls"][y][i] = self.theme + tiles.FACE_TOP
            self.layers["walls"][y + 1][i] = self.theme + tiles.FACE_LOW
            self.solid[y][i] = self.solid[y + 1][i] = True

    def put(self, gid, x, y, solid=True, layer="furniture"):
        if layer == "furniture" and self.layers[layer][y][x]:
            layer = "items"                  # something standing on a table
        self.layers[layer][y][x] = gid
        if solid:
            self.solid[y][x] = True

    def prop(self, name, x, y, solid=True, tall=False):
        """Original prop with its top-left tile at x, y. tall: walk behind the top part."""
        c, r, w, h = LAYOUT[name]
        for j in range(h):
            for i in range(w):
                gid = FIRST["pahina_tiles"] + (r + j) * tiles.COLS + c + i
                top = tall and j < h - 1
                self.put(gid, x + i, y + j, solid and not top, "over" if top else "furniture")

    # ---- Kenney furniture
    def table(self, x, y, w=3):
        for i in range(w):
            self.put(indoor(0 if i == 0 else 2 if i == w - 1 else 1, 1), x + i, y)

    def round_table(self, x, y):
        self.put(indoor(3, 1), x, y)
        self.put(indoor(4, 1), x + 1, y)

    def desk(self, x, y):
        self.put(indoor(5, 4), x, y)

    def chair(self, x, y, look="down"):
        self.put(indoor({"down": 0, "up": 1, "right": 2, "left": 3}[look], 4), x, y)

    def plant(self, x, y, kind=0):
        self.put(indoor(16 + kind, 0), x, y)

    def counter(self, x, y, kinds):
        """Kitchen counter. d drawers, o open, p plates, f fruit, b bottles, c cups, s sink, t stove"""
        col = {"d": (1, 13), "o": (3, 13), "p": (4, 13), "f": (5, 13), "b": (6, 13),
               "c": (7, 13), "s": (8, 13), "t": (14, 14)}
        for i, k in enumerate(kinds):
            self.put(indoor(*col[k]), x + i, y)

    def shelf(self, x, y, w=1, free=False):
        """Bookcase two tiles tall; y is the bottom tile. free: stands away from the wall."""
        for i in range(w):
            kind = 43 + (x + i) % 2 * 2
            self.put(rpg(43, 12) if kind == 43 else rpg(46, 12), x + i, y - 1, not free,
                     "over" if free else "furniture")
            self.put(rpg(43, 14) if kind == 43 else rpg(46, 14), x + i, y)

    def rug(self, x, y, w, h, kind="teal"):
        r0 = {"teal": 7, "green": 10, "orange": 13}[kind]
        for j in range(h):
            for i in range(w):
                c = 10 if i == 0 else 12 if i == w - 1 else 11
                r = r0 if j == 0 else r0 + 2 if j == h - 1 else r0 + 1
                self.put(rpg(c, r), x + i, y + j, False, "walls")

    # ---- objects
    def obj(self, name, kind, x, y, w=1, h=1, **props):
        self.objects.append((name, kind, x, y, w, h, props))

    def npc(self, name, x, y, scene=None, facing="down", show_if="", sprite=None, solid=True):
        self.obj(name, "npc", x, y, scene=scene or name, sprite=sprite or name, facing=facing,
                 show_if=show_if, solid=solid)

    def thing(self, name, x, y, w=1, h=1, scene=None, show_if="", sprite="", solid=False):
        self.obj(name, "thing", x, y, w, h, scene=scene or name, sprite=sprite, show_if=show_if,
                 solid=solid)

    def spawn(self, name, x, y, facing="down"):
        self.obj(name, "spawn", x, y, facing=facing)

    def door(self, target, x, y, spawn, w=1, h=1):
        self.obj(f"to_{target}", "door", x, y, w, h, target=target, spawn=spawn)

    def bookmark(self, x, y):
        self.obj("bookmark", "bookmark", x, y, scene=f"bm_{self.name}", sprite="bookmark")

    def exit_to_hall(self, x):
        """A two-tile gap in the bottom wall."""
        for i in (x, x + 1):
            self.layers["walls"][self.h - 1][i] = self.theme + tiles.RUG
            self.solid[self.h - 1][i] = False
        self.door("hall", x, self.h - 1, f"from_{self.name}", 2, 1)
        self.spawn("from_hall", x, self.h - 3, "up")

    # ---- output
    def collision_rects(self):
        """Merge solid tiles into as few rectangles as is easy: rows first, then equal rows."""
        runs = {}
        for y in range(self.h):
            x = 0
            while x < self.w:
                if self.solid[y][x]:
                    x0 = x
                    while x < self.w and self.solid[y][x]:
                        x += 1
                    runs.setdefault((x0, x - x0), []).append(y)
                else:
                    x += 1
        for (x, w), ys in sorted(runs.items()):
            start = prev = ys[0]
            for y in ys[1:] + [None]:
                if y is not None and y == prev + 1:
                    prev = y
                    continue
                yield x, start, w, prev - start + 1
                start = prev = y

    def write(self):
        out = ['<?xml version="1.0" encoding="UTF-8"?>',
               f'<map version="1.10" tiledversion="1.11.0" orientation="orthogonal" '
               f'renderorder="right-down" width="{self.w}" height="{self.h}" tilewidth="{T}" '
               f'tileheight="{T}" infinite="0" nextlayerid="9" nextobjectid="999">']
        for name, cols, rows, spacing in SHEETS:
            iw = cols * (T + spacing) - spacing
            ih = rows * (T + spacing) - spacing
            out.append(f' <tileset firstgid="{FIRST[name]}" name="{name}" tilewidth="{T}" '
                       f'tileheight="{T}" spacing="{spacing}" tilecount="{cols * rows}" columns="{cols}">')
            out.append(f'  <image source="../../assets/images/tiles/{name}.png" width="{iw}" height="{ih}"/>')
            out.append(' </tileset>')
        for i, layer in enumerate(self.LAYERS):
            out.append(f' <layer id="{i + 1}" name="{layer}" width="{self.w}" height="{self.h}">')
            out.append('  <data encoding="csv">')
            out.append(",\n".join(",".join(map(str, row)) for row in self.layers[layer]))
            out.append('  </data>')
            out.append(' </layer>')
        oid = 1
        out.append(' <objectgroup id="6" name="collision" color="#ff5555">')
        for x, y, w, h in self.collision_rects():
            out.append(f'  <object id="{oid}" x="{x * T}" y="{y * T}" width="{w * T}" height="{h * T}"/>')
            oid += 1
        out.append(' </objectgroup>')
        out.append(' <objectgroup id="7" name="entities" color="#55aaff">')
        for name, kind, x, y, w, h, props in self.objects:
            out.append(f'  <object id="{oid}" name={quoteattr(name)} type="{kind}" '
                       f'x="{x * T}" y="{y * T}" width="{w * T}" height="{h * T}">')
            oid += 1
            out.append('   <properties>')
            for key, value in props.items():
                if isinstance(value, bool):
                    out.append(f'    <property name="{key}" type="bool" value="{str(value).lower()}"/>')
                elif value != "":
                    out.append(f'    <property name="{key}" value={quoteattr(str(value))}/>')
            out.append('   </properties>')
            out.append('  </object>')
        out.append(' </objectgroup>')
        out.append('</map>')
        path = ROOT / "data" / "maps" / f"{self.name}.tmx"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
        print(f"{self.name}: {self.w}x{self.h}, {len(self.objects)} objects")


def hall():
    m = Map("hall", 44, 12)
    for x, area in ((13, "canteen"), (20, "classrooms"), (27, "council"), (34, "faculty"),
                    (40, "library")):
        m.prop("door", x, 1)
        m.solid[2][x] = True
        m.door(area, x, 2, "from_hall")
        m.spawn(f"from_{area}", x, 3, "down")
    m.spawn("start", 2, 6, "right")
    m.prop("window", 2, 1)
    m.prop("window", 17, 1)
    m.thing("hall_window", 17, 2, 2, 1)
    m.prop("window", 31, 1)
    m.prop("window", 37, 1)
    m.npc("isko", 5, 4)
    m.prop("bench", 7, 4)
    m.thing("torn_page", 8, 6, sprite="page", show_if="not met_ngat")
    m.prop("board", 9, 1)
    m.thing("hall_board", 9, 2, 2, 1)
    m.prop("review", 15, 1)
    m.thing("review_board", 15, 2, 2, 1)
    m.bookmark(11, 8)
    m.prop("vending", 23, 2)
    m.thing("vending", 23, 3)
    m.prop("bin", 24, 3)
    m.prop("poster", 25, 1)
    m.thing("hall_poster", 25, 2)
    for x in (12, 21, 29, 42):
        m.plant(x, 3, x % 2)
    m.thing("hall_plant", 12, 3)
    # the old reading corner
    m.rug(28, 7, 5, 3, "green")
    m.shelf(28, 7)
    m.shelf(29, 7)
    m.npc("hall_hairodin", 31, 8, sprite="hairodin", show_if="not ch3_done")
    m.prop("monobloc", 32, 7)
    m.prop("lamp", 33, 6, tall=True)
    m.prop("bench", 17, 9)
    m.prop("bench", 37, 9)
    m.plant(1, 10)
    m.plant(42, 10, 1)
    m.write()


def canteen():
    m = Map("canteen", 28, 17)
    m.exit_to_hall(13)
    m.counter(2, 3, "dspftbcd")
    m.thing("canteen_stove", 6, 3)
    m.npc("bing", 4, 4)
    m.npc("enzo", 8, 5, facing="left")
    m.prop("cooler", 25, 2)
    m.thing("page_1", 26, 3, sprite="page", show_if="not page_1")
    m.prop("window", 17, 1)
    m.prop("window", 20, 1)
    m.prop("poster", 11, 1)
    m.thing("canteen_poster", 11, 2)
    m.rug(12, 4, 5, 3, "orange")
    m.prop("mic", 14, 3, tall=True)
    m.thing("mic", 14, 4)
    m.table(20, 6)
    m.prop("laptop", 21, 6)
    m.thing("laptop", 21, 6)
    m.npc("jj", 19, 6, facing="down")
    m.chair(20, 7, "up")
    m.chair(22, 7, "up")
    for x, y in ((3, 8), (3, 12), (20, 12)):
        m.table(x, y)
        m.chair(x, y - 1, "down")
        m.chair(x + 2, y - 1, "down")
        m.chair(x, y + 1, "up")
        m.chair(x + 2, y + 1, "up")
    m.prop("tray", 4, 8)
    m.prop("tray", 21, 12)
    m.thing("canteen_table", 3, 12, 3, 1)
    m.obj("cat", "thing", 25, 14, scene="cat", sprite="cat", solid=True)
    m.bookmark(17, 13)
    m.plant(1, 15)
    m.plant(26, 15, 1)
    m.prop("bin", 24, 3)
    # the assembly
    for name, x, y in (("hairodin", 12, 9), ("dalisay", 10, 8), ("juan", 15, 9), ("anjela", 17, 8),
                       ("angelo", 18, 10), ("ramil", 10, 11)):
        m.npc(f"fin_{name}", x, y, sprite=name, facing="up", show_if="ch5_done")
    m.write()


def classrooms():
    m = Map("classrooms", 26, 17)
    m.exit_to_hall(12)
    m.prop("blackboard", 9, 1)
    m.thing("blackboard", 9, 2, 4, 1)
    m.table(14, 4)
    m.prop("globe", 14, 4)
    m.thing("class_globe", 14, 4)
    m.prop("papers", 16, 4)
    m.npc("ramil", 18, 4, show_if="not ch5_done")
    m.prop("window", 5, 1)
    m.shelf(2, 3, 2)
    m.thing("class_shelf", 2, 3, 2, 1)
    m.prop("starbox", 4, 3)
    m.thing("card_box", 4, 3)
    m.prop("door", 21, 1)
    m.thing("closet", 21, 2)
    m.prop("sign240", 22, 1)
    for y in (7, 10):
        for x in (4, 8, 15, 19):
            m.desk(x, y)
            m.chair(x, y + 1, "up")
    m.prop("papers", 8, 10)
    m.thing("quiz_desk", 8, 10)
    m.thing("class_desk", 15, 7)
    m.npc("juan", 9, 10, facing="left", show_if="not ch5_done")
    m.prop("cabinet", 22, 11, tall=True)
    m.prop("cabinet", 23, 11, tall=True)
    m.thing("page_2", 24, 12, sprite="page", show_if="not page_2")
    m.bookmark(17, 13)
    m.plant(1, 15)
    m.plant(24, 3, 1)
    m.write()


def council():
    m = Map("council", 24, 15)
    m.exit_to_hall(11)
    m.rug(7, 6, 10, 5, "teal")
    m.table(8, 8, 8)
    for x in (8, 10, 13, 15):
        m.chair(x, 9, "up")
    m.prop("papers", 11, 8)
    m.thing("plan_table", 11, 8, 2, 1)
    m.prop("stickers", 14, 8)
    m.thing("sticker_box", 14, 8)
    m.prop("flag", 15, 2)
    m.thing("council_flag", 15, 3)
    m.npc("angelo", 13, 4, show_if="not ch5_done")
    m.npc("anjela", 6, 8, facing="right", show_if="not ch5_done")
    m.prop("poster", 4, 1)
    m.thing("council_poster", 4, 2)
    m.prop("window", 7, 1)
    m.prop("window", 18, 1)
    m.put(indoor(20, 12), 11, 1)
    m.put(indoor(21, 12), 12, 1)
    m.desk(21, 11)
    m.prop("suggest", 21, 11)
    m.thing("page_3", 21, 12, sprite="page", show_if="not page_3")
    m.prop("stack", 2, 10, tall=True)
    m.prop("stack", 3, 10, tall=True)
    m.bookmark(5, 12)
    m.plant(1, 3)
    m.plant(22, 3, 1)
    m.shelf(20, 3, 2)
    m.write()


def faculty():
    m = Map("faculty", 28, 16)
    m.exit_to_hall(13)
    m.prop("cabinet", 2, 2)
    m.prop("cabinet", 3, 2)
    m.thing("drawer", 2, 3, 2, 1)
    m.shelf(6, 3, 2)
    m.thing("faculty_shelf", 6, 3, 2, 1)
    m.prop("aircon", 12, 1)
    m.prop("ac_note", 14, 1)
    m.thing("aircon", 12, 2, 2, 1)
    m.prop("window", 17, 1)
    m.rug(11, 5, 6, 4, "teal")
    m.table(12, 7, 4)
    m.prop("papers", 12, 7)
    m.npc("dalisay", 13, 6, show_if="not ch5_done")
    m.npc("hairodin", 8, 7, facing="right", show_if="ch3_done and not ch5_done")
    for x, y in ((4, 9), (4, 12), (21, 6)):
        m.desk(x, y)
        m.chair(x, y + 1, "up")
    m.desk(21, 10)
    m.prop("mug", 21, 6)
    m.thing("faculty_coffee", 21, 6)
    m.thing("crumbs", 21, 11, sprite="crumbs")
    m.table(16, 13, 2)
    m.prop("papers", 16, 13)
    m.thing("logbook", 16, 13, 2, 1)
    m.put(rpg(25, 7), 24, 2)
    m.put(rpg(25, 8), 24, 3)
    m.thing("page_4", 25, 3, sprite="page", show_if="not page_4")
    m.bookmark(10, 12)
    m.plant(1, 14)
    m.plant(26, 14, 1)
    m.prop("bin", 26, 9)
    m.write()


def library():
    m = Map("library", 32, 25)
    m.exit_to_hall(15)
    # inner wall with a gap where Ngat is stuck
    m.wall_cap(1, 8, 13, 1)
    m.wall_cap(18, 8, 13, 1)
    m.wall_face(1, 9, 13)
    m.wall_face(18, 9, 13)
    # north: the big window
    m.prop("bigwindow", 14, 1)
    m.rug(13, 4, 6, 3, "orange")
    m.npc("tala", 16, 4, show_if="ngat_small and not finale_done")
    m.prop("stack", 19, 2)
    m.thing("lib_chairs", 19, 3)
    for x in (2, 5, 8, 22, 25, 28):
        m.shelf(x, 3, 2)
    m.thing("archive_label", 28, 3, 2, 1)
    m.shelf(3, 6, 3, True)
    m.shelf(24, 6, 3, True)
    # Ngat, four tiles wide
    m.obj("bigngat", "npc", 14, 9, 4, 2, scene="bigngat", sprite="bigngat", facing="down",
          show_if="not ngat_small", solid=True)
    # south: the reading room
    m.shelf(3, 11, 3)
    m.thing("lib_shelf1", 4, 11)
    m.shelf(26, 11, 3)
    m.thing("lib_shelf2", 27, 11)
    for y in (15, 19):
        m.shelf(3, y, 4, True)
        m.shelf(25, y, 4, True)
    m.rug(12, 14, 9, 5, "green")
    m.table(15, 16)
    m.prop("papers", 16, 16)
    m.thing("club_table", 15, 16, 3, 1)
    m.chair(15, 15, "down")
    m.chair(17, 15, "down")
    m.chair(15, 17, "up")
    m.chair(17, 17, "up")
    m.chair(14, 16, "right")
    m.chair(18, 16, "left")
    m.prop("lamp", 20, 14, tall=True)
    m.thing("lib_lamp", 20, 15)
    m.bookmark(11, 20)
    m.plant(1, 23)
    m.plant(30, 23, 1)
    m.write()


if __name__ == "__main__":
    for build in (hall, canteen, classrooms, council, faculty, library):
        build()
