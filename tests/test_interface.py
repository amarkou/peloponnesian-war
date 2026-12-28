"""Drives the real interface with no window and no sound, the way a player would: clicking cities and
buttons, answering dialogs, ending seasons. Saves go to a temporary folder, never to your own.

    python tests/test_interface.py                 run everything
    python tests/test_interface.py --shots DIR     also save screenshots of the main screens to DIR
"""
import os
import pickle
import random
import sys
import tempfile

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import pygame  # noqa: E402

import ai  # noqa: E402
import events  # noqa: E402
import notes  # noqa: E402
import peloponnesian_wars as pw  # noqa: E402
from game import LAST_TURN, Game  # noqa: E402
from sounds import RATE, Sounds, _bank  # noqa: E402
from world import ATH, BUILDINGS, LAND_UNITS, SIDES, SPA, UNITS  # noqa: E402

SHOTS = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
pw.SAVE = os.path.join(tempfile.mkdtemp(prefix="pelop-test-"), "savegame.pkl")
pygame.init()
SCREEN = pygame.display.set_mode((pw.W, pw.H))
MOUSE = [(5, 5)]
pygame.mouse.get_pos = lambda: MOUSE[0]


class Spy:
    """Stands in for the sound system and remembers what it was asked to play, and how loud."""

    def __init__(self):
        self.heard, self.loud = [], None

    def play(self, name):
        if name:
            self.heard.append(name)

    def levels(self, music, effects):
        self.loud = (music, effects)


def new_app(side=ATH, **options):
    app = pw.App(SCREEN, Spy())
    app.options.update(guide=False, **options)
    app.new_game(side)
    return app


def shot(app, name):
    if SHOTS:
        app.tick += 1
        app.draw()
        pygame.image.save(SCREEN, os.path.join(SHOTS, name + ".png"))


def dialog_buttons(app):
    app.draw()
    return [b for b in app.buttons if b[2]]


def answer(app, index=0):
    """Click an option of the front dialog (by position: -1 is the last)."""
    app.click(dialog_buttons(app)[index][0].center, 1)


def settle(app, choose=lambda app, n: 0, limit=4000):
    """Answer dialogs, sit through replays and take over at hand-overs until the player is free to act."""
    for _ in range(limit):
        if app.g is None:
            return
        if app.dialogs:
            if app.dialogs[0].get("summary"):
                return
            answer(app, choose(app, len(app.dialogs[0]["options"])))
        elif app.cover:
            app.begin_seat(app.cover)
        elif app.play:
            app.frame()
        else:
            return
    raise AssertionError("the interface never came to rest")


def click_button(app, text):
    """Click the enabled button, or the clickable name, that shows this text."""
    found, real, real_link = [], app.button, app.link

    def probe(rect, label, action, enabled=True, *args, **kwargs):
        if text in label and enabled:
            found.append(pygame.Rect(rect))
        return real(rect, label, action, enabled, *args, **kwargs)

    def probe_link(label, *args, **kwargs):
        rect = real_link(label, *args, **kwargs)
        if text in label:
            found.append(rect)
        return rect
    app.button, app.link = probe, probe_link
    app.draw()
    app.button, app.link = real, real_link
    assert found, f"no enabled button showing {text!r}"
    app.click(found[0].center, 1)


def click_city(app, cid):
    app.click(app.scr(app.pos[cid]), 1)


# what to press, once the advisor has shown the place, to give each kind of order
PRESS = {"recruit": lambda args: UNITS[args[2]]["name"], "build": lambda args: BUILDINGS[args[2]][0],
         "envoy": lambda args: "Send envoys", "embassy": lambda args: "Send an embassy", "fund": lambda args: "Fund",
         "assault": lambda args: "Assault the walls", "sally": lambda args: "Sortie",
         "break_out": lambda args: "Break the blockade"}


def follow_advice(app, choose=lambda app, n: 0):
    """Ask the advisor, press Show me, and give the order it names through the ordinary controls."""
    order, args = ai.advise(app.g, app.g.human)
    app.show_advice()
    assert app.dialogs[0]["title"] == "Your advisor"
    app.zoom, app.cam = 1.0, (0.0, 0.0)  # (a player would scroll to the place; the test looks at the whole map)
    answer(app, 0)
    if order == "move":
        assert app.selected == args[1] and app.pick == args[3] and args[2] in app.dests, (args, app.dests)
        click_city(app, args[2])
        if app.dialogs and app.dialogs[0]["options"][0][0] == "Give the order":
            answer(app, 0)
    elif order == "change_party":
        answer(app, 0)  # the council is on screen: hand it over
    else:
        click_button(app, PRESS[order](args))
    settle(app, choose)
    return order


