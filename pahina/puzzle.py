"""Proving an answer: pick it AND pick the line that supports it. No pygame in here."""

import random

CORRECT = "correct"
WRONG_ANSWER = "wrong_answer"
WRONG_LINE = "wrong_line"
WRONG_BOTH = "wrong_both"


class PuzzleSession:
    """One attempt at a puzzle. In the data, the first answer of a round is the right one;
    answers are shuffled here, the same way every time for the same round."""

    def __init__(self, puzzle_id, puzzle, state):
        self.id, self.puzzle, self.state = puzzle_id, puzzle, state
        self.index = 0
        self.finished = False
        self.gained = 0
        self._start_round()

    def _start_round(self):
        self.round = self.puzzle["rounds"][self.index]
        self.order = list(range(len(self.round["answers"])))
        random.Random(f"{self.id}:{self.index}").shuffle(self.order)
        self.removed = set()       # shown positions crossed out by the lucky ballpen
        self.marked = set()        # passage lines marked by the highlighter

    @property
    def passage(self):
        return self.round.get("passage") or self.puzzle["passage"]

    @property
    def answers(self):
        return [self.round["answers"][i] for i in self.order]

    @property
    def correct_position(self):
        return self.order.index(0)

    def submit(self, position, line):
        """Check an answer. Mistakes cost nothing: no EXP, no Trust, no game over."""
        answer_ok = self.order[position] == 0
        line_ok = line in self.round["proof"]
        if not (answer_ok and line_ok):
            if answer_ok:
                return WRONG_LINE
            return WRONG_ANSWER if line_ok else WRONG_BOTH
        if self.index + 1 < len(self.puzzle["rounds"]):
            self.index += 1
            self._start_round()
        else:
            self.finished = True
            self.gained = self.state.solve(self.id, self.puzzle["kind"],
                                           self.puzzle.get("long", False))
        return CORRECT

    def reaction(self, position):
        """The funny reply that belongs to a wrong answer."""
        original = self.order[position]
        reactions = self.round.get("react", [])
        return reactions[original - 1] if 0 < original <= len(reactions) else None

    # ---- items
    def use_ballpen(self):
        wrong = [p for p in range(len(self.order))
                 if p != self.correct_position and p not in self.removed]
        if len(wrong) < 1 or not self.state.can_use("ballpen"):
            return False
        self.state.use_item("ballpen")
        self.removed.add(random.Random(f"{self.id}:{self.index}:pen").choice(wrong))
        return True

    def use_highlighter(self):
        line = self.round["proof"][0]
        if line in self.marked or not self.state.can_use("highlighter"):
            return False
        self.state.use_item("highlighter")
        self.marked.add(line)
        return True
