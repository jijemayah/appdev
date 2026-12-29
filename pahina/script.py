"""Runs dialogue scenes from data/dialogue/*.json. No pygame in here.

A scene is a list of steps. A step is one of:
  ["ngat", "text"]  or  ["ngat:sad", "text"]        a spoken line ("" = narration)
  {"if": "cond", "then": [...], "else": [...]}      branch
  {"choice": [...], "id": "t1", "ask": [who, text]} options: {"text", "kind", "then"}
  {"puzzle": id}  {"read": id}                      open a puzzle or a document
  {"clue": id} {"page": id} {"item": id} {"set": flag}
  {"goto": scene}  {"end": true}
  {"fx": name, ...}                                 passed to the screen (sound, shake...)
"""

import ast
import operator
import random

_COMPARE = {ast.GtE: operator.ge, ast.LtE: operator.le, ast.Gt: operator.gt,
            ast.Lt: operator.lt, ast.Eq: operator.eq}
NUMBERS = ("lv", "trust", "exp", "page_count")


def names_in(cond):
    return {n.id for n in ast.walk(ast.parse(cond, mode="eval")) if isinstance(n, ast.Name)}


def check(cond, state, memory=None):
    """Evaluate a small condition such as "ch1_done and lv >= 3". Never uses eval()."""
    if not cond:
        return True
    memory = memory or {}

    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in ("lv", "trust", "exp"):
                return getattr(state, node.id)
            if node.id == "page_count":
                return len(state.pages)
            if node.id == "ngat_remembers":
                return memory.get("blank_page", False)
            return state.has(node.id)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            return not ev(node.operand)
        if isinstance(node, ast.BoolOp):
            values = [ev(v) for v in node.values]
            return all(values) if isinstance(node.op, ast.And) else any(values)
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            return _COMPARE[type(node.ops[0])](ev(node.left), ev(node.comparators[0]))
        raise ValueError(f"unsupported condition: {cond}")

    return ev(ast.parse(cond, mode="eval"))


class _Stop(Exception):
    pass


class ScriptRunner:
    """Yields events for the screen to show. send() gives the screen's answer back.

    Events: ("line", speaker, mood, text), ("choice", ask, [texts]),
            ("puzzle", id), ("read", id), ("fx", step)
    """

    def __init__(self, content, state, memory, scene_id):
        self.content, self.state, self.memory = content, state, memory
        self._gen = self._main(scene_id)
        self._started = False

    def advance(self, reply=None):
        """Next event, or None when the scene is over."""
        try:
            if not self._started:
                self._started = True
                return next(self._gen)
            return self._gen.send(reply)
        except StopIteration:
            return None

    def _fill(self, text):
        return text.replace("{name}", self.state.name)

    def _line(self, step):
        who, _, mood = step[0].partition(":")
        return ("line", who, mood or "neutral", self._fill(step[1]))

    def _main(self, scene_id):
        try:
            yield from self._run(self.content.scenes[scene_id])
        except _Stop:
            return

    def _run(self, steps):
        c, s = self.content, self.state
        for step in steps:
            if isinstance(step, list):
                yield self._line(step)
            elif "if" in step:
                branch = "then" if check(step["if"], s, self.memory) else "else"
                yield from self._run(step.get(branch, []))
            elif "choice" in step:
                cid = step.get("id")
                if cid and cid in s.choices:
                    continue                       # already explained once; Trust counts once
                ask = self._line(step["ask"]) if "ask" in step else None
                options = list(step["choice"])
                if cid:                            # so the honest option is not always on top
                    random.Random(cid).shuffle(options)
                picked = yield ("choice", ask, [self._fill(o["text"]) for o in options])
                option = options[picked]
                if cid:
                    s.record_choice(cid, option["kind"])
                yield from self._run(option.get("then", []))
            elif "puzzle" in step:
                if step["puzzle"] not in s.solved:
                    solved = yield ("puzzle", step["puzzle"])
                    if not solved:
                        raise _Stop                # stepped away; talk again to continue
            elif "read" in step:
                text = c.texts[step["read"]]
                yield ("read", step["read"])
                if "clue" in text and s.lv >= text.get("lv", 1):
                    s.add_clue(text["clue"], c.clues[text["clue"]]["title"],
                               text.get("long", False))
            elif "clue" in step:
                s.add_clue(step["clue"], c.clues[step["clue"]]["title"])
            elif "page" in step:
                s.add_page(step["page"], c.pages[step["page"]]["title"])
            elif "item" in step:
                item = c.items[step["item"]]
                s.give_item(step["item"], item["uses"], item["name"])
            elif "set" in step:
                s.flags.add(step["set"])
            elif "goto" in step:
                yield from self._run(c.scenes[step["goto"]])
                raise _Stop
            elif "end" in step:
                raise _Stop
            elif "fx" in step:
                yield ("fx", step)
            else:
                raise ValueError(f"unknown step: {step}")