def watch_replay(app):
    """From the summary, run the replay of the whole war to its last season and come back."""
    answer(app, 1)
    last = len(app.rewind["frames"]) - 1
    assert not app.dialogs and last == len(app.g.history)
    for _ in range(60 * last + 60):
        if app.rewind["i"] == last:
            break
        app.frame()
    assert app.rewind["i"] == last, "the replay never reached the end of the war"
    return last


def end_season(app, choose=lambda app, n: 0):
    if app.g.idle(app.g.human):
        app.end_turn(sure=True)
    else:
        app.end_turn()
    settle(app, choose)


# ---- the tests ----------------------------------------------------------------------------

def test_sound():
    sounds = Sounds()
    assert len(sounds.bank) == 10, sounds.bank.keys()
    for name, wave in _bank().items():
        assert 0.03 < len(wave) / RATE < 1.6 and max(abs(v) for v in wave) > 2000, name
        sounds.play(name)
    sounds.play(None)
    for _ in range(200):  # the theme is composed in the background
        sounds.levels(1.0, 1.0)
        if sounds.playing:
            break
        pygame.time.wait(50)
    assert sounds.playing, "the theme never started"
    sounds.levels(0.4, 0.5)
    sounds.play("click")
    assert sounds.playing and abs(sounds.theme.get_volume() - 0.55 * 0.4) < 0.02
    assert abs(sounds.bank["click"].get_volume() - 0.5) < 0.02
    sounds.levels(0.0, 0.5)
    assert not sounds.playing, "music turned down to nothing must stop"
    return "ten effects and the theme are built, start, stop and follow their volumes"


def test_options():
    app = pw.App(SCREEN, Spy())  # the title screen
    app.draw()
    assert [key for _, _, key in app.sliders] == ["music", "effects"]
    track = app.sliders[0][1]
    app.click((track.x + track.w // 2, track.centery), 1)
    assert app.options["music"] == 0.5
    drag = pygame.event.Event(pygame.MOUSEMOTION, pos=(track.x - 6, track.centery), rel=(-9, 0), buttons=(1, 0, 0))
    app.handle(drag)
    app.draw()
    assert app.options["music"] == 0.0 and app.sounds.loud == (0.0, 1.0)
    app.options.update(guide=False)
    app.new_game(ATH)
    settle(app)
    app.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_m, mod=0))
    assert app.dialogs[0]["title"] == "Options"
    app.draw()
    track = app.sliders[1][1]
    app.click((track.x + round(0.3 * track.w), track.centery), 1)
    assert app.options["effects"] == 0.3
    shot(app, "options")
    click_button(app, "Full screen or window")  # with no real window there is nothing to switch
    click_button(app, "Close")
    assert not app.dialogs
    click_button(app, "Options (M)")
    answer(app)
    app.draw()
    assert not app.dialogs and app.sounds.loud == (0.0, 0.3)
    return "music and effects each have a volume bar, on the title screen and in the options (M)"


def test_private_chronicle():
    app = new_app(players=2)
    settle(app)
    g = app.g

    def reads(side, words):
        g.human = side
        return any(words in text for _, _, text in app.chronicle())
    click_city(app, "larissa")
    click_button(app, "Send envoys")
    g.embassy(SPA)
    g.fund(ATH, "chalcis")  # silver in her own city
    g.fund(ATH, "megara")   # silver in Sparta's city: Sparta notices
    for side, words, seen in ((ATH, "envoys are heard at Larissa", True), (SPA, "envoys are heard at Larissa", False),
                              (SPA, "satrap at Sardis", True), (ATH, "satrap at Sardis", False),
                              (ATH, "democrats of Chalcis", True), (SPA, "democrats of Chalcis", False),
                              (ATH, "democrats of Megara", True), (SPA, "democrats of Megara", True)):
        assert reads(side, words) == seen, (side, words, seen)
    assert reads(SPA, "the war begins"), "what happens in the open is read by both"
    g.fog = False
    assert reads(SPA, "envoys are heard at Larissa") and reads(ATH, "satrap at Sardis"), "no fog, no secrets"
    return "each side's envoys, embassies and bribes stay out of the other's chronicle while the fog is on"


