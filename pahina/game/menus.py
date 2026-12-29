"""Title, pause, settings and the notebook."""

import math

import pygame

from .. import rules, save
from . import ui
from .app import Scene, image


class MenuMixin:
    """Up, down and confirm for a list of (label, action)."""
    pick = 0

    def move_pick(self, inp, count):
        if "up" in inp or "down" in inp:
            self.pick = (self.pick + (1 if "down" in inp else -1)) % count
            self.app.audio.play("move")

    def draw_options(self, surface, options, x, y, gap=22):
        for i, (label, _) in enumerate(options):
            chosen = i == self.pick
            if chosen:
                ui.cursor(surface, x, y + 1, self.time)
            ui.text(surface, label, (x + 18, y), ui.GOLD if chosen else ui.CREAM)
            y += gap


class TitleScene(MenuMixin, Scene):
    def __init__(self, app):
        self.app, self.time = app, 0.0
        app.memory = save.load_memory()
        app.audio.music("title")
        self.saved = save.load_game()
        self.options = [("New Game", self.new_game), ("Settings", self.settings), ("Quit", self.quit)]
        if self.saved:
            self.options.insert(0, (f"Continue  ({self.saved.name}, LV {self.saved.lv})", self.resume))

    def new_game(self):
        from .story_scenes import IntroScene
        self.app.transition(lambda: self.app.replace_all(IntroScene(self.app)))

    def resume(self):
        from .world import WorldScene
        self.app.transition(lambda: self.app.replace_all(WorldScene(self.app, self.saved)))

    def settings(self):
        self.app.push(SettingsScene(self.app))

    def quit(self):
        self.app.running = False

    def update(self, dt, inp):
        self.time += dt
        self.move_pick(inp, len(self.options))
        if "confirm" in inp:
            self.app.audio.play("confirm")
            self.options[self.pick][1]()

    def draw(self, surface):
        surface.blit(image("pictures", "title.png", scale=2), (0, 0))
        lift = int(math.sin(self.time * 1.4) * 2)
        ui.text(surface, "Pahina 404", (ui.W // 2 + 3, 37 + lift), ui.INK, 56, "title", center=True)
        ui.text(surface, "Pahina 404", (ui.W // 2, 34 + lift), ui.CREAM, 56, "title", center=True)
        remembers = self.app.memory["blank_page"]
        line = "Ngat remembers." if remembers else "A story about reading to the end."
        ui.text(surface, line, (ui.W // 2, 98), ui.CORAL if remembers else ui.GOLD, center=True)
        height = 22 * len(self.options) + 14
        ui.panel(surface, (24, 336 - height, 230, height), ui.NIGHT, ui.MUTED, 225)
        self.draw_options(surface, self.options, 36, 344 - height)
        endings = self.app.memory["endings"]
        if endings:
            names = [self.app.content.endings[e]["title"] for e in endings if e in self.app.content.endings]
            ui.text(surface, "Endings found:", (440, 344 - 18 * (len(names) + 1) - 10), ui.MUTED)
            for i, name in enumerate(names):
                ui.text(surface, name, (440, 344 - 18 * (len(names) - i) - 8), ui.GOLD)


class PauseScene(MenuMixin, Scene):
    opaque = False

    def __init__(self, app, state):
        self.app, self.state, self.time = app, state, 0.0
        self.options = [("Resume", self.close), ("Notebook", self.notebook),
                        ("Settings", self.settings), ("Quit to title", self.title)]

    def close(self):
        self.app.pop(self)

    def notebook(self):
        self.app.push(NotebookScene(self.app, self.state))

    def settings(self):
        self.app.push(SettingsScene(self.app))

    def title(self):
        self.app.transition(lambda: self.app.replace_all(TitleScene(self.app)))

    def update(self, dt, inp):
        self.time += dt
        self.move_pick(inp, len(self.options))
        if "cancel" in inp or "pause" in inp:
            self.close()
        elif "confirm" in inp:
            self.app.audio.play("confirm")
            self.options[self.pick][1]()

    def draw(self, surface):
        ui.dim(surface)
        ui.panel(surface, (195, 84, 250, 194), ui.NIGHT, ui.GOLD)
        ui.text(surface, "Paused", (320, 92), ui.GOLD, 32, "title", center=True)
        s = self.state
        minutes = int(s.playtime // 60)
        ui.text(surface, f"{s.name}   LV {s.lv}   {s.exp} EXP   {minutes} min", (320, 130), ui.MUTED, center=True)
        self.draw_options(surface, self.options, 250, 156)
        ui.text(surface, "Progress is saved at glowing bookmarks.", (320, 254), ui.MUTED, center=True)


class SettingsScene(MenuMixin, Scene):
    opaque = False
    ROWS = ("music", "sound", "text_speed", "fullscreen")

    def __init__(self, app):
        self.app, self.time = app, 0.0

    def update(self, dt, inp):
        self.time += dt
        self.move_pick(inp, len(self.ROWS) + 1)
        change = ("right" in inp) - ("left" in inp)
        s = self.app.settings
        if self.pick == len(self.ROWS):
            if "confirm" in inp:
                self.close()
        elif self.ROWS[self.pick] == "fullscreen":
            if change or "confirm" in inp:
                self.app.toggle_fullscreen()
        elif change or "confirm" in inp:
            row = self.ROWS[self.pick]
            top = 10 if row != "text_speed" else len(ui.TEXT_SPEEDS) - 1
            s[row] = (s[row] + 1) % (top + 1) if "confirm" in inp else max(0, min(top, s[row] + change))
            self.app.audio.apply_volume()
            self.app.audio.play("move")
        if "cancel" in inp or "pause" in inp:
            self.close()

    def close(self):
        save.save_settings(self.app.settings)
        self.app.audio.play("cancel")
        self.app.pop(self)

    def draw(self, surface):
        s = self.app.settings
        ui.dim(surface)
        ui.panel(surface, (150, 90, 340, 178), ui.NIGHT, ui.GOLD, 255)
        ui.text(surface, "Settings", (320, 98), ui.GOLD, 28, "title", center=True)
        options = [(f"Music        {'|' * s['music']:<10} {s['music']}", None),
                   (f"Sound        {'|' * s['sound']:<10} {s['sound']}", None),
                   (f"Text speed   {ui.SPEED_NAMES[s['text_speed']]}", None),
                   (f"Fullscreen   {'On' if s['fullscreen'] else 'Off'}   (F11)", None), ("Back", None)]
        self.draw_options(surface, options, 176, 136, 21)
        ui.text(surface, "Left and Right to change", (320, 244), ui.MUTED, center=True)


class NotebookScene(Scene):
    """Goal, clues, Tala's pages and items. Trust is never shown here: it is hidden."""
    TABS = ("Goal", "Clues", "Pages", "Items")

    def __init__(self, app, state):
        self.app, self.state = app, state
        self.tab, self.pick, self.time = 0, 0, 0.0
        app.audio.play("page")

    def entries(self):
        c, s = self.app.content, self.state
        if self.tab == 1:
            return [(c.clues[i]["title"], [c.clues[i]["text"]]) for i in s.clues]
        if self.tab == 2:
            return [(p["title"], p["lines"]) if i in s.pages else ("- missing -", [f"Somewhere in: {p['where']}"])
                    for i, p in c.pages.items()]
        if self.tab == 3:
            out = []
            for i, left in s.items.items():
                item = c.items[i]
                uses = "" if item["uses"] < 0 else f"  ({left} left)"
                out.append((item["name"] + uses, [item["text"]]))
            return out
        return []

    def update(self, dt, inp):
        self.time += dt
        if "left" in inp or "right" in inp:
            self.tab = (self.tab + (1 if "right" in inp else -1)) % len(self.TABS)
            self.pick = 0
            self.app.audio.play("page")
        count = len(self.entries())
        if count and ("up" in inp or "down" in inp):
            self.pick = (self.pick + (1 if "down" in inp else -1)) % count
            self.app.audio.play("move")
        if "cancel" in inp or "notebook" in inp or "pause" in inp:
            self.app.audio.play("cancel")
            self.app.pop(self)

    def draw(self, surface):
        surface.fill((60, 48, 82))
        ui.panel(surface, (16, 34, 608, 298), ui.PAPER, (150, 110, 90), 255)
        for y in range(76, 326, 18):
            pygame.draw.line(surface, (230, 216, 188), (26, y), (614, y))
        for i, name in enumerate(self.TABS):
            chosen = i == self.tab
            ui.panel(surface, (28 + i * 92, 10 if chosen else 14, 86, 28), ui.PAPER if chosen else ui.INK,
                     (150, 110, 90), 255)
            ui.text(surface, name, (71 + i * 92, 14 if chosen else 17), (170, 70, 70) if chosen else ui.CREAM,
                    center=True)
        ui.text(surface, "Left/Right  Tabs    Up/Down  Entries    X  Close", (20, 338), ui.MUTED)
        if self.tab == 0:
            self.draw_goal(surface)
        else:
            self.draw_list(surface)

    def draw_goal(self, surface):
        c, s = self.app.content, self.state
        goal = c.objective(s)
        ui.text(surface, f"{s.name}'s notebook", (36, 48), (170, 70, 70), 16)
        if goal:
            ui.text(surface, goal["chapter"], (36, 80), ui.INK, 24, "title")
            y = ui.paragraph(surface, goal["text"], (36, 114), 560, ui.INK)
            ui.text(surface, f"Where: {c.areas[goal['area']]['name']}", (36, y + 4), (110, 96, 130))
        ui.text(surface, f"LV {s.lv}   {s.exp} EXP", (36, 178), ui.INK)
        if s.lv < rules.MAX_LV:
            ui.text(surface, f"{rules.EXP_PER_LV - s.exp % rules.EXP_PER_LV} EXP until LV {s.lv + 1}",
                    (36, 196), (110, 96, 130))
        ui.text(surface, f"Clues {len(s.clues)}/{len(c.clues)}    Pages {len(s.pages)}/{len(c.pages)}", (36, 214), ui.INK)
        ui.text(surface, "Doors", (36, 240), (170, 70, 70))
        doors = [area for key, area in c.areas.items() if key != "hall"]
        for i, area in enumerate(doors):
            is_open = s.lv >= area["lv"] and (not area["needs"] or s.has(area["needs"]))
            status = "open" if is_open else f"LV {area['lv']}" if s.lv < area["lv"] else "not yet"
            ui.text(surface, f"{area['name']}: {status}",
                    (36 + i % 3 * 190, 258 + i // 3 * 18), ui.INK if is_open else (130, 114, 144))
        ui.text(surface, "Clues 10   Proofs 30   Hearing someone out 50   Bugtong and reviews 20", (36, 304), (110, 96, 130))

    def draw_list(self, surface):
        entries = self.entries()
        if not entries:
            ui.text(surface, "Nothing here yet. Tumingin-tingin muna.", (36, 60), (110, 96, 130))
            return
        self.pick = min(self.pick, len(entries) - 1)
        first = max(0, min(self.pick - 7, len(entries) - 14))
        for row, (title, _) in enumerate(entries[first:first + 14]):
            y = 50 + row * 19
            if first + row == self.pick:
                ui.cursor(surface, 28, y, self.time)
            ui.text(surface, title, (44, y), (170, 70, 70) if first + row == self.pick else ui.INK)
        pygame.draw.line(surface, (200, 170, 140), (308, 48), (308, 320), 2)
        title, lines = entries[self.pick]
        ui.text(surface, title, (324, 50), (170, 70, 70))
        y = 76
        for line in lines:
            y = ui.paragraph(surface, line, (324, y), 280, ui.INK) + 6
