"""Full runs of the real game, played by the robot in bot.py."""

import pytest
from bot import Bot

from pahina import rules, save

PAGES = ["page_1", "page_2", "page_3", "page_4"]


def test_required_path_alone_opens_every_door():
    """No side content at all: every LV gate must still open, with nothing to spare."""
    bot = Bot(trust="honest", name="Mina").play()
    s = bot.final_state
    assert s.exp == 790
    for area, need in (("canteen", 1), ("classrooms", 3), ("council", 5), ("faculty", 6), ("library", 8)):
        assert bot.lv_on_entry[area] >= need
    assert bot.saved_in == {"hall", "canteen", "classrooms", "council", "faculty", "library"}
    assert len([p for p in s.solved if p.endswith("_conf")]) == 5
    assert bot.ending == rules.GETS_MO_NA            # LV 8 and missing pages
    assert not save.load_memory()["blank_page"]


def test_every_word_ending():
    bot = Bot(trust="honest", optional="all").play()
    s = bot.final_state
    assert bot.ending == rules.EVERY_WORD
    assert s.lv == 10 and s.trust == 100 and len(s.pages) == 6
    assert set(s.items) == {"glasses", "library_card", "ballpen", "merienda", "highlighter"}
    assert {"jj", "enzo", "anjela", "juan", "angelo", "hairodin", "tala", "ngat"} <= bot.spoken
    everything = bot.app.content
    assert set(s.clues) == set(everything.clues)
    assert set(s.solved) == set(everything.puzzles)


def test_every_word_is_not_only_for_perfect_runs():
    """Pages, a little side content, seven honest explanations and some mistakes."""
    honest = ["t1_chat", "t2_zero", "t3_anjela", "t4_dalisay", "t5_tala", "tf_okay", "tf_ask"]
    bot = Bot(trust={c: "honest" for c in honest}, optional=PAGES + ["rev_1"], mistakes=True).play()
    assert bot.ending == rules.EVERY_WORD
    assert bot.final_state.trust == 85 and bot.final_state.lv == 9


def test_honest_mistakes_are_never_punished():
    bot = Bot(trust="mistake", mistakes=True).play()
    assert bot.final_state.trust == rules.TRUST_START
    assert bot.final_state.exp == 790
    assert bot.ending == rules.GETS_MO_NA


def test_blank_page_and_ngat_remembers():
    bot = Bot(trust="twist").play()
    assert bot.ending == rules.BLANK_PAGE and bot.final_state.trust == 0
    assert save.load_game() is None                   # the run is forgotten
    assert save.load_memory()["blank_page"]           # but Ngat is not

    second = Bot(trust="honest", name="Ulit")
    asked = []
    second.play(until=lambda b: b.app.scenes and getattr(b.app.top, "line", None)
                and "read properly" in b.app.top.line[3] and asked.append(1) is None)
    assert asked, "Ngat should ask whether you will read properly this time"


@pytest.mark.parametrize("twists", [2, 3])
def test_three_twists_are_enough(twists):
    ids = ["t1_chat", "t2_zero", "t3_anjela"][:twists]
    bot = Bot(trust={c: "twist" for c in ids}).play()
    assert bot.final_state.trust == 50 - 10 * twists
    assert (bot.ending == rules.BLANK_PAGE) == (twists == 3)