def test_late_start():
    g = Game(seed=1, scenario="413")
    g.turn = LAST_TURN
    assert g.score(ATH) >= 125
    g.start_round()
    assert g.winner == ATH and "outlasted" in g.win_reason, g.win_reason
    g = Game(seed=1, scenario="413")
    g.turn, g.morale[ATH] = LAST_TURN, 5.0
    assert g.score(ATH) < 125 < g.score(SPA)
    g.start_round()
    assert g.winner == SPA and "needed 125" in g.win_reason, g.win_reason
    g = Game(seed=1)
    g.turn = LAST_TURN
    g.start_round()
    assert "emerges the stronger" in g.win_reason, "the full war is still decided by who stands higher"
    app = new_app(start="413")
    assert "standing of at least 125" in app.dialogs[0]["text"]
    settle(app)
    app.draw()
    return "from 413 BC Athens wins by ending the war unconquered with a standing of 125, not by outscoring Sparta"


def test_lessons():
    app = pw.App(SCREEN, Spy())  # the guide is on unless turned off
    app.new_game(ATH)
    settle(app)
    g = app.g
    lessons = len(app.guide_steps())

    def at(n):
        app.draw()
        assert app.guide == n, f"at lesson {app.guide}, expected {n}"
    at(0)
    click_button(app, "Next")
    at(1)
    click_city(app, "athens")
    at(2)
    app.pick_all(("hop",), g.ready(ATH, g.cities["athens"]))
    at(3)
    app.select(None)  # Esc: the force stays at home
    at(4)
    click_city(app, "athens")
    click_button(app, "Peltasts")  # raising troops
    at(5)
    click_button(app, "Next")
    at(6)
    click_city(app, "potidaea")  # the siege
    at(7)
    click_button(app, "Next")
    at(8)
    shot(app, "lesson")
    click_city(app, "athens")  # the fleet: a blockade of Corinth
    app.pick_all(("tri",), g.ready(ATH, g.cities["athens"]))
    click_city(app, "corinth")
    answer(app, 0)
    settle(app)
    at(9)
    click_city(app, "larissa")  # envoys
    click_button(app, "Send envoys")
    at(10)
    click_button(app, "Next")
    at(11)
    app.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a, mod=0))  # the advisor
    answer(app, 1)
    at(12)
    end_season(app)
    assert app.g.turn == 1
    at(13)
    click_button(app, "Next")
    at(14)
    click_button(app, "Next")
    at(15)
    app.select(None)
    click_button(app, "Council")
    answer(app, -1)
    at(16)
    assert lessons == 17
    click_button(app, "Done")
    assert app.guide is None
    app = pw.App(SCREEN, Spy())  # Sparta's lessons, read and skipped without doing any of them
    app.new_game(SPA)
    settle(app)
    pressed = []
    while app.guide is not None:
        app.draw()
        label = next(word for word in ("Next", "Skip", "Done") if any(word == b_label for b_label in guide_labels(app)))
        pressed.append(label)
        click_button(app, label)
    assert len(pressed) == lessons and pressed[-1] == "Done" and "Skip" in pressed, pressed
    return f"{lessons} lessons lead a new player through two seasons, each task moving on when it is done"


def guide_labels(app):
    """The faces of the buttons now on screen."""
    labels, real = [], app.button

    def probe(rect, label, *args, **kwargs):
        labels.append(label)
        return real(rect, label, *args, **kwargs)
    app.button = probe
    app.draw()
    app.button = real
    return labels


def test_undo():
    app = new_app()
    settle(app)
    g = app.g
    silver, hop = g.treasury[ATH], g.cities["athens"].units[ATH]["hop"]
    click_city(app, "athens")
    click_button(app, "Hoplites")
    assert app.g.cities["athens"].units[ATH]["hop"] == hop + 1 and len(app.undo) == 1
    click_button(app, "Undo")
    g = app.g
    assert (g.treasury[ATH], g.cities["athens"].units[ATH]["hop"]) == (silver, hop) and not app.undo
    click_city(app, "chios")
    app.pick_all(("tri",), g.ready(ATH, g.cities["chios"]))
    ships = g.cities["chios"].units[ATH]["tri"]
    click_city(app, "samos")
    assert app.g.cities["chios"].units[ATH]["tri"] == 0 and len(app.undo) == 1
    app.undo_last()
    assert app.g.ready(ATH, app.g.cities["chios"])["tri"] == ships, "undone ships must be ready again"
    click_city(app, "athens")
    click_button(app, "Peltasts")
    click_city(app, "athens")
    app.pick_all(("hop", "cav"), app.g.ready(ATH, app.g.cities["athens"]))
    click_city(app, "megara")
    assert "Megara" in app.dialogs[0]["title"]
    answer(app, 0)
    settle(app)
    assert not app.undo, "an attack must not be undoable"
    return "orders are taken back; attacks are not"


