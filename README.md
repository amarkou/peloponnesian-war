![The Peloponnesian War, 431-404 BC](screenshots/logo.png)

# The Peloponnesian War, 431-404 BC

[![tests](https://github.com/amarkou/peloponnesian-war/actions/workflows/tests.yml/badge.svg)](https://github.com/amarkou/peloponnesian-war/actions/workflows/tests.yml)

A turn-based strategy game of the war between Athens and Sparta, written in Python with pygame.
Play either side against the computer, or two players on one machine.

![The map at the outbreak of the war](screenshots/map.png)

Armies march by road and fleets sail the sea lanes; cities are besieged, starved and stormed; trade,
grain and silver pay for it all. Inside every city democrats and oligarchs pull toward Athens or
Sparta, neutrals can be courted, Persia can be bought, and the turning points of the real war
(the plague, Pylos, Sicily, Decelea, Aegospotami) arrive as decisions for you to take.

## Download

From the [latest release](https://github.com/amarkou/peloponnesian-war/releases/latest), take the
file for your computer. None of them needs Python or a terminal.

| Your computer | File |
| --- | --- |
| Mac with Apple silicon (M1 and later) | `Peloponnesian-War-macOS-arm64.zip` |
| Mac with an Intel processor | `Peloponnesian-War-macOS-intel.zip` |
| Windows | `Peloponnesian-War-Windows.zip` |

Unzip it. On a Mac, double-click the app. On Windows, open the `Peloponnesian War` folder and
double-click the `Peloponnesian War` program inside it.

The apps are not signed with a paid developer certificate, so your system will hesitate the first
time:

- **macOS:** right-click the app and choose Open. On recent versions, open System Settings, go to
  Privacy & Security, and press Open Anyway.
- **Windows:** on the "Windows protected your PC" notice, press More info, then Run anyway.

The first start takes several seconds. GitHub builds the three apps for every release and checks
that each one starts; only the Apple-silicon one has been played.

## Running from source

You need Python 3.9 or newer.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python peloponnesian_wars.py
```

On Windows use `.venv\Scripts\pip` and `.venv\Scripts\python` instead.

The game needs no image or sound files: the map, the logo, the city icons, the emblems, the sound effects and
the music are all drawn or synthesized by the program.

To package the app yourself:

```bash
.venv/bin/pip install pyinstaller
.venv/bin/python build_app.py
```

This writes `dist/Peloponnesian War.app` on macOS, and a `dist/Peloponnesian War` folder holding the
program on Windows (where you also need `pip install pillow`, for the icon).

## Playing

Each turn is a season, summer then winter. You win by taking the enemy capital, by breaking the
enemy's morale, or by holding the stronger standing when the war ends in 404 BC.

With the guide on, seventeen short lessons lead you through your first two seasons: moving an army,
a siege, the fleet, envoys, factions, the advisor, and how the war is won.

| Do this | To |
| --- | --- |
| Click a city | Inspect it and give orders |
| Army / Fleet, then click a ringed city | Send a force (red ring: a fight, and you see the odds first) |
| Space | End the season |
| U, or Ctrl/Cmd+Z | Undo the last order |
| Tab | Jump to the next force still waiting for orders |
| A | Ask your advisor for one sensible order |
| History, or a commander's name | Read what really happened there, or who he was |
| Mouse wheel, + and - | Zoom |
| Right-drag, arrow keys | Move around the map |
| M | Options: music and effects volume, full screen |
| F, or F11 | Full screen and back (the window can also be resized) |
| H | The rules, in two pages |
| Esc | Clear the selection |

The title screen sets the difficulty, fog of war, the guide, the starting year, one or two players,
and the volume of the music and the effects.

There are three starting years. From 431 BC you fight all twenty-seven years. From 415 BC you start
on the eve of the Sicilian expedition. From 413 BC, with the armada before Syracuse and Decelea
about to be fortified, Athens is judged against her real fate rather than against Sparta: she wins
by reaching 404 BC unconquered with a standing of at least 125.

When a war ends, the summary charts it and offers a replay of the whole war on the map, season by
season.

## Screenshots

| | |
| --- | --- |
| ![Title screen](screenshots/title.png) | ![A battle](screenshots/battle.png) |
| ![The advisor](screenshots/advisor.png) | ![A history note](screenshots/history.png) |
| ![The end-of-war summary](screenshots/summary.png) | ![The war replayed](screenshots/replay.png) |

## Files

| File | What it holds |
| --- | --- |
| `peloponnesian_wars.py` | The interface: map, panels, dialogs, input |
| `game.py` | The rules: movement, battles, sieges, economy, politics, peace |
| `ai.py` | The computer opponent, and the advisor |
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
and writes its saves to a temporary folder. Neither opens a window. GitHub runs both on every push.
`tests/check_app.py` starts the packaged app, invisibly, to see that it runs.

## Licence

[MIT](LICENSE): you may use, change and share this code, keeping the copyright notice.
