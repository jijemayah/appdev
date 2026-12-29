"""EXP, LV, Trust, items and endings. No window needed."""

import pytest

from pahina import rules
from pahina.state import GameState


@pytest.mark.parametrize("exp, lv", [(0, 1), (99, 1), (100, 2), (199, 2), (400, 5), (799, 8), (800, 9),
                                     (900, 10), (5000, 10)])
def test_level_every_100_exp(exp, lv):
    assert rules.level_for(exp) == lv


def test_exp_values():
    assert rules.EXP_VALUES == {"clue": 10, "proof": 30, "confrontation": 50, "bugtong": 20, "review": 20}


def test_glasses_only_help_with_long_texts():
    assert rules.exp_for("proof", long_text=True, glasses=True) == 36
    assert rules.exp_for("clue", long_text=True, glasses=True) == 12
    assert rules.exp_for("proof", long_text=False, glasses=True) == 30
    assert rules.exp_for("proof", long_text=True, glasses=False) == 30


def test_exp_is_given_once():
    s = GameState()
    assert s.add_clue("a") == 10 and s.add_clue("a") == 0
    assert s.solve("p", "proof") == 30 and s.solve("p", "proof") == 0
    assert s.exp == 40


def test_level_up_is_announced():
    s = GameState()
    s.exp = 95
    s.add_clue("a")
    assert s.lv == 2
    assert [kind for kind, _ in s.notices] == ["clue", "level"]


def test_trust_changes():
    s = GameState()
    assert s.trust == 50
    s.record_choice("one", "honest")
    assert s.trust == 55
    s.record_choice("two", "twist")
    assert s.trust == 45
    s.record_choice("three", "mistake")
    assert s.trust == 45


def test_a_choice_counts_once():
    s = GameState()
    s.record_choice("one", "honest")
    s.record_choice("one", "twist")
    assert s.trust == 55 and s.choices == {"one": "honest"}


def test_trust_stays_between_0_and_100():
    s = GameState()
    for i in range(30):
        s.record_choice(f"up{i}", "honest")
    assert s.trust == 100
    for i in range(30):
        s.record_choice(f"down{i}", "twist")
    assert s.trust == 0


@pytest.mark.parametrize("lv, trust, pages, ending", [
    (9, 80, 6, rules.EVERY_WORD),
    (10, 100, 6, rules.EVERY_WORD),
    (8, 100, 6, rules.GETS_MO_NA),
    (10, 79, 6, rules.GETS_MO_NA),
    (10, 100, 5, rules.GETS_MO_NA),
    (8, 21, 0, rules.GETS_MO_NA),
    (10, 20, 6, rules.BLANK_PAGE),
    (8, 0, 0, rules.BLANK_PAGE),
])
def test_endings(lv, trust, pages, ending):
    assert rules.decide_ending(lv, trust, pages, 6) == ending


def test_items_run_out():
    s = GameState()
    s.give_item("ballpen", 3)
    s.give_item("ballpen", 3)                 # finding it twice does not refill it
    assert [s.use_item("ballpen") for _ in range(4)] == [True, True, True, False]
    assert not s.use_item("highlighter")      # never found
    s.give_item("glasses", -1)
    assert all(s.use_item("glasses") for _ in range(50))


def test_items_never_give_exp():
    s = GameState()
    for item in ("glasses", "library_card", "ballpen", "merienda", "highlighter"):
        s.give_item(item, 1)
        s.use_item(item)
    assert s.exp == 0 and s.lv == 1
