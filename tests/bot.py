"""A robot that plays the real game using only button presses.

It walks around real collisions, reads, solves and chooses. If it can finish the game,
then no gate, wall or conversation can trap a player who does the same things.
"""

from collections import deque

import pygame

from pahina.game.app import App, Input
from pahina.game.dialogue import DialogueScene, ReaderScene
from pahina.game.menus import TitleScene
from pahina.game.puzzle_scene import PuzzleScene
from pahina.game.story_scenes import CreditsScene, EndingScene, IntroScene, NameScene
from pahina.game.world import STEP, WorldScene
from pahina.script import check

CELL = 8
DT = 1 / 60

# (finished when, possible when, area, who or what)
OPTIONAL = [
    ("glasses and bug_hall", "pro_done", "hall", "isko"),
    ("merienda and bug_canteen", "c1_p2", "canteen", "bing"),
    ("page_1", "pro_done", "canteen", "page_1"),
    ("canteen_poster", "lv >= 2", "canteen", "canteen_poster"),
    ("library_card", "ch1_done and not ch3_done", "hall", "hall_hairodin"),
    ("rev_1", "ch1_done", "hall", "review_board"),
    ("page_2", "ch1_done", "classrooms", "page_2"),
    ("class_book", "library_card", "classrooms", "class_shelf"),
    ("bug_class", "ch2_done and not ch5_done", "classrooms", "juan"),
    ("rev_2", "ch2_done", "hall", "review_board"),
    ("hall_poster", "lv >= 4", "hall", "hall_poster"),
    ("page_3", "ch2_done", "council", "page_3"),
    ("bug_council", "ch3_done and not ch5_done", "council", "anjela"),
    ("council_poster", "lv >= 6 and ch2_done", "council", "council_poster"),
    ("rev_3", "ch3_done", "hall", "review_board"),
    ("page_4", "ch3_done", "faculty", "page_4"),
    ("faculty_book", "library_card and ch3_done", "faculty", "faculty_shelf"),
    ("bug_faculty", "ch4_done and not ch5_done", "faculty", "hairodin"),
    ("rev_4", "ch4_done", "hall", "review_board"),
    ("library_book1", "library_card and ch4_done", "library", "lib_shelf1"),
    ("library_book2", "library_card and ch4_done", "library", "lib_shelf2"),
    ("rev_5", "ch5_done", "hall", "review_board"),
]


class Stuck(Exception):
    pass