def test_saves():
    app = new_app()
    settle(app)
    g = app.g
    click_button(app, "Save")
    assert [o[0] for o in app.dialogs[0]["options"]][:3] == ["Slot 1: empty", "Slot 2: empty", "Slot 3: empty"]
    answer(app, 1)
    assert app.slot_label(2) == "Athens, Summer 431 BC, normal", app.slot_label(2)
    state = g.treasury[ATH], len(g.log), {c.id: c.owner for c in g.cities.values()}
    end_season(app)
    assert app.g.turn == 1 and app.slot_label(0) == "Athens, Winter 431 BC, normal"
    click_button(app, "Load")
    assert [o[0] for o in app.dialogs[0]["options"]] == [
        "Autosave: Athens, Winter 431 BC, normal", "Slot 2: Athens, Summer 431 BC, normal", "Cancel"]
    answer(app, 1)
    settle(app)
    g = app.g
    assert (g.turn, g.treasury[ATH], len(g.log), {c.id: c.owner for c in g.cities.values()}) == (0, *state)
    with open(pw.slot_path(3), "wb") as f:
        f.write(b"not a save")
    assert app.slot_label(3) is None
    app.load(3)
    assert app.g is g, "a damaged file must be ignored"
    return "three slots and the autosave save, list and load exactly; a damaged file is ignored"


def test_idle_forces():
    app = new_app()
    settle(app)
    g = app.g
    assert g.idle(ATH) == ["potidaea"], g.idle(ATH)  # the army already besieging Potidaea
    app.end_turn()
    assert app.dialogs and app.dialogs[0]["title"] == "Forces without orders"
    answer(app, 1)  # "Show me"
    assert app.selected == "potidaea"
    click_button(app, "Hold")
    assert not app.g.idle(ATH)
    app.end_turn()
    assert not (app.dialogs and app.dialogs[0]["title"] == "Forces without orders")
    settle(app)
    assert app.g.turn == 1
    return "idle forces are flagged, found with one click, and silenced with Hold"


def test_two_players():
    app = new_app(players=2)
    settle(app)
    g = app.g
    assert g.players == set(SIDES) and g.human == ATH and g.recording
    click_city(app, "athens")
    app.pick_all(("hop",), g.ready(ATH, g.cities["athens"]))
    click_city(app, "megara")
    answer(app, 0)
    settle(app)
    app.show_diplomacy()
    answer(app, 0)  # peace as things stand
    assert app.g.offers == [(ATH, "as_is")]
    settle(app)
    app.end_turn(sure=True)
    assert app.cover == SPA and app.g.turn == 0, (app.cover, app.g.turn)
    shot(app, "two_players_handover")
    app.begin_seat(SPA)
    assert app.g.human == SPA and app.play, "Sparta should be shown Athens' march on Megara"
    titles = []
    for _ in range(3000):
        if app.dialogs:
            titles.append(app.dialogs[0]["title"])
            answer(app, -1)  # refuse the peace, continue past everything else
        elif app.play:
            app.frame()
        else:
            break
    assert "Athens offers peace" in titles, titles
    assert not app.g.offers and app.g.at_war
    app.end_turn(sure=True)
    assert app.cover == ATH and app.g.turn == 1, "Sparta's turn closes the season"
    rng = random.Random(7)
    for _ in range(12):  # six more seasons of both players acting at random
        settle(app, lambda a, n: rng.randrange(n))
        if app.g.winner:
            break
        random_orders(app, rng)
        if not app.dialogs and not app.g.winner:
            app.end_turn(sure=True)
    return "turns pass between two players, with a hand-over screen, a replay and peace offers"


