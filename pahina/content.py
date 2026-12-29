"""Loads the story data and checks it for mistakes. No pygame in here."""

import json

from . import paths
from .script import NUMBERS, check, names_in
from .state import GameState


def _load(*parts):
    with open(paths.data(*parts), encoding="utf-8") as f:
        return json.load(f)


class Content:
    def __init__(self):
        self.areas = _load("areas.json")
        self.items = _load("items.json")
        self.clues = _load("clues.json")
        self.pages = _load("pages.json")
        self.texts = _load("texts.json")
        self.speakers = _load("speakers.json")
        self.objectives = _load("objectives.json")
        self.intro = _load("intro.json")
        self.endings = _load("endings.json")
        self.reactions = _load("reactions.json")
        self.puzzles = self._merge("puzzles")
        self.scenes = self._merge("dialogue")
        for puzzle in self.puzzles.values():
            if "passage_from" in puzzle:
                puzzle["passage"] = self.texts[puzzle["passage_from"]]["lines"]

    @staticmethod
    def _merge(folder):
        merged = {}
        for path in sorted(paths.data(folder).glob("*.json")):
            for key, value in _load(folder, path.name).items():
                if key in merged:
                    raise ValueError(f"{path.name}: duplicate id {key}")
                merged[key] = value
        return merged

    def objective(self, state):
        """The first story step that is not done yet."""
        for goal in self.objectives:
            if not check(goal["done"], state):
                return goal
        return None

    # ---- checks, used by the tests
    def steps(self):
        """Every (scene id, step) in the game, including nested ones."""
        def walk(sid, steps):
            for step in steps:
                yield sid, step
                if isinstance(step, dict):
                    for key in ("then", "else"):
                        yield from walk(sid, step.get(key, []))
                    for option in step.get("choice", []):
                        yield from walk(sid, option.get("then", []))
        for sid, steps in self.scenes.items():
            yield from walk(sid, steps)

    def problems(self):
        out = []
        settable = {step["set"] for _, step in self.steps()
                    if isinstance(step, dict) and "set" in step}
        known = (settable | set(self.clues) | set(self.puzzles) | set(self.pages)
                 | set(self.items) | set(NUMBERS) | {"ngat_remembers"})

        def cond(where, text):
            try:
                check(text, GameState())
            except Exception as error:
                out.append(f"{where}: bad condition {text!r}: {error}")
                return
            for name in names_in(text) - known if text else ():
                out.append(f"{where}: nothing ever sets {name!r}")

        def speaker(where, who):
            if who.partition(":")[0] not in self.speakers:
                out.append(f"{where}: unknown speaker {who!r}")

        tables = {"puzzle": self.puzzles, "read": self.texts, "clue": self.clues,
                  "page": self.pages, "item": self.items, "goto": self.scenes}
        for sid, step in self.steps():
            if isinstance(step, list):
                speaker(sid, step[0])
                continue
            for key, table in tables.items():
                if key in step and step[key] not in table:
                    out.append(f"{sid}: unknown {key} {step[key]!r}")
            if "if" in step:
                cond(sid, step["if"])
            if "choice" in step:
                kinds = [o.get("kind") for o in step["choice"]]
                if "id" in step and not {"honest", "twist"} <= set(kinds):
                    out.append(f"{sid}: choice {step['id']} needs honest and twist options")
        for pid, puzzle in self.puzzles.items():
            speaker(pid, puzzle["speaker"])
            for n, rnd in enumerate(puzzle["rounds"]):
                passage = rnd.get("passage") or puzzle.get("passage") or []
                if not rnd["proof"] or any(not 0 <= p < len(passage) for p in rnd["proof"]):
                    out.append(f"{pid} round {n}: proof line is outside the passage")
                if len(rnd["answers"]) < 3 or len(set(rnd["answers"])) != len(rnd["answers"]):
                    out.append(f"{pid} round {n}: needs 3 or more different answers")
                if len(rnd.get("react", [])) != len(rnd["answers"]) - 1:
                    out.append(f"{pid} round {n}: needs one reaction per wrong answer")
        for tid, text in self.texts.items():
            if "clue" in text and text["clue"] not in self.clues:
                out.append(f"text {tid}: unknown clue {text['clue']!r}")
            if text.get("required") and text.get("lv", 1) > 1:
                out.append(f"text {tid}: required text must never be locked")
        for goal in self.objectives:
            cond("objectives", goal["done"])
        return out
