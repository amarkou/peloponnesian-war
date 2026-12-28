"""Later starting points. Each takes a fresh war and moves it on to roughly where history stood."""
from events import COMMANDERS, EVENTS, T
from world import ATH, CAPITAL, NEU, SIDES, SPA, no_units

SCENARIOS = {  # key: (label, what the player is choosing)
    "431": ("431 BC", "The outbreak of the war: all twenty-seven years."),
    "415": ("415 BC", "The eve of the Sicilian expedition, in the hollow Peace of Nicias. Eleven years."),
    "413": ("413 BC", "The armada lies before Syracuse and Agis is about to fortify Decelea. Nine years, and "
                      "hard for Athens: she wins by reaching 404 BC unconquered with a standing of 125."),
}
# Starts so late that Athens is judged against her real fate rather than against Sparta: the standing she must
# still hold, unconquered, when the war ends. (The computer playing both sides manages it in two wars out of five.)
TARGET = {"413": 125}
INTRO = {
    "415": ("415 BC: the hollow peace",
            "Sixteen years of war have settled nothing. Athens holds Pylos and Cythera on Sparta's own coast, "
            "has taken Melos, and counts Argos an ally; but Amphipolis is lost, Plataea is razed, and the "
            "Peace of Nicias that both cities swore is kept by neither. It runs, on paper, until 414 BC. "
            "At Athens the assembly is about to hear envoys from Sicily."),
    "413": ("413 BC: the Decelean war",
            "The peace is dead. The greatest armada Athens ever sent lies at Catana, before a Syracuse that "
            "Gylippus has brought over to Sparta; Alcibiades, condemned at home, advises the enemy. Athens "
            "has stripped herself to feed the expedition, and the assembly expects Syracuse to fall before "
            "the year is out. In the hills above the city, King Agis is looking at Decelea.\n\n"
            "The real Athens ended this war with nothing, so here she is judged against that, not against "
            "Sparta. Athens wins if 404 BC finds her unconquered with a standing of at least 125. Sparta wins "
            "by taking the city, by breaking her people's spirit, or by leaving her with less."),
}


def _hold(g, cid, side, loyalty=70, **garrison):
    """Give a city to a side with the garrison named, clearing whoever was there."""
    c = g.cities[cid]
    for s in (ATH, SPA, NEU):
        c.units[s] = no_units()
    c.owner, c.loyalty = side, loyalty
    c.units[side].update(garrison)
    c.origin = {s: None for s in SIDES}
    c.active = {s: False for s in SIDES}


def apply(g, name):
    if name == "431":
        return
    start = T(int(name))
    g.turn, g.log = start, []
    g.fired = {e.id for e in EVENTS if e.turn is not None and e.turn < start} | {"mytilene_debate", "plataea_fate"}
    # what sixteen years of war had changed by 415 BC
    _hold(g, "potidaea", ATH, 60, hop=2)
    _hold(g, "plataea", SPA, 80, hop=1)
    g.cities["plataea"].walls = 0
    _hold(g, "amphipolis", SPA, 65, hop=2, pel=1)
    _hold(g, "pylos", ATH, 80, hop=2, pel=1)
    g.cities["pylos"].walls = 1
    _hold(g, "cythera", ATH, 55, hop=1, pel=1)
    _hold(g, "melos", ATH, 30, hop=1)
    _hold(g, "argos", ATH, 70, hop=6, pel=1)
    g.cities["mytilene"].loyalty, g.cities["mytilene"].income = 50, 20
    g.cities["athens"].units[ATH].update(hop=9, pel=3, cav=1, tri=12)
    g.cities["sparta"].units[SPA].update(hop=9, pel=2, cav=1)
    g.cities["tegea"].units[SPA].update(hop=3)
    g.cities["thebes"].units[SPA].update(hop=6)
    g.treasury, g.morale, g.truce_until = {ATH: 1500, SPA: 400}, {ATH: 80.0, SPA: 70.0}, T(414)
    for who, (side, _, _, first, last, post) in COMMANDERS.items():
        c = g.commanders[who]
        if first is not None and first <= start < last:
            c.update(status="active", where=post if g.cities[post].owner == side else CAPITAL[side])
        elif who != "Gylippus":  # he waits for the Sicilian war
            c.update(status="gone", where=None)
    if name == "413":  # the expedition has sailed, the peace has collapsed
        g.flags.add("sicily_voted")
        g.truce_until = None
        _hold(g, "catana", ATH, 75, hop=7, pel=1, tri=7)
        g.cities["catana"].active[ATH] = True
        _hold(g, "segesta", ATH, 75, hop=1, pel=1)
        _hold(g, "syracuse", SPA, 85, hop=5, pel=1, cav=2, tri=3)
        for cid in ("himera", "selinus", "gela"):
            g.cities[cid].favor[SPA] = min(95, g.cities[cid].favor[SPA] + 30)
        g.cities["athens"].units[ATH].update(hop=6, pel=3, cav=1, tri=6)
        g.treasury, g.morale = {ATH: 500, SPA: 400}, {ATH: 65.0, SPA: 72.0}
        g.commanders["Alcibiades"].update(status="exiled", where=None)
        g.commanders["Nicias"]["where"] = g.commanders["Demosthenes"]["where"] = "catana"
        g.commanders["Gylippus"].update(status="active", where="syracuse")
    for c in g.cities.values():
        c.supply = c.max_supply