def test_scenarios():
    seen = []
    for start, side in (("415", ATH), ("413", SPA)):
        app = new_app(side, start=start)
        g = app.g
        assert g.year == int(start) and app.dialogs[0]["title"].startswith(f"{start} BC"), app.dialogs[0]["title"]
        titles = [d["title"] for d in app.dialogs]
        assert ("The Sicilian expedition" in titles) == (start == "415"), titles
        assert ("Decelea" in titles) == (start == "413"), titles
        shot(app, f"scenario_{start}")
        rng = random.Random(int(start))
        for _ in range(5):
            settle(app, lambda a, n: rng.randrange(n))
            if app.g.winner:
                break
            random_orders(app, rng)
            if not app.dialogs:
                end_season(app, lambda a, n: rng.randrange(n))
        seen.append(f"{start} BC reaches {app.g.date}")
    return "later starts open correctly: " + ", ".join(seen)


def test_new_decisions():
    ids = {e.id for e in events.EVENTS}
    assert {"mytilene_debate", "plataea_fate", "arginusae", "aegospotami"} <= ids
    app = new_app(SPA)
    settle(app)
    g = app.g
    g.cities["plataea"].owner = SPA  # Plataea falls: the Spartan player must decide its fate
    app.queue_events()
    assert app.dialogs[0]["title"] == "The fate of Plataea" and len(app.dialogs[0]["options"]) == 2
    answer(app, 0)
    settle(app)
    assert g.cities["plataea"].walls == 0 and "plataea_fate" in g.fired
    app.queue_events()
    assert not app.dialogs, "a decision is only asked once"
    return "the new decisions appear when their conditions arise, once"


def test_summary():
    app = new_app()
    settle(app)
    rng = random.Random(3)
    for _ in range(6):
        end_season(app, lambda a, n: rng.randrange(n))
    g = app.g
    assert len(g.history) == g.turn + 1
    g.winner, g.win_reason = SPA, "Athens has fallen. Sparta is master of Greece."
    app.game_over()
    assert app.dialogs[-1].get("summary") and app.dialogs[-1]["title"] == "Defeat"
    while not app.dialogs[0].get("summary"):
        answer(app, 0)
    assert "404 BC" in app.war_verdict()
    shot(app, "summary")
    assert [o[0] for o in app.dialogs[0]["options"]] == ["A new war", "Replay the war", "Look over the map"]
    assert len(dialog_buttons(app)) == 3
    answer(app, 2)  # look over the map; the summary can be called back from there
    assert not app.dialogs
    click_button(app, "The war is over")
    assert app.dialogs[0].get("summary")
    answer(app, 0)  # a new war
    assert app.g is None
    return "the war ends with a summary: charts, the tally and the comparison with history"


def test_replay():
    app = new_app()
    settle(app)
    rng = random.Random(4)
    for _ in range(8):
        end_season(app, lambda a, n: rng.randrange(n))
    g = app.g
    for h in g.history[3:]:  # a city that is certain to change hands: Megara to Athens, and back at the end
        h["owners"]["megara"] = ATH
    g.winner, g.win_reason = ATH, "Sparta has lost the will to fight and sues for peace."
    app.game_over()
    while not app.dialogs[0].get("summary"):
        answer(app, 0)
    summary = app.dialogs[0]
    last = watch_replay(app)
    frames = app.rewind["frames"]
    assert frames[0][0] == "At the outset" and frames[1][0] == "Summer 431 BC" and frames[-1][0] == g.date
    changed = {i: [(c.id, old, new) for c, old, new in app.rewind_changes(i)] for i in range(last + 1)}
    assert ("megara", SPA, ATH) in changed[3] and ("megara", ATH, SPA) in changed[last] and not changed[0]
    app.click(app.scr(app.pos["athens"]), 1)
    assert app.selected is None, "the map is only for watching during the replay"
    for key in (pygame.K_LEFT, pygame.K_LEFT):
        app.handle(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0))
    assert app.rewind["i"] == last - 2 and app.rewind["paused"]
    app.step_rewind(3 - app.rewind["i"])
    shot(app, "replay")
    app.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0))
    assert not app.rewind["paused"]
    click_button(app, "Back to the summary")
    assert app.rewind is None and app.dialogs[0] is summary
    return f"the whole war replays on the map, season by season ({last} seasons), and returns to the summary"


