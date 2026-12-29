"""Single screens: doors, dialogue, puzzles with items, and layout."""

import pytest

from pahina.game.app import App, Input
from pahina.game.dialogue import DialogueScene, ReaderScene
from pahina.game.menus import NotebookScene, PauseScene, SettingsScene, TitleScene
from pahina.game.puzzle_scene import PuzzleScene
from pahina.game.story_scenes import IntroScene, NameScene
from pahina.game.world import WorldScene
from pahina.state import GameState

ORDER = [("canteen", "pro_done", 1), ("classrooms", "ch1_done", 3), ("council", "ch2_done", 5),
         ("faculty", "ch3_done", 6), ("library", "ch4_done", 8)]


@pytest.fixture
def app():
    app = App()
    app.settings["text_speed"] = 3
    return app


def walk_into(app, area, exp, flags):
    state = GameState("Mina")
    state.exp, state.flags = exp, set(flags)
    world = WorldScene(app, state, f"from_{area}")       # right in front of that door
    app.scenes = [world]
    for _ in range(120):
        app.update(1 / 60, Input(held=("up",)))
        if app.top is not world or state.area != "hall":
            break
    return world, state


@pytest.mark.parametrize("area, flag, lv", ORDER)
def test_doors(app, area, flag, lv):
    needed = (lv - 1) * 100
    if lv > 1:
        world, state = walk_into(app, area, needed - 1, {flag})
        assert state.area == "hall" and isinstance(app.top, DialogueScene)
        sign = app.top.line[3]
        real = app.content.areas[area]["sign"]
        assert sign != real and set(sign.split()) & set(real.split())     # scrambled, not empty
    world, state = walk_into(app, area, needed, set())                    # LV is fine, story is not
    assert state.area == "hall" and isinstance(app.top, DialogueScene)
    world, state = walk_into(app, area, needed, {flag})
    assert state.area == area


def test_options_cannot_be_picked_before_they_are_seen(app):
    """At Instant speed, one fast press used to choose an option nobody had read."""
    state = GameState("Mina")
    world = WorldScene(app, state, "start")
    app.scenes = [world]
    world.talk([{"choice": [{"text": "A", "kind": "honest"}, {"text": "B", "kind": "twist"}],
                 "id": "test", "ask": ["ngat", "Which one?"]}])
    app.update(1 / 60, Input(("confirm",)))
    assert not state.choices
    app.update(1 / 60, Input(("confirm",)))
    assert "test" in state.choices


def test_locked_text_gives_nothing_until_it_can_be_read(app):
    text_id, text = next((k, t) for k, t in app.content.texts.items() if t.get("lv", 1) > 1 and "clue" in t)
    state = GameState("Mina")
    world = WorldScene(app, state, "start")
    for exp, expected in ((0, False), ((text["lv"] - 1) * 100, True)):
        state.exp = exp
        app.scenes = [world]
        world.talk([{"read": text_id}])
        assert isinstance(app.top, ReaderScene) and app.top.locked is not expected
        for _ in range(30):
            app.update(1 / 60, Input())
        app.update(1 / 60, Input(("confirm",)))
        assert (text["clue"] in state.clues) is expected


@pytest.mark.parametrize("keep", ["answer", "line"])
def test_merienda_keeps_the_part_you_got_right(app, keep):
    state = GameState("Mina")
    state.give_item("merienda", 1)
    pid = next(k for k, p in app.content.puzzles.items() if p["kind"] == "proof" and len(p["rounds"]) == 1)
    result = []
    p = PuzzleScene(app, state, pid, result.append)
    app.scenes = [p]
    good, line = p.session.correct_position, p.session.round["proof"][0]
    lines = [i for i in range(len(p.session.passage)) if i not in p.session.round["proof"]]
    p.answer = good if keep == "answer" else (good + 1) % 3
    p.line = lines[0] if keep == "answer" else line
    p.submit()
    while not p.menu:
        app.update(1 / 60, Input(("confirm",)))
    app.update(1 / 60, Input(("down",)))
    app.update(1 / 60, Input(("confirm",)))              # eat it
    assert state.items["merienda"] == 0
    if keep == "answer":
        assert p.phase == "line" and p.kept_answer == good
        p.line = line
    else:
        assert p.phase == "answer" and p.kept_line == line
        p.answer = good
    app.update(1 / 60, Input(("confirm",)))
    assert result == [True]


def test_leaving_a_puzzle_is_safe(app):
    state, result = GameState("Mina"), []
    p = PuzzleScene(app, state, next(iter(app.content.puzzles)), result.append)
    app.scenes = [p]
    for button in ("cancel", "down", "confirm"):
        app.update(1 / 60, Input((button,)))
    assert result == [False] and state.exp == 0 and state.trust == 50


def test_intro_can_be_skipped_and_a_name_is_needed(app):
    app.scenes = [IntroScene(app)]
    app.update(1 / 60, Input(("cancel",)))
    for _ in range(60):
        app.update(1 / 60, Input())
    form = app.top
    assert isinstance(form, NameScene)
    app.update(1 / 60, Input(typed="  ", raw=("return",)))
    assert app.top is form and not app.busy
    app.update(1 / 60, Input(typed="Zoë the very long name"))
    assert len(form.name) == 12


def test_every_menu_draws(app):
    state = GameState("Mina")
    world = WorldScene(app, state, "start")
    for scene in (PauseScene(app, state), SettingsScene(app), NotebookScene(app, state), TitleScene(app)):
        app.scenes = [world, scene]
        for button in ("down", "right", "left", "up"):
            app.update(1 / 60, Input((button,)))
            app.draw()


def test_puzzles_fit_on_the_screen(app):
    """No answer may be drawn under the hint line at the bottom."""
    from pahina.game import ui
    lowest = []
    original = ui.paragraph
    try:
        ui.paragraph = lambda *a, **k: lowest.append(original(*a, **k)) or lowest[-1]
        for pid, puzzle in app.content.puzzles.items():
            p = PuzzleScene(app, GameState("Mina"), pid, None)
            for i in range(len(puzzle["rounds"])):
                p.session.index = i
                p.session._start_round()
                p.draw(app.screen)
    finally:
        ui.paragraph = original
    assert max(lowest) <= ui.H - 22
