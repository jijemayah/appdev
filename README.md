# Pahina 404

A 2D story game about reading to the end.

You are a new transferee at the **Pamantasan ng Malulupit**, a fictional university where everyone
skims, everyone nods, and nobody asks. A small creature named Ngat has been eating the words people
skip. A student named Tala wrote something important a year ago, and no one finished reading it.

There is no combat. You explore, listen, and prove what a text really says by picking the right
answer **and** the line that supports it. About 70% English, 30% Filipino and Taglish.

![Title screen](docs/title.png)
![Choosing how to explain a misunderstanding](docs/choice.png)
![Proving an answer with a line from the text](docs/proof.png)

## Play

**On Windows, without Python:** build the game once (see below) and open
`dist/Pahina404/Pahina404.exe`. To share it, zip and send the whole `Pahina404` folder.

**From the source code**, with Python 3.12:

```powershell
git clone https://github.com/jijemayah/appdev.git
cd appdev
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

| Key | What it does |
|---|---|
| Arrow keys or WASD | Walk, move in menus |
| Z, Enter, Space or E | Talk, read, confirm |
| X or Backspace | Back, skip the intro |
| C or Tab | Notebook (your bag during a puzzle) |
| Esc or P | Pause |
| F11 | Fullscreen |

Text speed and volume are in Settings.

## How it works

- **LV 1 to 10**, 100 EXP each. Clue 10, proof 30, hearing someone out 50, bugtong and reviews 20.
  Everything gives EXP once.
- **Doors open by LV:** Canteen 1, Classrooms 3, Student Council 5, Faculty Room 6, Library Archives 8.
  The main story alone always gives enough EXP. Text above your LV is scrambled.
- **Mistakes cost nothing.** You get a funny reply and another try.
- **Saving:** walk into a glowing bookmark. There is one in every area.
- **Items:** Reading Glasses, Library Card, Lucky Ballpen, Merienda, Highlighter.

<details>
<summary>Spoilers: Trust and the three endings</summary>

Trust is hidden. It starts at 50. An honest explanation gives +5, deliberately twisting someone's
words gives -10, and an honest mistake changes nothing.

- **Every Word:** LV 9 or higher, Trust 80 or higher, and all six journal pages.
- **Gets Mo Na?:** any other run.
- **Blank Page:** Trust 20 or lower. The run is erased, but Ngat remembers.

</details>

Saves are in `%APPDATA%\Pahina404`: `save.json` (this run), `memory.json` (endings, and what Ngat
remembers) and `settings.json`. Delete the folder to start completely fresh.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

These check EXP, LV, Trust, items, endings, saves, puzzles, maps and doors. A robot in `tests/bot.py`
also plays the whole game with button presses only and reaches all three endings.

## Build the Windows game

```powershell
.\.venv\Scripts\python.exe -m PyInstaller pahina404.spec --noconfirm
```

## Change the game

| Folder | What is in it |
|---|---|
| `data/dialogue/` | Every conversation, one file per chapter |
| `data/puzzles/` | Puzzles. The **first** answer is the correct one; the game shuffles them |
| `data/maps/` | Maps. Open the `.tmx` files in [Tiled](https://www.mapeditor.org/) |
| `data/*.json` | Areas, items, clues, documents, journal pages, goals, intro, endings |
| `pahina/` | Rules, saves, dialogue and puzzle logic, with no pygame inside |
| `pahina/game/` | Screens, drawing, input and sound |
| `tools/` | Scripts that made the art, maps and audio |

The steps you can use in dialogue files are listed at the top of `pahina/script.py`.
After editing, run the tests: they catch missing ids, broken conditions and unreachable people.

Running `tools/make_maps.py` **replaces** the `.tmx` files, so skip it once you edit maps in Tiled.

## Credits

Furniture tiles by Kenney (CC0), fonts under the SIL Open Font License, everything else original.
Details, links and licenses are in [CREDITS.md](CREDITS.md).

Pamantasan ng Malulupit is fictional. Any resemblance to a real school is a coincidence.

If someone you know has gone quiet, ask them how they are. Then ask again.
