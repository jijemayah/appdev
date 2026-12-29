import os
import sys
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest


@pytest.fixture(autouse=True)
def private_saves(tmp_path, monkeypatch):
    """Tests never touch the player's real save files."""
    monkeypatch.setenv("PAHINA_SAVE_DIR", str(tmp_path / "saves"))


@pytest.fixture(scope="session")
def content():
    from pahina.content import Content
    return Content()