def test_history_notes():
    app = new_app()
    settle(app)
    g = app.g
    people = list(g.commanders) + [leader["name"] for leader in events.LEADERS]
    missing = [key for key in list(g.cities) + ["sardis"] if key not in notes.CITIES]
    missing += [name for name in people if name not in notes.PEOPLE]
    assert not missing, f"no history written for {missing}"
    assert all(150 < len(text) < 520 for text in list(notes.CITIES.values()) + list(notes.PEOPLE.values()))
    click_city(app, "amphipolis")
    click_button(app, "History")
    assert app.dialogs[0]["title"] == "Amphipolis in history" and "Brasidas" in app.dialogs[0]["text"]
    shot(app, "history_note")
    answer(app)
    app.select("sardis")
    click_button(app, "History")
    assert app.dialogs[0]["title"] == "Sardis in history"
    answer(app)
    app.select(None)
    click_button(app, "Phormio")  # his name in the overview
    assert app.dialogs[0]["title"] == "Phormio in history" and "Naupactus" in app.dialogs[0]["text"]
    answer(app)
    click_city(app, "sparta")  # fog is on: an enemy commander behind it is not listed, so cannot be clicked
    assert not app.g.sees(ATH, app.g.cities["sparta"])
    app.options["fog"] = app.g.fog = False
    click_button(app, "Archidamus")
    assert app.dialogs[0]["title"] == "Archidamus in history"
    return f"{len(notes.CITIES)} places and {len(notes.PEOPLE)} men have a history, a click away"


def test_advisor():
    app = new_app()
    settle(app)
    before = pickle.dumps(app.g)
    order, args = ai.advise(app.g, ATH)
    app.show_advice()
    assert pickle.dumps(app.g) == before, "asking for advice must not change the war"
    assert order == "move" and app.g.cities[args[1]].name in app.dialogs[0]["text"]
    shot(app, "advisor")
    answer(app, 1)  # "Thank you": nothing happens
    assert app.selected is None and pickle.dumps(app.g) == before
    given = []
    for _ in range(80):  # do everything it says, through the ordinary controls, until it has no more to say
        if app.g.winner or ai.advise(app.g, ATH) is None:
            break
        given.append(follow_advice(app))
    assert ai.advise(app.g, ATH) is None and len(given) > 5, given
    app.show_advice()
    assert "nothing more" in app.dialogs[0]["text"]
    answer(app)
    end_season(app)
    assert app.g.turn == 1
    return f"the advisor names an order and shows where to give it ({len(given)} orders followed in one season)"


def test_window():
    app = new_app()
    settle(app)
    for key in (pygame.K_f, pygame.K_F11):  # with no real window there is nothing to switch, and no harm done
        app.handle(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0))
        app.draw()
    assert pw.app_icon(64).get_size() == (64, 64)
    mark, art = pw.logo_mark(150), pw.logo(150)
    assert mark.get_size() == (150, 150) and art.get_height() == 150 and mark.get_width() < art.get_width() < pw.W
    if SHOTS:
        pygame.image.save(pw.logo(200, backdrop=True), os.path.join(SHOTS, "logo.png"))
    assert all(pw.emblem(side, 36).get_size() == (36, 36) for side in SIDES)
    assert os.path.dirname(pw.slot_path(1)) == os.path.dirname(pw.SAVE)
    kept = {key: os.environ.get(key) for key in ("HOME", "USERPROFILE", "APPDATA")}
    home = tempfile.mkdtemp(prefix="pelop-home-")
    os.environ.update(HOME=home, USERPROFILE=home, APPDATA=home)
    sys.frozen = True  # as a packaged app, saves must go to the user's own folder, not inside the app
    try:
        folder = pw.data_dir()
    finally:
        del sys.frozen
        for key, value in kept.items():
            os.environ.pop(key) if value is None else os.environ.update({key: value})
    assert os.path.isdir(folder) and folder.startswith(home) and folder.endswith("Peloponnesian War"), folder
    return "the full-screen key, the icon, the logo, the emblems and the packaged app's save folder work"