class Bot:
    def __init__(self, trust="honest", optional=(), mistakes=False, name="Bago", watch=None):
        """trust: honest, mistake, twist, or a dict of choice id -> kind.
        optional: names from OPTIONAL to visit, or "all"."""
        self.app = App()
        self.app.settings["text_speed"] = 3
        self.app.push(TitleScene(self.app))
        self.trust, self.mistakes, self.name = trust, mistakes, name
        self.optional = [o for o in OPTIONAL if optional == "all" or o[0] in optional]
        self.watch = watch                       # called every frame with the app
        self.resume = False                      # True: press Continue when there is a save
        self.frames = 0
        self.ending, self.final_state = None, None
        self.lv_on_entry = {}
        self.spoken = set()
        self.saved_in = set()
        self.fooled = set()
        self.path_target = None
        self.kinds = {}
        for _, step in self.app.content.steps():
            if isinstance(step, dict) and "id" in step:
                for option in step["choice"]:
                    self.kinds[option["text"]] = (step["id"], option["kind"])

    # ---- buttons
    def frame(self, *pressed, held=(), typed="", raw=()):
        self.app.update(DT, Input(pressed, held, typed, raw))
        self.frames += 1
        if self.watch:
            self.app.draw()
            self.watch(self)
        if self.frames > 400_000:
            raise Stuck(f"too long; top scene {type(self.app.top).__name__}")

    # ---- one decision
    def play(self, until=None):
        while self.ending is None or not isinstance(self.app.top, TitleScene):
            if until and until(self):
                return self
            self.act()
        return self

    def act(self):
        top = self.app.top
        if self.app.busy:
            return self.frame()
        if isinstance(top, TitleScene):
            labels = [label for label, _ in top.options]
            want = 0 if self.resume and labels[0].startswith("Continue") else labels.index("New Game")
            return self.frame("confirm") if top.pick == want else self.frame("down")
        if isinstance(top, IntroScene):
            return self.frame("confirm")
        if isinstance(top, NameScene):
            return self.frame(raw=("return",)) if top.name else self.frame(typed=self.name)
        if isinstance(top, ReaderScene):
            return self.frame("confirm")
        if isinstance(top, PuzzleScene):
            return self.solve(top)
        if isinstance(top, DialogueScene):
            return self.converse(top)
        if isinstance(top, EndingScene):
            self.ending, self.final_state = top.ending, top.state
            return self.frame("confirm")
        if isinstance(top, CreditsScene):
            return self.frame("cancel")
        if isinstance(top, WorldScene):
            return self.explore(top)
        raise Stuck(f"unknown scene {top}")

    def converse(self, d):
        if d.line:
            self.spoken.add(d.line[1])
        if not d.options or (d.typer and not (d.typer.page_done and d.typer.last_page)):
            return self.frame("confirm")
        want = 0
        ids = [self.kinds.get(o) for o in d.options]
        if all(ids):
            kind = self.trust
            if isinstance(kind, dict):
                kind = kind.get(ids[0][0], "mistake")
            want = [k for _, k in ids].index(kind)
        elif "Save" in d.options:
            want = d.options.index("Save")
            self.saved_in.add(d.world.state.area)
        return self.frame("confirm") if d.pick == want else self.frame("down")

    def solve(self, p):
        if p.menu:
            return self.frame("confirm")
        if p.phase in ("read", "react"):
            return self.frame("confirm")
        s = p.session
        wrong_first = self.mistakes and (s.id, s.index) not in self.fooled
        if p.phase == "answer":
            want = s.correct_position
            if wrong_first:
                want = next(i for i in range(len(s.answers)) if i != want)
            return self.frame("confirm") if p.answer == want else self.frame("down")
        want = s.round["proof"][0]
        if p.line != want:
            return self.frame("down")
        if wrong_first:
            self.fooled.add((s.id, s.index))
        return self.frame("confirm")

    # ---- walking
    def goal(self, w):
        for done, when, area, target in self.optional:
            if check(when, w.state) and not check(done, w.state) and self.can_enter(w, area):
                return area, target
        goal = self.app.content.objective(w.state)
        if goal["target"] == "mic" and w.state.area not in self.saved_in:
            return w.state.area, "bookmark"
        return goal["area"], goal["target"]

    def can_enter(self, w, area):
        a = self.app.content.areas[area]
        return w.state.lv >= a["lv"] and (not a["needs"] or w.state.has(a["needs"]))

    def explore(self, w):
        self.lv_on_entry.setdefault(w.state.area, w.state.lv)
        area, target = self.goal(w)
        if w.state.area != area:
            target = f"to_{area if w.state.area == 'hall' else 'hall'}"
        elif w.state.area not in self.saved_in:
            target = "bookmark"                  # save once in every area
        self.walk_to(w, target)

    def walk_to(self, w, name):
        entity = next((e for e in w.entities if e.name == name and w.visible(e)), None)
        if entity is None:
            raise Stuck(f"{name} is not in {w.state.area}")
        trigger = entity.kind in ("door", "bookmark")
        path, facing = self.find_path(w, entity, trigger)
        for x, y in path:
            for _ in range(60):
                dx, dy = x - w.body.centerx, y - w.body.centery
                held = []
                if abs(dx) > 1.3:
                    held.append("right" if dx > 0 else "left")
                elif abs(dy) > 1.3:
                    held.append("down" if dy > 0 else "up")
                if not held:
                    break
                self.frame(held=held)
                if self.app.top is not w or self.app.busy:
                    return
            else:
                raise Stuck(f"blocked on the way to {name} in {w.state.area}")
        if trigger:
            for _ in range(40):                  # step onto it, or off and on again
                self.frame(held=[facing] if facing else [])
                if self.app.top is not w or self.app.busy:
                    return
            raise Stuck(f"{name} in {w.state.area} did not react")
        for _ in range(8):
            if w.state.facing == facing and w.interact_target() is entity:
                return self.frame("confirm")
            self.frame(held=[facing])
        raise Stuck(f"cannot interact with {name} in {w.state.area}")

    def find_path(self, w, entity, trigger):
        """Breadth-first search over positions the player's body really fits in."""
        blockers = w.blockers()
        zones = [e.rect.inflate(4, 20) for e in w.entities
                 if e.kind in ("door", "bookmark") and e is not entity]
        tight = [z.inflate(-4, -6) for z in zones if not z.inflate(-4, -6).colliderect(w.body)]
        body = pygame.Rect(0, 0, 24, 18)         # the real one is 20 x 14
        start = (round(w.body.centerx), round(w.body.centery))
        real_pos, real_facing = tuple(w.body.center), w.state.facing

        def fits(x, y):
            body.center = (x, y)
            if not (0 < x < w.size[0] and 0 < y < w.size[1]):
                return False
            # Right after a door you stand close to it: keep a smaller distance there.
            near = abs(x - start[0]) + abs(y - start[1]) < 40
            return body.collidelist(blockers) < 0 and body.collidelist(tight if near else zones) < 0

        def arrived(x, y):
            if trigger:
                zone = entity.rect.inflate(-18, -18) if entity.kind == "bookmark" else entity.rect.inflate(0, 14)
                probe = pygame.Rect(0, 0, 20, 14)
                probe.center = (x, y)
                if entity.kind == "door":
                    top_door = entity.rect.y < w.size[1] // 2
                    near = abs(x - entity.rect.centerx) < 7 and probe.colliderect(entity.rect.inflate(0, 30))
                    return ("up" if top_door else "down") if near else None
                return "" if probe.colliderect(zone) else None
            def reaches(facing):             # also when standing a little off the spot
                w.state.facing = facing
                for ox, oy in ((0, 0), (2, 0), (-2, 0), (0, 2), (0, -2)):
                    w.body.center = (x + ox, y + oy)
                    if w.interact_target() is not entity:
                        return False
                return True

            try:
                for facing in STEP:
                    if reaches(facing):
                        return facing
            finally:
                w.body.center, w.state.facing = real_pos, real_facing
            return None

        came, queue = {start: None}, deque([start])
        while queue:
            node = queue.popleft()
            facing = arrived(*node) if node != start or not trigger else None
            if facing is not None:
                path = []
                while node:
                    path.append(node)
                    node = came[node]
                return path[::-1][1:], facing
            for dx, dy in STEP.values():
                nxt = (node[0] + dx * CELL, node[1] + dy * CELL)
                if nxt not in came and fits(*nxt):
                    came[nxt] = node
                    queue.append(nxt)
        raise Stuck(f"no path to {entity.name} in {w.state.area}")
