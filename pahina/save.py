"""Save files. Three small JSON files in the player's own folder:

save.json      the current run (with save.json.bak as a safety copy)
memory.json    what survives between runs: endings seen, and whether Ngat remembers
settings.json  volume, text speed, fullscreen
"""

import json
import os

from . import paths, rules
from .state import SAVE_VERSION, GameState

DEFAULT_SETTINGS = {"music": 6, "sound": 7, "text_speed": 2, "fullscreen": False}


def _write(name, data):
    """Write to a temp file first, so a crash cannot leave half a save behind."""
    target = paths.save_dir() / name
    tmp = target.with_name(name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    if name == "save.json" and target.exists():
        os.replace(target, target.with_name(name + ".bak"))
    os.replace(tmp, target)


def _read(name):
    try:
        with open(paths.save_dir() / name, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def save_game(state):
    _write("save.json", state.to_dict())


def load_game():
    """The saved run, the backup if the save is damaged, or None."""
    for name in ("save.json", "save.json.bak"):
        data = _read(name)
        if not data or data.get("version") != SAVE_VERSION:
            continue
        try:
            return GameState.from_dict(data)
        except (KeyError, TypeError, ValueError, AttributeError, IndexError):
            continue
    return None


def clear_game():
    for name in ("save.json", "save.json.bak"):
        (paths.save_dir() / name).unlink(missing_ok=True)


def load_memory():
    data = _read("memory.json") or {}
    return {"blank_page": bool(data.get("blank_page")),
            "endings": [e for e in data.get("endings", []) if isinstance(e, str)]}


def record_ending(ending):
    """Kept apart from the save, so starting over does not make Ngat forget."""
    memory = load_memory()
    if ending not in memory["endings"]:
        memory["endings"].append(ending)
    if ending == rules.BLANK_PAGE:
        memory["blank_page"] = True
    _write("memory.json", memory)
    return memory


def load_settings():
    settings = dict(DEFAULT_SETTINGS)
    for key, value in (_read("settings.json") or {}).items():
        if key in settings and type(value) is type(settings[key]):
            settings[key] = value
    return settings


def save_settings(settings):
    _write("settings.json", settings)
