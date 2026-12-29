"""The proof screen: read, pick an answer, then pick the line that supports it."""

import random

import pygame

from ..puzzle import CORRECT, WRONG_ANSWER, WRONG_BOTH, WRONG_LINE, PuzzleSession
from . import ui
from .app import Scene, image
from .dialogue import draw_box, make_typer

TITLES = {"proof": "PROVE IT", "confrontation": "HEAR THEM OUT", "bugtong": "BUGTONG", "review": "REVIEW"}
KIND_COLORS = {"proof": ui.GOLD, "confrontation": ui.CORAL, "bugtong": ui.GREEN, "review": (140, 196, 250)}


class PuzzleScene(Scene):
    """Phases: read -> answer -> line -> react. done(True) when solved, done(False) if you leave."""

    def __init__(self, app, state, puzzle_id, done):
        self.app, self.state, self.done = app, state, done
        self.session = PuzzleSession(puzzle_id, app.content.puzzles[puzzle_id], state)
        self.time = 0.0
        self.rng = random.Random()
        self.begin()

    def begin(self):
        """Start reading the current round from the top."""
        self.phase = "read"
        self.answer, self.line = 0, 0
        self.kept_answer = self.kept_line = None
        self.menu, self.typer = None, None
        while self.answer in self.session.removed:
            self.answer += 1

    @property
    def speaker(self):
        return self.session.round.get("speaker") or self.session.puzzle["speaker"]

    # ---- input
    def update(self, dt, inp):
        self.time += dt
        if self.menu:
            self.update_menu(inp)
        elif self.phase == "react":
            self.update_reaction(dt, inp)
        elif "notebook" in inp:
            self.open_items()
        elif self.phase == "read":
            if "confirm" in inp:
                self.app.audio.play("confirm")
                self.phase = "answer"
            elif "cancel" in inp or "pause" in inp:
                self.ask_leave()
        elif self.phase == "answer":
            self.update_answer(inp)
        else:
            self.update_line(inp)

    def update_answer(self, inp):
        count = len(self.session.answers)
        if "up" in inp or "down" in inp:
            step = 1 if "down" in inp else -1
            self.answer = (self.answer + step) % count
            while self.answer in self.session.removed:
                self.answer = (self.answer + step) % count
            self.app.audio.play("move")
        elif "confirm" in inp:
            self.app.audio.play("confirm")
            if self.kept_line is not None:       # merienda kept the right line
                self.line = self.kept_line
                self.submit()
            else:
                self.phase = "line"
        elif "cancel" in inp:
            self.app.audio.play("cancel")
            self.phase = "read"
        elif "pause" in inp:
            self.ask_leave()

    def update_line(self, inp):
        count = len(self.session.passage)
        if "up" in inp or "down" in inp:
            self.line = (self.line + (1 if "down" in inp else -1)) % count
            self.app.audio.play("move")
        elif "confirm" in inp:
            self.submit()
        elif "cancel" in inp and self.kept_answer is None:
            self.app.audio.play("cancel")
            self.phase = "answer"
        elif "pause" in inp:
            self.ask_leave()

    def submit(self):
        speaker = self.speaker
        reaction = self.session.reaction(self.answer)
        result = self.result = self.session.submit(self.answer, self.line)
        self.kept_answer = self.kept_line = None
        if result == CORRECT:
            self.app.audio.play("correct")
            if self.session.finished:
                self.app.pop(self)
                self.done(True)
            else:
                self.begin()
            return
        self.app.audio.play("wrong")
        # A wrong answer has its own reply. A wrong line gets one from Ngat's collection.
        if reaction and result in (WRONG_ANSWER, WRONG_BOTH):
            who, message = speaker, reaction
        else:
            who, message = "ngat", self.rng.choice(self.app.content.reactions[result])
        self.react = (who, "shock")
        self.typer = make_typer(self.app, who, message)
        self.phase = "react"

    def update_reaction(self, dt, inp):
        if self.typer.update(dt):
            voice = self.app.content.speakers[self.react[0]]["voice"]
            self.app.audio.play(f"voice{voice}")
        if ("confirm" in inp or "cancel" in inp) and self.typer.press():
            if self.result != WRONG_BOTH and self.state.can_use("merienda"):
                part = "answer" if self.result == WRONG_LINE else "line"
                self.menu = {"title": "What now?", "pick": 0, "options": [
                    ("Read the text again", self.begin),
                    (f"Eat your merienda (keep the right {part}, retry now)", self.eat_merienda)]}
            else:
                self.begin()

    def eat_merienda(self):
        self.state.use_item("merienda")
        self.app.audio.play("item")
        self.menu, self.typer = None, None
        if self.result == WRONG_LINE:
            self.kept_answer = self.answer
            self.phase = "line"
        else:
            self.kept_line = self.line
            self.phase = "answer"

    # ---- small menus: items, and stepping away
    def ask_leave(self):
        self.menu = {"title": "Step away? You can come back anytime.", "pick": 0,
                     "options": [("Keep reading", self.close_menu), ("Step away", self.leave)]}

    def leave(self):
        self.app.pop(self)
        self.done(False)

    def close_menu(self):
        self.menu = None

    def open_items(self):
        options = []
        for item, action in (("ballpen", self.session.use_ballpen), ("highlighter", self.session.use_highlighter)):
            if self.state.can_use(item):
                name = self.app.content.items[item]["name"]
                options.append((f"{name} ({self.state.items[item]} left)", lambda a=action: self.use(a)))
        self.menu = {"title": "Your bag" if options else "Nothing here helps with this right now.",
                     "pick": 0, "options": options + [("Close", self.close_menu)]}

    def use(self, action):
        self.app.audio.play("item" if action() else "cancel")
        self.menu = None
        while self.answer in self.session.removed:
            self.answer = (self.answer + 1) % len(self.session.answers)

    def update_menu(self, inp):
        options = self.menu["options"]
        if "up" in inp or "down" in inp:
            self.menu["pick"] = (self.menu["pick"] + (1 if "down" in inp else -1)) % len(options)
            self.app.audio.play("move")
        elif "confirm" in inp:
            self.app.audio.play("confirm")
            options[self.menu["pick"]][1]()
        elif "cancel" in inp and self.phase != "react":
            self.menu = None

    # ---- drawing
    def draw(self, surface):
        s, rnd = self.session, self.session.round
        kind = s.puzzle["kind"]
        color = KIND_COLORS[kind]
        surface.fill(ui.INK)
        for i in range(0, ui.W, 32):             # faint ruled paper
            pygame.draw.line(surface, (50, 42, 74), (i, 0), (i, ui.H))
        # header
        title = TITLES[kind]
        if len(s.puzzle["rounds"]) > 1:
            title += f"  {s.index + 1}/{len(s.puzzle['rounds'])}"
        y = 6
        if rnd.get("claim"):
            big = self.speaker == "ngatbig"
            pygame.draw.rect(surface, ui.FRAME, (13, 5, 42, 42), border_radius=3)
            surface.blit(image("portraits", f"{self.speaker}_{'sad' if big else 'neutral'}.png"), (14, 6))
            ui.text(surface, f"{self.app.content.speakers[self.speaker]['name']}  -  {title}", (62, 4), color)
            ui.paragraph(surface, f'"{rnd["claim"]}"', (62, 20), 560, ui.CREAM, gap=0)
            y = 56
        else:
            ui.text(surface, title, (20, y), color)
            y = 24
        # passage
        blocks = [ui.wrap(line, 556) for line in s.passage]
        height = sum(len(b) * 16 + 2 for b in blocks) + 12
        ui.panel(surface, (12, y, 616, height), ui.PAPER, color if self.phase == "line" else (150, 110, 90), 255)
        y += 6
        for i, rows in enumerate(blocks):
            box = (32, y, 588, len(rows) * 16 + 1)
            if i in s.marked:
                pygame.draw.rect(surface, ui.MARK, box)
            if self.phase == "line" and i == self.line:
                pygame.draw.rect(surface, (255, 206, 170), box)
                pygame.draw.rect(surface, ui.CORAL, box, 1)
                ui.cursor(surface, 18, y + 1, self.time)
            for row in rows:
                ui.text(surface, row, (38, y), ui.INK)
                y += 16
            y += 2
        y += 12
        # question and answers
        y = ui.paragraph(surface, rnd["question"], (20, y), 600, ui.GOLD) + 3
        for i, answer in enumerate(s.answers):
            chosen = i == self.answer and self.phase in ("answer", "line")
            gone = i in s.removed
            shade = (104, 94, 130) if gone else ui.GOLD if chosen else ui.CREAM
            if chosen:
                ui.cursor(surface, 24, y + 1, self.time if self.phase == "answer" else 0)
            top = y
            y = ui.paragraph(surface, answer, (42, y), 570, shade, gap=0) + 3
            if gone:
                pygame.draw.line(surface, ui.CORAL, (40, top + 9), (48 + ui.font().size(answer)[0], top + 9), 2)
        hint = {"read": "Read first.   Z  Answer     C  Bag     X  Step away",
                "answer": "Pick an answer.   Z  Choose     C  Bag     X  Back to the text",
                "line": "Which line proves it?   Z  Prove     C  Bag     X  Change answer",
                "react": ""}[self.phase]
        ui.text(surface, hint, (20, ui.H - 20), ui.MUTED)
        if self.phase == "react" and self.typer:
            draw_box(self.app, surface, *self.react, self.typer, self.time)
        if self.menu:
            self.draw_menu(surface)

    def draw_menu(self, surface):
        ui.dim(surface, 90)
        options = self.menu["options"]
        height = 40 + 20 * len(options)
        top = 150 - height // 2
        ui.panel(surface, (90, top, 460, height), ui.NIGHT, ui.GOLD, 255)
        ui.text(surface, self.menu["title"], (108, top + 8), ui.GOLD)
        for i, (label, _) in enumerate(options):
            y = top + 30 + i * 20
            if i == self.menu["pick"]:
                ui.cursor(surface, 108, y + 1, self.time)
            ui.text(surface, label, (126, y), ui.GOLD if i == self.menu["pick"] else ui.CREAM)
