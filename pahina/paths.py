"""Where game files and player files live, in source runs and PyInstaller builds."""

import os
import sys
from pathlib import Path


def root() -> Path:
    """Folder that holds data/ and assets/."""
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


def data(*parts) -> Path:
    return root().joinpath("data", *parts)


def assets(*parts) -> Path:
    return root().joinpath("assets", *parts)


def save_dir() -> Path:
    """Per-user folder, so saves survive updates. PAHINA_SAVE_DIR overrides it for tests."""
    override = os.environ.get("PAHINA_SAVE_DIR")
    if override:
        folder = Path(override)
    elif os.environ.get("APPDATA"):
        folder = Path(os.environ["APPDATA"]) / "Pahina404"
    else:
        folder = Path.home() / ".pahina404"
    folder.mkdir(parents=True, exist_ok=True)
    return folder
