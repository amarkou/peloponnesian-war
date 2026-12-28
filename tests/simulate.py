"""AI-against-AI wars with no window: a crash check, a rules check and a balance read-out.

    python tests/simulate.py              20 wars from 431 BC
    python tests/simulate.py 40 415       40 wars from the 415 BC start
"""
import collections
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import ai  # noqa: E402
from game import LAST_TURN, Game  # noqa: E402
from world import ALL_UNITS, ATH, NEU, SIDES, SPA  # noqa: E402


def check(g):
    """Things that must be true after every turn, whatever happened in it."""
    for c in g.cities.values():
        for side in (ATH, SPA, NEU):
            for u in ALL_UNITS:
                assert c.units[side][u] >= 0, (g.date, c.name, side, u, c.units[side][u])
        if c.owner in SIDES:
            assert not any(c.units[NEU].values()), (g.date, c.name, "neutral militia in an owned city")
        for side in SIDES:
            if c.owner in SIDES and c.owner != side and not g.at_war:
                assert not c.land(side), (g.date, c.name, "a siege during a truce")
            assert all(c.spent[side][u] <= c.units[side][u] for u in ALL_UNITS), (g.date, c.name, "spent > units")
    assert all(v >= 0 for v in g.treasury.values()), g.treasury
    for name, cm in g.commanders.items():
        if cm["status"] == "active" and not g.winner:  # (when a capital falls the war is over where he stands)
            here = g.cities[cm["where"]]
            assert here.owner == cm["side"] or any(here.units[cm["side"]].values()), (g.date, name, "stranded")


def play(seed, scenario="431"):
    g = Game(seed=seed, scenario=scenario)
    while not g.winner:
        for ev in g.due_events():
            g.resolve_event(ev)
        for side in SIDES:
            ai.take_turn(g, side)
            g.end_turn(side)
            check(g)
            if g.winner:
                break
        if not g.winner:
            g.start_round()
            check(g)
    return g


def main(count=20, scenario="431"):
    wins, how, ends = collections.Counter(), collections.Counter(), []
    for seed in range(count):
        g = play(seed, scenario)
        kind = "capital" if "fallen" in g.win_reason else "morale" if "will to fight" in g.win_reason else "standing"
        wins[g.winner] += 1
        how[f"{g.winner} by {kind}"] += 1
        ends.append(g.turn)
    print(f"{count} wars from {scenario} BC, no errors")
    print("  wins:", dict(wins))
    print("  how: ", dict(sorted(how.items())))
    print(f"  average length: {sum(ends) / len(ends) + 1:.0f} of {LAST_TURN + 1} seasons")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 20, sys.argv[2] if len(sys.argv) > 2 else "431")