def random_orders(app, rng):
    """A careless player: selects cities, sends forces wherever they may go, presses panel buttons."""
    for cid in rng.sample(list(app.g.cities), 6):
        if app.dialogs or app.g.winner or app.cover:
            return
        app.click((500, 300), 3)  # a right-click clears any half-given order
        spot = app.scr(app.pos[cid])
        app.draw()
        if (not pw.MAP_RECT.collidepoint(spot) or any(b[0].collidepoint(spot) for b in app.buttons)
                or app.city_at(spot) != cid):
            continue  # scrolled out of view, or under a button or a neighbour
        app.click(spot, 1)
        assert app.selected == cid
        me = app.g.human
        ready = app.g.ready(me, app.g.cities[cid])
        if any(ready.values()) and rng.random() < 0.6:
            kind = rng.choice(["army", "fleet", "both"])
            if kind != "fleet":
                app.pick_all(LAND_UNITS, ready)
            if kind != "army":
                app.pick_all(("tri",), ready)
            app.draw()
            if app.dests and rng.random() < 0.7:
                calm = [d for d, hostile in app.dests.items() if not hostile]
                rash = [d for d, hostile in app.dests.items() if hostile]
                target = rng.choice(rash if rash and rng.random() < 0.35 else calm or rash)
                MOUSE[0] = app.scr(app.pos[target])
                app.draw()  # the hover tooltip, with its forecast
                app.click(MOUSE[0], 1)
                MOUSE[0] = (5, 5)
        app.draw()
        panel = [b for b in app.buttons if not b[2] and b[0].x >= pw.PANEL_X and b[0].y < pw.H - 60]
        if panel and rng.random() < 0.5 and not app.dialogs:
            app.click(rng.choice(panel)[0].center, 1)
        settle(app, lambda a, n: n - 1 if a.dialogs[0]["title"] == "Load a saved war" else rng.randrange(n))
    if rng.random() < 0.25 and not app.dialogs and not app.g.winner and not app.cover and ai.advise(app.g, app.g.human):
        follow_advice(app, lambda a, n: n - 1 if a.dialogs[0]["title"] == "Load a saved war" else rng.randrange(n))


def test_whole_wars():
    """Complete wars played by the careless player on each side, through every screen that comes up."""
    results = []
    for side, seed in ((ATH, 1), (SPA, 2), (ATH, 3), (SPA, 4)):
        rng = random.Random(seed)
        app = pw.App(SCREEN, Spy())
        app.options.update(difficulty=rng.choice(["easy", "normal", "hard"]), fog=rng.random() < 0.7,
                           guide=rng.random() < 0.5)
        app.new_game(side)
        app.g.rng.seed(seed)

        def choose(a, n):
            return n - 1 if a.dialogs[0]["title"] == "Load a saved war" else rng.randrange(n)
        for season in range(200):
            settle(app, choose)
            if app.g is None or app.g.winner:
                break
            random_orders(app, rng)
            if app.g.winner or app.dialogs:
                continue
            if rng.random() < 0.3:
                app.step_zoom(rng.choice((-1, 1)), (rng.randrange(900), rng.randrange(60, 700)))
            if rng.random() < 0.2:
                app.next_idle()
            if rng.random() < 0.15:
                app.show_council()
                settle(app, choose)
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
            app.frame()
        assert app.g and app.g.winner, "the war never ended"
        assert app.dialogs and app.dialogs[0].get("summary"), "no summary at the end"
        if side == SPA and seed == 2:
            shot(app, "summary_real_war")
        watch_replay(app)
        if side == SPA and seed == 2:
            shot(app, "replay_real_war")
        app.end_rewind()
        assert app.dialogs[0].get("summary")
        results.append(f"{side}: {app.g.winner} wins in {app.g.year} BC")
    return "four whole wars played through the interface (" + "; ".join(results) + ")"


def test_entry_point():
    """The real main(): it must open, draw frames and quit cleanly."""
    frames, real = [0], pw.App.frame

    def counted(self):
        frames[0] += 1
        if frames[0] == 6:
            pygame.event.post(pygame.event.Event(pygame.QUIT))
        real(self)
    pw.App.frame = counted
    try:
        pw.main()
    except SystemExit:
        pass
    finally:
        pw.App.frame = real
        pygame.init()
        pygame.display.set_mode((pw.W, pw.H))
    assert frames[0] >= 6
    return "the game starts and quits cleanly"


if __name__ == "__main__":
    tests = [test_sound, test_options, test_undo, test_saves, test_idle_forces, test_two_players,
             test_private_chronicle, test_scenarios, test_late_start, test_new_decisions, test_lessons, test_summary,
             test_replay, test_history_notes, test_advisor, test_window, test_whole_wars, test_entry_point]
    for test in tests:
        print(f"ok  {test.__name__[5:]:17s} {test()}")
    print(f"{len(tests)} interface tests passed")
