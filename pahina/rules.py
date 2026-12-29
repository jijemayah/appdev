"""The numbers of the game: EXP, LV, Trust and endings. No pygame in here."""

EXP_VALUES = {"clue": 10, "proof": 30, "confrontation": 50, "bugtong": 20, "review": 20}
EXP_PER_LV = 100
MAX_LV = 10

TRUST_START = 50
TRUST_CHANGE = {"honest": 5, "twist": -10, "mistake": 0}

GLASSES_BONUS = 0.20

EVERY_WORD = "every_word"
GETS_MO_NA = "gets_mo_na"
BLANK_PAGE = "blank_page"
EVERY_WORD_LV = 9
EVERY_WORD_TRUST = 80
BLANK_PAGE_TRUST = 20


def level_for(exp: int) -> int:
    return min(MAX_LV, 1 + max(0, exp) // EXP_PER_LV)


def exp_for(kind: str, long_text: bool = False, glasses: bool = False) -> int:
    base = EXP_VALUES[kind]
    if long_text and glasses:
        return round(base * (1 + GLASSES_BONUS))
    return base


def clamp_trust(value: int) -> int:
    return max(0, min(100, value))


def decide_ending(lv: int, trust: int, pages: int, total_pages: int) -> str:
    """Blank Page is checked first. Trust only ever drops through deliberate twisting."""
    if trust <= BLANK_PAGE_TRUST:
        return BLANK_PAGE
    if lv >= EVERY_WORD_LV and trust >= EVERY_WORD_TRUST and pages >= total_pages:
        return EVERY_WORD
    return GETS_MO_NA
