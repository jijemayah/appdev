"""Saving, loading, damaged files, and what survives between runs."""

import json

from bot import Bot

from pahina import paths, rules, save
from pahina.game.app import App
from pahina.game.menus import TitleScene
from pahina.game.world import WorldScene
from pahina.state import GameState


def sample():
    s = GameState("Niña")
    s.area, s.pos, s.facing, s.exp = "council", [120.5, 200.0], "left", 430
    s.flags = {"met_ngat", "ch1_done"}
    s.add_clue("c1")
    s.solve("p1", "proof")
    s.add_page("page_0")
    s.give_item("ballpen", 3)
    s.use_item("ballpen")
    s.record_choice("t1", "honest")
    s.playtime = 61.5
    return s


def test_round_trip():
    s = sample()
    save.save_game(s)
    assert save.load_game().to_dict() == s.to_dict()


def test_save_holds_everything_the_brief_lists():
    save.save_game(sample())
    data = json.loads((paths.save_dir() / "save.json").read_text(encoding="utf-8"))
    assert data["area"] == "council" and data["pos"] == [120.5, 200.0]
    assert data["lv"] == 5 and data["exp"] == 470 and data["trust"] == 55
    assert data["items"] == {"ballpen": 2} and data["pages"] == ["page_0"] and data["solved"] == ["p1"]


def test_no_save():
    assert save.load_game() is None


def test_damaged_save_uses_the_backup():
    s = sample()
    save.save_game(s)
    s.exp = 900
    save.save_game(s)
    (paths.save_dir() / "save.json").write_text('{"version": 1, "na', encoding="utf-8")
    assert save.load_game().exp == 470
    (paths.save_dir() / "save.json").write_text("[]", encoding="utf-8")
    assert save.load_game().exp == 470
    (paths.save_dir() / "save.json.bak").write_text("nope", encoding="utf-8")
    assert save.load_game() is None


def test_blank_page_is_kept_apart_from_the_save():
    save.save_game(sample())
    save.record_ending(rules.BLANK_PAGE)
    save.clear_game()
    assert save.load_game() is None
    assert save.load_memory() == {"blank_page": True, "endings": [rules.BLANK_PAGE]}
    save.record_ending(rules.EVERY_WORD)      # a better ending does not make Ngat forget
    assert save.load_memory()["blank_page"]


def test_settings():
    assert save.load_settings() == save.DEFAULT_SETTINGS
    save.save_settings({"music": 2, "sound": 0, "text_speed": 1, "fullscreen": False})
    assert save.load_settings()["music"] == 2
    (paths.save_dir() / "settings.json").write_text('{"music": "loud", "sound": 3}', encoding="utf-8")
    assert save.load_settings() == {**save.DEFAULT_SETTINGS, "sound": 3}


def test_quit_and_continue_in_every_area():
    """Save at each bookmark, close the game, open it again, press Continue, and still finish."""
    bot = Bot(trust="honest", optional="all")
    bot.resume = True
    restarts = []
    while bot.ending is None:
        saves = len(bot.saved_in)
        bot.act()
        if len(bot.saved_in) == saves:
            continue
        while not isinstance(bot.app.top, WorldScene) or bot.app.busy:
            bot.act()
        before = bot.app.top.state.to_dict()
        bot.app = App()
        bot.app.settings["text_speed"] = 3
        bot.app.push(TitleScene(bot.app))
        while not isinstance(bot.app.top, WorldScene) or bot.app.busy:
            bot.act()
        after = bot.app.top.state.to_dict()
        for key in ("playtime", "pos"):
            before.pop(key), after.pop(key)
        assert after == before
        restarts.append(after["area"])
    assert sorted(restarts) == ["canteen", "classrooms", "council", "faculty", "hall", "library"]
    assert bot.ending == rules.EVERY_WORD
