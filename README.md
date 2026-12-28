# The Peloponnesian War, 431-404 BC

A turn-based strategy game of the war between Athens and Sparta, written in Python with pygame.
Play either side against the computer, or two players on one machine.

## Running it

You need Python 3.9 or newer.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python peloponnesian_wars.py
```

On Windows use `.venv\Scripts\pip` and `.venv\Scripts\python` instead.

The game needs no image or sound files: the map, the city icons, the sound effects and the music
are all drawn or synthesized by the program.

### As a double-click app

```bash
.venv/bin/pip install pyinstaller
.venv/bin/python build_app.py
```

This writes `dist/Peloponnesian War.app` (macOS), which starts with a double-click and needs neither a
terminal nor Python. Its first start takes several seconds. It is not signed with an Apple developer
certificate, so on another Mac you must right-click it and choose Open the first time. Building on
Windows or Linux should work the same way but has not been tried.

## Playing

Each turn is a season, summer then winter. You win by taking the enemy capital, by breaking the
enemy's morale, or by holding the stronger standing when the war ends in 404 BC.

| Do this | To |
| --- | --- |
| Click a city | Inspect it and give orders |
| Army / Fleet, then click a ringed city | Send a force (red ring: a fight, and you see the odds first) |
| Space | End the season |
| U, or Ctrl/Cmd+Z | Undo the last order |
| Tab | Jump to the next force still waiting for orders |
| A | Ask your advisor for one sensible order |
| History, or a commander's name | Read what really happened there, or who he was |
| F, or F11 | Full screen and back (the window can also be resized) |
| Mouse wheel, + and - | Zoom |
| Right-drag, arrow keys | Move around the map |
| M | Sound: all, effects only, off |
| H | The rules, in two pages |
| Esc | Clear the selection |

The title screen sets the difficulty, fog of war, the first-turn guide, the starting year
(431, 415 or 413 BC), one or two players, and sound. When a war ends, the summary offers a replay
of the whole war on the map, season by season.

## Files

| File | What it holds |
| --- | --- |
| `peloponnesian_wars.py` | The interface: map, panels, dialogs, input |
| `game.py` | The rules: movement, battles, sieges, economy, politics, peace |
| `ai.py` | The computer opponent |
| `events.py` | Commanders and the historical decisions |
| `notes.py` | The short histories of every city and commander |
| `scenarios.py` | The 415 BC and 413 BC starting points |
| `world.py` | Cities, roads, sea lanes, coastlines, unit and trade numbers |
| `sounds.py` | Synthesized sound effects and the lyre theme |
| `build_app.py` | Packages the game as a double-click app |
| `tests/` | Checks that run without a window |

Saved wars are written beside the game as `savegame.pkl` (the autosave) and `save1.pkl` to
`save3.pkl`. The packaged app keeps them in your own folder instead (on macOS,
`~/Library/Application Support/Peloponnesian War`). They are tied to the version of the rules that
wrote them: after a rules change, older saves are ignored.

## Tests

```bash
.venv/bin/python tests/simulate.py 40          # 40 computer-against-computer wars: errors and balance
.venv/bin/python tests/simulate.py 30 415      # the same from the 415 BC start
.venv/bin/python tests/test_interface.py       # drives the real interface with no window or sound
```

`simulate.py` checks the rules' invariants after every turn and prints who won and how.
`test_interface.py` plays through the screens the way a player would, including four whole wars,
and writes its saves to a temporary folder. Neither opens a window.
