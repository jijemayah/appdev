"""The dialogue box and the document reader."""

import pygame

from ..scramble import scramble
from ..script import ScriptRunner
from . import ui
from .app import Scene, image

BOX = (20, 246, 600, 104)


class _Inline:
    """Lets a list of steps be played as if it were a scene in a file."""

    def __init__(self, content, steps):
        self._content, self.scenes = content, {**content.scenes, "_inline": steps}

    def __getattr__(self, name):
        return getattr(self._content, name)


def draw_box(app, surface, who, mood, typer, t):
    """Portrait, name and typed text. Shared with the puzzle screen."""
    big = who == "ngatbig"
    ui.panel(surface, BOX, ui.NIGHT, ui.CORAL if big else ui.CREAM)
    x = 40
    if who:
        pygame.draw.rect(surface, ui.FRAME, (31, 258, 82, 82), border_radius=4)
        surface.blit(image("portraits", f"{who}_{mood}.png", scale=2), (32, 259))
        ui.text(surface, app.content.speakers[who]["name"], (124, 252), ui.GOLD)
        x = 124
    typer.draw(surface, (x, 271 if who else 262), ui.CREAM if who else ui.PAPER, 1 if big else 0, t)
    if typer.page_done:
        y = 332 + int(t * 3) % 2
        pygame.draw.polygon(surface, ui.CORAL, [(598, y), (608, y), (603, y + 6)])


def make_typer(app, who, text):
    speed = ui.TEXT_SPEEDS[app.settings["text_speed"]]
    return ui.Typer(text, 482 if who else 560, 4, speed)


class DialogueScene(Scene):
    opaque = False

    def __init__(self, app, world, scene):
        self.app, self.world = app, world
        content = app.content
        if isinstance(scene, list):
            content, scene = _Inline(content, scene), "_inline"
        self.runner = ScriptRunner(content, world.state, app.memory, scene)
        self.line, self.typer, self.options, self.pick = None, None, None, 0
        self.time = 0.0
        self.wait = False                # True while a puzzle or a document is open

    def step(self, reply):
        """Ask the script for the next thing to show."""
        while True:
            event = self.runner.advance(reply)
            reply = None
            self.world.collect_notices()
            if event is None:
                self.app.pop(self)
                return
            kind = event[0]
            if kind == "line":
                self.show(event)
                return
            if kind == "choice":
                _, ask, self.options = event
                self.pick = 0
                if ask:
                    self.show(ask)
                elif self.typer:
                    self.typer.shown = self.typer.total
                return
            if kind == "puzzle":
                from .puzzle_scene import PuzzleScene
                self.wait = True
                self.app.push(PuzzleScene(self.app, self.world.state, event[1], self.resume))
                return
            if kind == "read":
                self.wait = True
                self.app.push(ReaderScene(self.app, self.world.state, event[1], self.resume))
                return
            self.world.effect(event[1])
            if self.app.busy:            # the story is leaving this scene (an ending)
                return

    def show(self, line):
        self.line = line
        self.typer = make_typer(self.app, line[1], line[3])

    def resume(self, result):
        self.wait = False
        self.typer = None
        self.step(result)

    def update(self, dt, inp):
        self.time += dt
        self.world.time += dt
        self.world.shake = max(0, self.world.shake - dt)
        for toast in self.world.toasts:
            toast[2] -= dt
        self.world.toasts = [t for t in self.world.toasts if t[2] > 0]
        if self.wait or not (self.typer or self.options):
            return
        # Worked out before the text moves, so nobody can pick an option they haven't seen.
        ready = not self.typer or (self.typer.page_done and self.typer.last_page)
        if self.typer and self.typer.update(dt) and self.line[1]:
            self.app.audio.play(f"voice{self.app.content.speakers[self.line[1]]['voice']}")
        if self.options and ready:
            if "up" in inp or "down" in inp:
                self.pick = (self.pick + (1 if "down" in inp else -1)) % len(self.options)
                self.app.audio.play("move")
            elif "confirm" in inp:
                self.app.audio.play("confirm")
                picked, self.options = self.pick, None
                self.step(picked)
        elif "confirm" in inp or "cancel" in inp:
            if self.typer.press() and not self.options:
                self.step(None)

    def draw(self, surface):
        if self.wait or not (self.typer or self.options):
            return
        if self.typer:
            draw_box(self.app, surface, self.line[1], self.line[2], self.typer, self.time)
        if self.options and (not self.typer or (self.typer.page_done and self.typer.last_page)):
            rows = [ui.wrap(o, 540) for o in self.options]
            height = sum(len(r) * 17 + 5 for r in rows) + 14
            y = 240 - height
            ui.panel(surface, (20, y, 600, height), ui.INK, ui.GOLD)
            y += 8
            for i, lines in enumerate(rows):
                if i == self.pick:
                    ui.cursor(surface, 34, y + 1, self.time)
                for line in lines:
                    ui.text(surface, line, (52, y), ui.GOLD if i == self.pick else ui.CREAM)
                    y += 17
                y += 5


class ReaderScene(Scene):
    """Shows a document. Locked text is scrambled until your LV is high enough."""
    opaque = False

    def __init__(self, app, state, text_id, done):
        self.app, self.done = app, done
        self.text = app.content.texts[text_id]
        self.need = self.text.get("lv", 1)
        self.locked = state.lv < self.need
        self.lv = state.lv
        lines = self.text["lines"]
        self.lines = [scramble(l, text_id) for l in lines] if self.locked else lines
        self.time = 0.0
        app.audio.play("page")

    def update(self, dt, inp):
        self.time += dt
        if self.time > 0.25 and ("confirm" in inp or "cancel" in inp):
            self.app.pop(self)
            self.done(None)

    def draw(self, surface):
        ui.dim(surface, 120)
        rows = [r for line in self.lines for r in (*ui.wrap(line, 500), None)]
        height = 74 + sum(17 if r is not None else 5 for r in rows)
        top = max(10, (ui.H - height) // 2)
        ui.panel(surface, (50, top, 540, height), ui.PAPER, (150, 110, 90), 255)
        ui.text(surface, self.text["title"], (70, top + 10), (170, 70, 70), 16)
        pygame.draw.line(surface, (200, 180, 150), (70, top + 29), (568, top + 29))
        y = top + 36
        for row in rows:
            if row is None:
                y += 5
                continue
            ui.text(surface, row, (70, y), (120, 108, 140) if self.locked else ui.INK)
            y += 17
        note = f"Needs LV {self.need}. You are LV {self.lv}." if self.locked else "Z  Done reading"
        ui.text(surface, note, (70, y + 6), (170, 70, 70) if self.locked else (140, 120, 120))
