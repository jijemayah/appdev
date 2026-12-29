"""Everything about one run that must survive a save. No pygame in here."""

from . import rules

SAVE_VERSION = 1


class GameState:
    def __init__(self, name="Bago"):
        self.name = name
        self.area = "hall"
        self.pos = None            # None means: use the area's "start" spawn
        self.facing = "down"
        self.exp = 0
        self.trust = rules.TRUST_START
        self.flags = set()
        self.clues = []
        self.solved = []
        self.pages = []
        self.items = {}            # item id -> uses left, or -1 for unlimited
        self.choices = {}          # choice id -> honest / mistake / twist
        self.playtime = 0.0
        self.notices = []          # (kind, text) pop-ups waiting for the screen; not saved

    # ---- EXP and LV
    @property
    def lv(self):
        return rules.level_for(self.exp)

    def _gain(self, kind, long_text):
        before = self.lv
        amount = rules.exp_for(kind, long_text, "glasses" in self.items)
        self.exp += amount
        if self.lv > before:
            self.notices.append(("level", f"LV {self.lv}! You read a little deeper."))
        return amount

    def add_clue(self, clue_id, title="", long_text=False):
        """First time only: a clue is worth EXP once."""
        if clue_id in self.clues:
            return 0
        self.clues.append(clue_id)
        amount = self._gain("clue", long_text)
        self.notices.insert(0, ("clue", f"+{amount} EXP  New clue: {title or clue_id}"))
        return amount

    def solve(self, puzzle_id, kind, long_text=False):
        """First time only: each puzzle is worth EXP once."""
        if puzzle_id in self.solved:
            return 0
        self.solved.append(puzzle_id)
        amount = self._gain(kind, long_text)
        label = {"proof": "Proven!", "confrontation": "Understood!",
                 "bugtong": "Bugtong solved!", "review": "Review done!"}[kind]
        self.notices.insert(0, ("exp", f"+{amount} EXP  {label}"))
        return amount

    # ---- Trust (hidden from the player)
    def record_choice(self, choice_id, kind):
        """A meaningful explanation counts once, even if its scene is replayed."""
        if choice_id in self.choices:
            return
        self.choices[choice_id] = kind
        self.trust = rules.clamp_trust(self.trust + rules.TRUST_CHANGE[kind])

    # ---- pages and items
    def add_page(self, page_id, title=""):
        if page_id not in self.pages:
            self.pages.append(page_id)
            self.notices.append(("page", f"Journal page found: {title or page_id}"))

    def give_item(self, item_id, uses, name=""):
        if item_id not in self.items:
            self.items[item_id] = uses
            self.notices.append(("item", f"Got: {name or item_id}"))

    def can_use(self, item_id):
        return self.items.get(item_id, 0) != 0

    def use_item(self, item_id):
        """Spend one use. Returns False when there is nothing left to spend."""
        left = self.items.get(item_id, 0)
        if left == 0:
            return False
        if left > 0:
            self.items[item_id] = left - 1
        return True

    # ---- used by conditions in dialogue and maps
    def has(self, name):
        return (name in self.flags or name in self.clues or name in self.solved
                or name in self.pages or name in self.items)

    # ---- saving
    def to_dict(self):
        return {
            "version": SAVE_VERSION,
            "name": self.name,
            "area": self.area,
            "pos": list(self.pos) if self.pos else None,
            "facing": self.facing,
            "lv": self.lv,
            "exp": self.exp,
            "trust": self.trust,
            "flags": sorted(self.flags),
            "clues": list(self.clues),
            "solved": list(self.solved),
            "pages": list(self.pages),
            "items": dict(self.items),
            "choices": dict(self.choices),
            "playtime": round(self.playtime, 1),
        }

    @classmethod
    def from_dict(cls, d):
        s = cls(str(d["name"]))
        s.area = str(d["area"])
        s.pos = [float(d["pos"][0]), float(d["pos"][1])] if d.get("pos") else None
        s.facing = d.get("facing", "down")
        s.exp = int(d["exp"])      # LV is always worked out from EXP
        s.trust = rules.clamp_trust(int(d["trust"]))
        s.flags = set(d["flags"])
        s.clues = list(d["clues"])
        s.solved = list(d["solved"])
        s.pages = list(d["pages"])
        s.items = {k: int(v) for k, v in d["items"].items()}
        s.choices = dict(d["choices"])
        s.playtime = float(d.get("playtime", 0))
        return s
