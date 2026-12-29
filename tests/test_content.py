"""The story data, the puzzles and the maps."""

import pytest
import pytmx

from pahina import paths, rules
from pahina.puzzle import CORRECT, WRONG_ANSWER, WRONG_BOTH, WRONG_LINE, PuzzleSession
from pahina.scramble import scramble
from pahina.state import GameState

GATES = {"hall": 1, "canteen": 1, "classrooms": 3, "council": 5, "faculty": 6, "library": 8}


def test_no_mistakes_in_the_data(content):
    assert content.problems() == []


def test_gates(content):
    assert {k: a["lv"] for k, a in content.areas.items()} == GATES


def test_one_confrontation_per_chapter(content):
    assert sum(p["kind"] == "confrontation" for p in content.puzzles.values()) == 5


def test_intro_has_seven_panels(content):
    assert len(content.intro) == 7


def test_all_named_characters_exist(content):
    names = {s["name"] for s in content.speakers.values()}
    assert {"JJ", "Enzo", "Anjela", "Juan", "Angelo", "Hairodin", "Tala", "Ngat"} <= names


def test_texts_needed_for_the_story_are_never_locked(content):
    needed = {p["passage_from"] for p in content.puzzles.values() if "passage_from" in p}
    needed |= {k for k, t in content.texts.items() if t.get("required")}
    assert needed
    for key in needed:
        assert content.texts[key].get("lv", 1) == 1, key


def test_every_locked_text_can_be_opened(content):
    assert all(t.get("lv", 1) <= rules.MAX_LV for t in content.texts.values())


# ---- scrambled text
def test_scramble_keeps_some_words():
    line = "Every Friday the Reading Club sets out six chairs beside the big window."
    mixed = scramble(line, "x")
    words, seen = line.split(), mixed.split()
    kept = [w for w, m in zip(words, seen) if w == m]
    assert len(words) == len(seen) and len(line) == len(mixed)
    assert 1 <= len(kept) < len(words) / 2
    assert mixed == scramble(line, "x")            # it does not flicker


# ---- puzzles
PUZZLE = {"kind": "proof", "passage": ["a", "b", "c"], "rounds": [
    {"answers": ["right", "bad", "worse"], "proof": [1], "react": ["r1", "r2"]}]}


def session():
    state = GameState()
    return PuzzleSession("p", PUZZLE, state), state


def test_answer_and_line_are_both_needed():
    s, state = session()
    good = s.correct_position
    bad = (good + 1) % 3
    assert s.submit(good, 0) == WRONG_LINE
    assert s.submit(bad, 1) == WRONG_ANSWER
    assert s.submit(bad, 0) == WRONG_BOTH
    assert state.exp == 0 and state.trust == 50 and not s.finished
    assert s.submit(good, 1) == CORRECT
    assert s.finished and state.exp == 30


def test_every_wrong_answer_has_its_own_reaction():
    s, _ = session()
    replies = [s.reaction(i) for i in range(3)]
    assert replies[s.correct_position] is None
    assert {r for r in replies if r} == {"r1", "r2"}


def test_ballpen_never_crosses_out_the_right_answer():
    s, state = session()
    assert not s.use_ballpen()
    state.give_item("ballpen", 3)
    assert s.use_ballpen() and s.use_ballpen()
    assert not s.use_ballpen()                     # nothing wrong is left to cross out
    assert s.correct_position not in s.removed and state.items["ballpen"] == 1


def test_highlighter_marks_the_proof():
    s, state = session()
    state.give_item("highlighter", 5)
    assert s.use_highlighter() and s.marked == {1}
    assert not s.use_highlighter() and state.items["highlighter"] == 4


# ---- maps
@pytest.mark.parametrize("area", GATES)
def test_maps(content, area):
    tmx = pytmx.TiledMap(str(paths.data("maps", f"{area}.tmx")))
    objects = {o.name: o for o in tmx.get_layer_by_name("entities")}
    assert list(tmx.get_layer_by_name("collision"))
    assert sum(o.type == "bookmark" for o in objects.values()) == 1
    for o in objects.values():
        if o.type in ("npc", "thing", "bookmark"):
            assert o.properties["scene"] in content.scenes, o.name
        elif o.type == "door":
            assert o.properties["target"] in content.areas
    for goal in content.objectives:
        if goal["area"] == area:
            assert goal["target"] in objects, goal["target"]
