"""The opening, the name form, the endings and the credits."""

import pygame

from .. import rules
from ..state import GameState
from . import ui
from .app import Scene, image

MAX_NAME = 12


class IntroScene(Scene):
    """Seven still pictures with typed text. X or Esc skips everything."""

    def __init__(self, app):
        self.app, self.index, self.time = app, 0, 0.0
        app.audio.music("title")
        self.start()

    def start(self):
        speed = min(60, ui.TEXT_SPEEDS[self.app.settings["text_speed"]])
        self.typer = ui.Typer(self.app.content.intro[self.index]["text"], 500, 3, speed)
        self.age = 0.0

    def leave(self):
        self.app.transition(lambda: self.app.replace_all(NameScene(self.app)))

    def update(self, dt, inp):
        self.time += dt
        self.age += dt
        if self.app.busy:
            return
        if self.typer.update(dt):
            self.app.audio.play("voice0")
        if "cancel" in inp or "pause" in inp:
            self.leave()
        elif "confirm" in inp and self.typer.press():
            if self.index + 1 == len(self.app.content.intro):
                self.leave()
            else:
                self.index += 1
                self.start()

    def draw(self, surface):
        surface.fill((10, 8, 18))
        picture = image("pictures", f"{self.app.content.intro[self.index]['picture']}.png", scale=2).copy()
        picture.set_alpha(int(255 * min(1, self.age * 2)))
        surface.blit(picture, (80, 18))
        pygame.draw.rect(surface, ui.MUTED, (79, 17, 482, 242), 1)
        self.typer.draw(surface, (ui.W // 2, 274), ui.CREAM, center=True)
        ui.text(surface, "Z  Next     X  Skip", (ui.W - 150, ui.H - 20), (110, 100, 136))


class NameScene(Scene):
    """The registration form. Typing goes to the name; only Enter and Backspace are special."""

    def __init__(self, app):
        self.app, self.name, self.time = app, "", 0.0
        self.note = "Type your name, then press Enter."

    def update(self, dt, inp):
        self.time += dt
        if "backspace" in inp.raw:
            self.name = self.name[:-1]
        for ch in inp.typed:
            if (ch.isalnum() or ch in " -'.") and len(self.name) < MAX_NAME:
                self.name += ch
                self.app.audio.play("move")
        if "return" in inp.raw or "enter" in inp.raw:
            name = " ".join(self.name.split())
            if not name:
                self.note = "The form needs a name. Kahit palayaw."
                self.app.audio.play("wrong")
                return
            self.app.audio.play("confirm")
            self.begin(name)

    def begin(self, name):
        from .world import WorldScene

        def go():
            world = WorldScene(self.app, GameState(name), "start")
            self.app.replace_all(world)
            world.talk("start")
        self.app.transition(go)

    def draw(self, surface):
        surface.fill((60, 48, 82))
        ui.panel(surface, (120, 60, 400, 230), ui.PAPER, (150, 110, 90), 255)
        ui.text(surface, "PAMANTASAN NG MALULUPIT", (320, 74), (170, 70, 70), center=True)
        ui.text(surface, "Transferee Registration Form 404", (320, 92), ui.INK, center=True)
        ui.text(surface, "Name:", (160, 142), ui.INK)
        blink = "_" if int(self.time * 2) % 2 == 0 else ""
        ui.text(surface, self.name + blink, (214, 134), ui.INK, 32)
        pygame.draw.line(surface, ui.INK, (212, 166), (480, 166))
        ui.text(surface, "Reason for transfer:  (left blank)", (160, 186), (140, 120, 120))
        ui.text(surface, "Did you read this form?   [x] Yes   [ ] Nodded", (160, 208), (140, 120, 120))
        ui.text(surface, self.note, (320, 256), (170, 70, 70), center=True)


class EndingScene(Scene):
    def __init__(self, app, ending, state):
        self.app, self.ending, self.state = app, ending, state
        self.data = app.content.endings[ending]
        self.index, self.time, self.age = 0, 0.0, 0.0
        self.card = False
        app.audio.music(self.data["music"])
        self.start()

    @property
    def blank(self):
        return self.ending == rules.BLANK_PAGE

    def start(self):
        speed = min(50, ui.TEXT_SPEEDS[self.app.settings["text_speed"]])
        self.typer = ui.Typer(self.data["text"][self.index], 540, 4, speed)

    def update(self, dt, inp):
        self.time += dt
        self.age += dt
        if self.app.busy:
            return
        if self.card:
            if self.age > 1 and "confirm" in inp:
                self.app.transition(lambda: self.app.replace_all(CreditsScene(self.app, self.blank)))
            return
        if self.typer.update(dt) and not self.blank:
            self.app.audio.play("voice0")
        if "confirm" in inp and self.typer.press():
            if self.index + 1 < len(self.data["text"]):
                self.index += 1
                self.start()
            else:
                self.card, self.age = True, 0.0

    def draw(self, surface):
        paper, ink = ((240, 236, 230), (150, 144, 150)) if self.blank else ((10, 8, 18), ui.CREAM)
        surface.fill(paper)
        if self.card:
            ui.text(surface, self.data["title"], (320, 130), ink if self.blank else ui.GOLD, 48, "title", center=True)
            s = self.state
            name = "" if self.blank else s.name
            ui.text(surface, f"{name}   LV {s.lv}   Pages {len(s.pages)}/{len(self.app.content.pages)}", (320, 194),
                    ink, center=True)
            if self.age > 1:
                ui.text(surface, "Z", (320, 240), ink, center=True)
            return
        picture = image("pictures", f"{self.data['picture']}.png", scale=2).copy()
        picture.set_alpha(int(255 * min(1, self.age)))
        surface.blit(picture, (80, 14))
        self.typer.draw(surface, (320, 268), ink, center=True)
        ui.text(surface, "Z  Next", (ui.W - 70, ui.H - 20), (170, 164, 170) if self.blank else (110, 100, 136))


CREDITS = [
    ("Pahina 404", ui.GOLD), ("", None),
    ("Story, design and direction", ui.MUTED), ("JJ (jijemayah)", ui.CREAM), ("", None),
    ("Written, drawn, scored and programmed with", ui.MUTED), ("an AI coding assistant", ui.CREAM), ("", None),
    ("Furniture tiles", ui.MUTED), ("Kenney (www.kenney.nl), CC0", ui.CREAM),
    ("Roguelike pack made with help from Lynn Evers", ui.CREAM), ("", None),
    ("Fonts", ui.MUTED), ("VT323 by Peter Hull, SIL OFL", ui.CREAM),
    ("Pixelify Sans by Stefie Justprince, SIL OFL", ui.CREAM), ("", None),
    ("Made with", ui.MUTED), ("Python, pygame-ce, pytmx and Tiled maps", ui.CREAM), ("", None),
    ("Pamantasan ng Malulupit is a fictional university.", ui.MUTED),
    ("Any resemblance to a real school is a coincidence.", ui.MUTED), ("", None),
    ("If someone you know has gone quiet,", ui.CREAM), ("ask them how they are. Then ask again.", ui.CREAM),
    ("", None), ("Salamat. You read to the end.", ui.GOLD),
]


class CreditsScene(Scene):
    def __init__(self, app, blank=False):
        self.app, self.blank, self.y = app, blank, float(ui.H)
        if not blank:
            app.audio.music("title")

    def update(self, dt, inp):
        from .menus import TitleScene
        if self.app.busy:
            return
        self.y -= dt * (110 if "confirm" in inp.held else 34)
        if "cancel" in inp or "pause" in inp or self.y < -20 * len(CREDITS) - 40:
            self.app.transition(lambda: self.app.replace_all(TitleScene(self.app)))

    def draw(self, surface):
        surface.fill((240, 236, 230) if self.blank else (10, 8, 18))
        for i, (line, color) in enumerate(CREDITS):
            y = self.y + i * 20
            if line and -20 < y < ui.H:
                ui.text(surface, line, (320, y), (170, 164, 170) if self.blank else color, center=True)
        ui.text(surface, "Hold Z  Faster     X  Skip", (ui.W - 200, ui.H - 20), (120, 112, 140))
