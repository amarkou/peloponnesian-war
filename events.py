"""The history of the war: its great commanders and the turning points each side must answer.

Each event fires once, in its historical season, if its condition still holds in this telling of the war.
An event with a `side` is a decision for that side (the AI uses `ai` to choose); the rest simply happen.
"""
from world import ALL_UNITS, ATH, LAND_UNITS, NEU, SIDES, SPA, UNITS


def T(year, summer=True):
    """Turn number of a season: T(431) is the first summer, T(431, False) the winter after it."""
    return (431 - year) * 2 + (0 if summer else 1)


LEADERS = [
    dict(name="Pericles", side=ATH, start=0, end=T(429, False), kind="steadfast", mult=1,
         note="Athens bears the ravaging of Attica: half the morale loss"),
]

# Commanders serve with a particular army or fleet: name -> (side, arm, bonus, from, until, first post).
# A start of None means an event brings him. He leaves command (dies, is recalled) at `until`.
COMMANDERS = {
    "Phormio": (ATH, "sea", 0.20, 0, T(428), "naupactus"),
    "Nicias": (ATH, "land", 0.10, T(427), T(412), "athens"),
    "Demosthenes": (ATH, "land", 0.15, T(426), T(412), "athens"),
    "Cleon": (ATH, "land", 0.05, T(425), T(421), "athens"),
    "Alcibiades": (ATH, "both", 0.20, T(420), T(406), "athens"),
    "Thrasybulus": (ATH, "sea", 0.15, T(411), 99, "samos"),
    "Conon": (ATH, "sea", 0.10, T(407), 99, "athens"),
    "Archidamus": (SPA, "land", 0.10, 0, T(427), "sparta"),
    "Agis": (SPA, "land", 0.10, T(427), 99, "sparta"),
    "Brasidas": (SPA, "land", 0.25, None, T(421), "sparta"),
    "Gylippus": (SPA, "land", 0.20, None, T(411), "syracuse"),
    "Mindarus": (SPA, "sea", 0.10, T(411), T(409), "gythium"),
    "Lysander": (SPA, "sea", 0.25, T(407), 99, "gythium"),
}
ARM = {"land": "army", "sea": "fleet", "both": "army and fleet"}

# who speaks for each party at home, by the year his voice carries: (from turn, name)
PARTY_LEADERS = {
    (ATH, "war"): [(0, "Pericles"), (T(429, False), "Cleon"), (T(421), "Alcibiades"), (T(414), "Cleophon")],
    (ATH, "peace"): [(0, "Nicias"), (T(412), "Theramenes")],
    (SPA, "war"): [(0, "Sthenelaidas"), (T(426), "Brasidas"), (T(421), "Agis"), (T(407), "Lysander")],
    (SPA, "peace"): [(0, "Archidamus"), (T(426), "Pleistoanax"), (T(407), "Pausanias")],
}
COUNCIL = {ATH: "assembly", SPA: "ephors"}


def party_leader(g, side):
    return [name for start, name in PARTY_LEADERS[side, g.party[side]] if start <= g.turn][-1]


def leaders(g, side):
    return [l for l in LEADERS if l["side"] == side and l["start"] <= g.turn < l["end"]
            and ("flag" not in l or l["flag"] in g.flags)]


def has_leader(g, side, kind):
    return any(l["kind"] == kind for l in leaders(g, side))


class Event:
    def __init__(self, eid, turn, title, text, options, cond=None, side=None, ai=None):
        self.id, self.turn, self.title, self._text = eid, turn, title, text
        self.options, self.cond, self.side, self.ai = options, cond, side, ai

    def text(self, g):
        return self._text(g) if callable(self._text) else self._text


def _owns(side, *cids):
    return lambda g: all(g.cities[c].owner == side for c in cids)


def _ships(g, side):
    return g.totals(side)["tri"]


def _subjects(g, side):
    return [c for c in g.cities.values() if c.owner == side and not c.capital]


def _lose(g, units, frac, keys):
    lost = g._casualties(units, frac, keys)
    return ", ".join(f"{n} {UNITS[u]['name'].lower()}" for u, n in lost.items()) or "few men"


# ---- 431: the war opens -------------------------------------------------------------------

ADVICE = {
    ATH: "You lead Athens: mistress of the sea, rich in tribute, outmatched on land. Hold the empire "
         "together, keep the grain ships coming through the Hellespont, and strike where only a fleet can reach.",
    SPA: "You lead Sparta: the finest infantry in Greece, but little silver and few ships. Ravage Attica, "
         "raise Athens' subjects in revolt, and find a way to beat her at sea.",
    None: "",
}


def war_text(g):
    return ("A Theban column slips into Plataea by night, and the Thirty Years' Peace is dead. King "
            "Archidamus musters the Peloponnesian levy at the Isthmus; Pericles brings the people of Attica "
            "inside the Long Walls and trusts to the fleet. At Potidaea an Athenian army is already "
            "besieging the rebel city.\n\n" + ADVICE[g.human])


# ---- 430-428: plague, the death of Pericles, Lesbos ---------------------------------------

def plague(g):
    crowded = "attica_ravaged" in g.flags
    c = g.cities["athens"]
    lost = _lose(g, c.units[ATH], 0.3 if crowded else 0.18, LAND_UNITS)
    _lose(g, c.units[ATH], 0.12, ("tri",))
    g._shift_morale(ATH, -10 if crowded else -6)
    where = "the city crowded with refugees from the countryside" if crowded else "the city"
    return f"Plague comes up from Piraeus into {where}. Athens loses {lost}, and the dead lie unburied in the temples."


def pericles_dies(g):
    g._shift_morale(ATH, -4)
    return "Pericles, worn down by the plague, is dead. No one of his stature remains to restrain the assembly."


def mytilene(g):
    c = g.cities["mytilene"]
    if c.land(ATH) >= 2:
        c.loyalty = max(0, c.loyalty - 15)
        return "The oligarchs of Mytilene plot to take Lesbos over to Sparta, but the Athenian garrison learns of it in time."
    g.revolt(c, militia=2)
    g.flags.add("mytilene_revolted")
    return "Mytilene and most of Lesbos revolt, appealing to the Peloponnesians at the Olympic festival."


def punish_mytilene(g):
    c = g.cities["mytilene"]
    c.income, c.loyalty = max(15, c.income - 15), 75
    for s in _subjects(g, ATH):
        if s is not c:
            s.loyalty = min(100, s.loyalty + 6)
    g._shift_morale(ATH, -1)
    g._shift_morale(SPA, 2)
    return ("Cleon carries the vote: the men of Mytilene are put to death and the land given to Athenian "
            "settlers. The city is half the prize it was, the other subjects are cowed - and Greece is appalled.")


def spare_mytilene(g):
    c = g.cities["mytilene"]
    c.loyalty = max(c.loyalty, 55)
    g._shift_morale(ATH, 2)
    return ("Diodotus carries the vote, and a second trireme overhauls the first with the reprieve. Only the "
            "ringleaders die. Mytilene's walls come down and her fleet is taken, but her people live.")


def raze_plataea(g):
    c, thebes = g.cities["plataea"], g.cities["thebes"]
    c.walls = 0
    c.supply = c.max_supply
    if thebes.owner == SPA:
        thebes.loyalty = min(100, thebes.loyalty + 10)
    g._shift_morale(ATH, -3)
    return ("Each prisoner is asked one question - what service have you done Sparta in this war? - and led "
            "away to die. The town is razed to please Thebes, and Athens grieves for her oldest ally.")


def spare_plataea(g):
    thebes = g.cities["thebes"]
    if thebes.owner == SPA:
        thebes.loyalty = max(0, thebes.loyalty - 15)
    g._shift_morale(SPA, 1)
    return "Sparta lets the garrison go. Greece thinks the better of her; Thebes, cheated of her revenge, does not."


def _arginusae_won(g):
    return any(b["kind"] == "sea" and b["turn"] >= T(406) and ATH in b["sides"]
               and b["won"] == (b["sides"][0] == ATH) and sum(b["lost"][b["sides"].index(ATH)].values())
               for b in g.battles)


def condemn_generals(g):
    g.flags.add("arginusae")
    gone = [n for n, c in g.commanders.items() if c["side"] == ATH and c["status"] == "active"
            and c["arm"] in ("sea", "both")]
    for name in gone:
        g.commanders[name].update(status="gone", where=None)
    g._shift_morale(ATH, 1)
    who = f" {' and '.join(gone)} will command no more." if gone else ""
    return ("The generals are tried together, against the law, and put to death. The people have their "
            f"victims - and no admirals worth the name: the fleet fights 8% worse from now on.{who}")


def uphold_law(g):
    g._shift_morale(ATH, -4)
    return ("Socrates, presiding that day, refuses to put an illegal motion to the vote. The generals are "
            "saved for separate trials, and the bereaved do not forgive it.")


def _aegospotami_odds(g):
    return min(0.8, 0.3 + 0.5 * g.totals(SPA)["tri"] / max(1, g.totals(ATH)["tri"]))


def _aegospotami_prey(g):
    """The Athenian fleet Lysander could catch ashore: the one guarding the grain route, else any away from home."""
    fleets = [c for c in g.cities.values() if c.units[ATH]["tri"] and c.id != "athens"]
    near = [c for c in fleets if c.id in ("sestos", "byzantium", "lemnos")]
    return max(near or fleets, key=lambda c: c.units[ATH]["tri"], default=None)


def strike_aegospotami(g):
    prey = _aegospotami_prey(g)
    if g.rng.random() < _aegospotami_odds(g):
        lost = -(-prey.units[ATH]["tri"] * 7 // 10)
        prey.units[ATH]["tri"] -= lost
        g._shift_morale(ATH, -10)
        g._shift_morale(SPA, 5)
        return (f"For four days the Athenians at {prey.name} offer battle and are refused. On the fifth, as "
                f"their crews scatter to forage, Lysander strikes: {lost} squadrons are taken on the beach "
                f"almost without a blow.")
    home = max((c for c in g.cities.values() if c.units[SPA]["tri"]), key=lambda c: c.units[SPA]["tri"])
    home.units[SPA]["tri"] = max(0, home.units[SPA]["tri"] - 2)
    g._shift_morale(SPA, -3)
    return (f"The Athenians at {prey.name} are not caught napping. Lysander's dash costs him 2 squadrons "
            f"and gains him nothing.")


# ---- 425-424: Pylos and Brasidas ----------------------------------------------------------

def pylos_fortify(g):
    g.treasury[ATH] -= 150
    c = g.cities["pylos"]
    if c.land(SPA) > 2:
        g._shift_morale(ATH, -2)
        return "The landing is beaten off: Pylos was too strongly held."
    g._capture(ATH, c, "is seized and fortified by")
    g._add(ATH, c, dict(hop=2, pel=1), spent=False)
    c.walls, c.loyalty = max(c.walls, 1), 80
    c.supply = c.max_supply
    g._shift_morale(SPA, -4)
    return ("Demosthenes walls off the headland with the help of Messenian exiles. Spartans cut off on the "
            "island of Sphacteria surrender - a thing unheard of - and helots begin to desert to Pylos.")


def brasidas_march(g):
    g.treasury[SPA] -= 120
    army = dict(hop=3, pel=1, cav=0, tri=0)
    amph, pot = g.cities["amphipolis"], g.cities["potidaea"]
    if amph.owner == ATH:
        amph.loyalty = max(0, amph.loyalty - 30)
    if pot.owner == SPA:
        g._add(SPA, pot, army, spent=False)
        g.appoint("Brasidas", "potidaea")
        return ("Brasidas reaches Potidaea with 3 hoplites and 1 peltasts. His fair words and fair dealing "
                "shake the loyalty of Amphipolis.")
    if amph.owner == ATH and not amph.land(SPA):
        g._add(SPA, amph, army, spent=False)  # he arrives through Thessaly and Macedon, far from any base
        g.appoint("Brasidas", "amphipolis")
        g._engage(SPA, amph)
        return ("Brasidas crosses Thessaly by forced marches and appears before Amphipolis on a snowy night "
                "with 3 hoplites and 1 peltasts.")
    g._add(SPA, g.cities["sparta"], army, spent=False)
    g.appoint("Brasidas", "sparta")
    return "With no way through to Thrace, Brasidas' 3 hoplites and 1 peltasts muster at Sparta instead."


# ---- 421-416: the hollow peace ------------------------------------------------------------

def _wants_peace(g, side):
    return g.morale[side] < 70 or g.rng.random() < 0.4


def swear_peace(g):
    if all(_wants_peace(g, s) for s in SIDES if s != g.human):
        g.begin_truce(T(414) - g.turn)
        return ("The Peace of Nicias is sworn. The armies go home; envoys and intrigue take their place. "
                "It will hold until 414 BC unless one side breaks it.")
    return "The other side rejects the terms. The war goes on."


def argive_alliance(g):
    g.treasury[ATH] -= 150
    g.join(g.cities["argos"], ATH)
    for cid in ("mantinea", "elis"):
        if g.cities[cid].owner == SPA:
            g.cities[cid].loyalty = max(0, g.cities[cid].loyalty - 25)
    return "Argos joins Athens. Mantinea and Elis waver in their loyalty to Sparta."


def take_melos(g):
    c = g.cities["melos"]
    for u in ALL_UNITS:
        c.units[NEU][u] = 0
    c.owner, c.loyalty = ATH, 30
    c.units[ATH]["hop"] += 1
    g._shift_morale(ATH, 2)
    g._shift_morale(SPA, 3)
    for s in _subjects(g, ATH):
        s.loyalty = max(0, s.loyalty - 4)
    return "Melos is starved out. The men are put to death, the women and children sold. All Greece takes note."


# ---- 415-413: Sicily ----------------------------------------------------------------------

def vote_expedition(g):
    """The armada sails to Catana. Taking Syracuse from there is fought out on the map."""
    g.treasury[ATH] -= 200
    g.flags.add("sicily_voted")
    base, home = g.cities["catana"], g.cities["athens"].units[ATH]
    for ally in (base, g.cities["segesta"]):  # the cities that begged for help open their gates
        if ally.owner == NEU and not ally.land(SPA):
            g.join(ally, ATH)
    hop, tri = min(5, home["hop"] - 3), min(5, home["tri"] - 2)
    home["hop"] -= hop
    home["tri"] -= tri
    g._add(ATH, base, dict(hop=hop, tri=tri), spent=False)
    for name in ("Alcibiades", "Nicias"):  # the generals the assembly chose
        if g.commanders[name]["status"] == "active" and g.commanders[name]["where"] == "athens":
            g.commanders[name]["where"] = base.id
    g._shift_morale(ATH, 4)
    return (f"The greatest armada a Greek city has ever launched leaves Piraeus. {hop} hoplites and {tri} "
            f"triremes land at Catana, a day's march from Syracuse; Catana and Segesta join Athens. The assembly "
            f"expects Syracuse to fall before the end of 413 BC.")


def send_gylippus(g):
    g.treasury[SPA] -= 80
    syr = g.cities["syracuse"]
    if not g.at_war:
        g.truce_until = None
        g.say("With Spartans and Athenians fighting in Sicily, the peace is a dead letter.", "event")
    g.join(syr, SPA)
    g._add(SPA, syr, dict(hop=2), spent=False)
    g.appoint("Gylippus", "syracuse")
    syr.loyalty = 85
    for cid in ("himera", "selinus", "gela"):  # the Dorian cities he raised on his march from Himera
        if g.cities[cid].owner == NEU:
            g.cities[cid].favor[SPA] = min(95, g.cities[cid].favor[SPA] + 30)
    return ("Gylippus lands at Himera, raises the Dorian cities of the island, and marches into Syracuse "
            "with two thousand men. Syracuse throws in her lot with Sparta: her hoplites, her horsemen and "
            "her ships are now in the war, and Himera, Selinus and Gela lean the same way.")


def sicily_verdict(g):
    if g.cities["syracuse"].owner == ATH:
        g.treasury[ATH] += 200
        g._shift_morale(ATH, 10)
        g._shift_morale(SPA, -6)
        return ("Syracuse is Athenian. The spoils of the richest city in the West are carried up to the "
                "Acropolis (+200 talents), and the Peloponnese trembles.")
    g.flags.add("sicily_disaster")
    g._shift_morale(ATH, -12)
    g._shift_morale(SPA, 6)
    for c in _subjects(g, ATH):
        c.loyalty = max(0, c.loyalty - 10)
    return ("Two years, a fortune in silver, and Syracuse still stands. The great expedition has failed, and "
            "with it the legend of Athenian power at sea (her fleet's edge in battle is blunted). "
            "Her subjects take note.")


# ---- 413-407: the Ionian war --------------------------------------------------------------

def fortify_decelea(g):
    g.treasury[SPA] -= 120
    g.flags.add("decelea")
    return ("King Agis fortifies Decelea, in sight of the city. Athens must now live entirely from the sea: "
            "the silver mines of Laurion close for good, twenty thousand slaves desert, and Spartan armies "
            "before Athens no longer suffer in winter.")


def persian_gold(g):
    g.persia[SPA] = max(g.persia[SPA], 75)
    g.persia[ATH] = max(0, g.persia[ATH] - 10)
    g._shift_morale(SPA, -3)
    return ("Sparta signs. Persian silver now pays her rowers: 120 talents a season and triremes at 30% less, "
            "for as long as she keeps the satrap's goodwill above 70. Athens may yet outbid her at Sardis.")


def refuse_persia(g):
    g._shift_morale(SPA, 3)
    return "Sparta will not sell Greeks to the Great King. Her allies take heart; her treasury does not."


def ionia_stirs(g):
    for cid in ("chios", "miletus", "rhodes", "mytilene"):
        if g.cities[cid].owner == ATH:
            g.cities[cid].loyalty = max(0, g.cities[cid].loyalty - 25)
    return "With Athens crippled in Sicily, Chios leads the cities of Ionia toward revolt."


def recall_alcibiades(g):
    g.commanders["Alcibiades"].update(status="exiled", where=None)
    g._shift_morale(ATH, -2)
    return ("Accused of mocking the Mysteries, Alcibiades is recalled from Sicily to stand trial. He slips his "
            "escort and crosses to Sparta, where his advice will cost Athens dear.")


def alcibiades_returns(g):
    if g.commanders["Alcibiades"]["status"] != "dead":
        g.appoint("Alcibiades", "samos")
    return "The fleet at Samos recalls Alcibiades. Under him the Athenians at sea are once more men to fear."


def coup(g):
    g.treasury[ATH] = max(0, g.treasury[ATH] - 150)
    g.party[ATH], g.party_turn[ATH] = "peace", g.turn
    g._shift_morale(ATH, -4)
    return ("Oligarchs overthrow the democracy at Athens and rule as the Four Hundred. The fleet at Samos "
            "refuses to obey them.")


def lysander(g):
    if g.persian_tier(SPA):
        g.treasury[SPA] += 200
        g.persia[SPA] = min(100, g.persia[SPA] + 15)
        return ("Lysander takes command of the Peloponnesian fleet and wins the friendship - and the purse - "
                "of the Persian prince Cyrus (+200 talents).")
    return "Lysander takes command of the Peloponnesian fleet."


def corcyra_back(g):
    g.treasury[ATH] -= 60
    c = g.cities["corcyra"]
    c.loyalty = max(c.loyalty, 80)
    return ("An Athenian squadron anchors off the town. Sure of their backing, the democrats hunt the "
            "oligarchs through the streets for seven days. Corcyra stays Athenian.")


def corcyra_alone(g):
    c = g.cities["corcyra"]
    if g.rng.random() < 0.5:
        c.loyalty = max(0, c.loyalty - 35)
        return ("With no help from Athens the oligarchs seize the harbour and hold the high ground. Corcyra "
                "is close to changing sides.")
    c.loyalty = min(100, c.loyalty + 10)
    return "The democrats win the street fighting without help, and remember that Athens did not come."


def _say(text):
    return lambda g: text


def _can_pay(side, cost):
    return lambda g: 0 if g.treasury[side] >= cost + 250 else 1


EVENTS = [
    Event("war", T(431), "431 BC: the war begins", war_text, [("To arms", _say("The war has begun."))]),
    Event("plague", T(430), "The plague at Athens",
          "A sickness never seen before has reached Greece.",
          [("Continue", plague)], cond=_owns(ATH, "athens")),
    Event("pericles", T(429, False), "The death of Pericles", "", [("Continue", pericles_dies)],
          cond=_owns(ATH, "athens")),
    Event("mytilene", T(428), "Revolt on Lesbos", "", [("Continue", mytilene)],
          cond=lambda g: g.cities["mytilene"].owner == ATH and g.at_war),
    Event("corcyra", T(427), "Civil war in Corcyra",
          "Oligarchs ransomed home from Corinth cut down the leaders of the democracy in the council chamber. "
          "Both factions arm their slaves and send for help: the people to Athens, the few to the "
          "Peloponnesians. It is the first of many cities the war will tear in two.",
          [("Send a squadron to back the democrats (60 talents)", corcyra_back),
           ("Let Corcyra settle her own quarrel", corcyra_alone)],
          cond=lambda g: g.cities["corcyra"].owner == ATH and g.treasury[ATH] >= 60 and g.at_war,
          side=ATH, ai=_can_pay(ATH, 60)),
    Event("mytilene_debate", None, "The Mytilenean debate",
          "Mytilene is in Athenian hands again. In the assembly Cleon demands that every man in the city die, "
          "as a lesson no subject will forget. Diodotus answers that terror only teaches rebels to fight to "
          "the end: punish the guilty, and leave the rest a reason to surrender next time.",
          [("Follow Cleon: make an example of Mytilene", punish_mytilene),
           ("Follow Diodotus: punish only the guilty", spare_mytilene)],
          cond=lambda g: "mytilene_revolted" in g.flags and g.cities["mytilene"].owner == ATH,
          side=ATH, ai=lambda g: 0 if g.rng.random() < 0.4 else 1),
    Event("plataea_fate", None, "The fate of Plataea",
          "Plataea has fallen at last. Her defenders ask to be judged as prisoners of war; the Thebans, "
          "who have hated the town for a hundred years, want every one of them dead and the walls levelled.",
          [("Give Thebes what she asks", raze_plataea), ("Spare the garrison", spare_plataea)],
          cond=lambda g: g.cities["plataea"].owner == SPA and g.cities["plataea"].home == ATH,
          side=SPA, ai=lambda g: 0),
    Event("pylos", T(425), "Demosthenes at Pylos",
          "A storm drives an Athenian squadron into the bay of Pylos, on the coast of Messenia. The general "
          "Demosthenes sees his chance: a fort here, in the helots' own country, would be a knife at Sparta's back.",
          [("Fortify Pylos (150 talents)", pylos_fortify), ("Sail on", _say("The fleet sails on."))],
          cond=lambda g: g.cities["pylos"].owner == SPA and g.at_war and _ships(g, ATH) >= 4
          and g.treasury[ATH] >= 150,
          side=ATH, ai=_can_pay(ATH, 150)),
    Event("brasidas", T(424), "Brasidas marches north",
          "Brasidas, the boldest officer Sparta has, offers to march an army of freed helots and volunteers "
          "the length of Greece and raise the cities of the Thracian coast against Athens.",
          [("Send Brasidas (120 talents)", brasidas_march),
           ("Keep the army at home", _say("Sparta keeps her soldiers close."))],
          cond=lambda g: g.at_war and g.treasury[SPA] >= 120, side=SPA, ai=lambda g: 0),
    Event("peace", T(421), "The Peace of Nicias",
          "Ten years of war have bled both alliances, and the men most opposed to peace are dead. Nicias of "
          "Athens and King Pleistoanax of Sparta propose a peace of fifty years.",
          [("Swear the peace", swear_peace), ("Fight on", _say("The war goes on."))],
          cond=lambda g: g.at_war, side="both", ai=lambda g: 0),
    Event("argos", T(420), "The Argive alliance",
          "Argos is free of her treaty with Sparta and dreams of leading the Peloponnese again. Young "
          "Alcibiades urges Athens to bind Argos into a league at Sparta's very door.",
          [("Ally with Argos (150 talents)", argive_alliance),
           ("Stay out of the Peloponnese", _say("Athens lets the chance pass."))],
          cond=lambda g: g.cities["argos"].owner == NEU and g.treasury[ATH] >= 150 and not g.cities["argos"].land(SPA),
          side=ATH, ai=_can_pay(ATH, 150)),
    Event("melos", T(416), "The Melian dialogue",
          "Melos, a Dorian island, has kept out of the war. An Athenian fleet now anchors offshore and its "
          "envoys put the matter plainly: submit and pay tribute, or be destroyed. The strong, they say, do "
          "what they can and the weak suffer what they must.",
          [("Take Melos", take_melos), ("Leave Melos in peace", _say("The fleet sails home. Melos keeps her neutrality."))],
          cond=lambda g: g.cities["melos"].owner == NEU and _ships(g, ATH) >= 3 and not g.cities["melos"].land(SPA),
          side=ATH, ai=lambda g: 0 if g.rng.random() < 0.7 else 1),
    Event("sicily", T(415), "The Sicilian expedition",
          "Envoys from Segesta in Sicily beg for help against Selinus and Syracuse, and promise to pay. Alcibiades "
          "dazzles the assembly with visions of the whole West conquered; old Nicias warns that Athens has "
          "enemies enough at home. Vote it, and an armada sails at once from Piraeus to Catana. Taking "
          "Syracuse from there will be up to you - and failure will be remembered.",
          [("Vote the expedition (200 talents)", vote_expedition),
           ("Heed Nicias and stay home", _say("The assembly votes to stay out of Sicily."))],
          cond=lambda g: g.cities["athens"].owner == ATH and g.cities["athens"].units[ATH]["hop"] >= 6
          and g.cities["athens"].units[ATH]["tri"] >= 5 and g.treasury[ATH] >= 200
          and g.cities["catana"].owner != SPA and not any(g.cities["catana"].units[SPA].values())
          and g.cities["syracuse"].owner != ATH,
          side=ATH, ai=lambda g: 0 if g.morale[ATH] >= 55 and g.rng.random() < 0.6 else 1),
    Event("recall", T(415, False), "The recall of Alcibiades", "", [("Continue", recall_alcibiades)],
          cond=lambda g: "sicily_voted" in g.flags and g.commanders["Alcibiades"]["status"] == "active"),
    Event("gylippus", T(414), "Gylippus",
          "Athens has carried the war to Sicily. Alcibiades, now an exile at Sparta, urges the ephors to "
          "send a Spartan officer to take command at Syracuse and bring the city into the war - peace or "
          "no peace.",
          [("Send Gylippus to Syracuse (80 talents)", send_gylippus),
           ("Sicily is no concern of ours", _say("Sparta leaves Syracuse to her fate."))],
          cond=lambda g: "sicily_voted" in g.flags and g.cities["syracuse"].owner == NEU
          and g.treasury[SPA] >= 80, side=SPA, ai=lambda g: 0),
    Event("sicily_end", T(413, False), "The verdict on Sicily", "", [("Continue", sicily_verdict)],
          cond=lambda g: "sicily_voted" in g.flags),
    Event("decelea", T(413), "Decelea",
          "King Agis proposes a permanent fort at Decelea, in the hills above Athens. No more summer raids: "
          "Attica would be occupied all year, the silver mines closed, the slaves gone over.",
          [("Fortify Decelea (120 talents)", fortify_decelea),
           ("Keep to the old ways", _say("The Peloponnesians go home for the harvest, as always."))],
          cond=lambda g: g.at_war and g.cities["athens"].owner == ATH and g.treasury[SPA] >= 120,
          side=SPA, ai=lambda g: 0),
    Event("persia", T(412), "Persian gold",
          "With Athens weakened, the Great King ends his long watch. His satrap Tissaphernes offers Persian "
          "silver to pay Spartan rowers. The price: Sparta must acknowledge the King's claim to the Greek "
          "cities of Asia. (From now on either side may win Persian subsidies with embassies to Sardis.)",
          [("Take the King's gold", persian_gold), ("Liberators do not sell Greeks", refuse_persia)],
          cond=lambda g: g.at_war, side=SPA, ai=lambda g: 0),
    Event("ionia", T(412, False), "Ionia stirs", "", [("Continue", ionia_stirs)],
          cond=lambda g: "sicily_disaster" in g.flags),
    Event("coup", T(411), "The Four Hundred", "", [("Continue", coup)],
          cond=lambda g: g.morale[ATH] < 55 and g.cities["athens"].owner == ATH),
    Event("alcibiades", T(411, False), "Alcibiades returns", "", [("Continue", alcibiades_returns)],
          cond=_owns(ATH, "athens")),
    Event("lysander", T(407), "Lysander", "", [("Continue", lysander)]),
    Event("arginusae", None, "The trial of the generals",
          "The fleet has won - but a storm came down after the battle, and the crews of the wrecked ships "
          "were left to drown. At home the families of the dead demand that the generals be tried together "
          "and at once, which the law forbids.",
          [("Give the people their trial", condemn_generals), ("Uphold the law", uphold_law)],
          cond=lambda g: g.turn >= T(406) and _arginusae_won(g), side=ATH,
          ai=lambda g: 0 if g.morale[ATH] < 55 else 1),
    Event("aegospotami", T(405), "Aegospotami",
          lambda g: ("Lysander has the fleet and the Persian silver, and he knows where the Athenians beach "
                     f"their ships: {_aegospotami_prey(g).name}. He proposes to refuse battle day after day "
                     "until they grow careless, then fall on them ashore. If it works their fleet is gone; "
                     f"if they are ready for him, he loses ships. He judges his chances at "
                     f"{_aegospotami_odds(g):.0%}."),
          [("Let Lysander strike", strike_aegospotami),
           ("Keep the fleet in being", _say("Lysander is told to wait for a better day."))],
          cond=lambda g: g.at_war and g.commanders["Lysander"]["status"] == "active"
          and g.totals(SPA)["tri"] >= 5 and _aegospotami_prey(g) is not None,
          side=SPA, ai=lambda g: 0 if _aegospotami_odds(g) >= 0.5 else 1),
]
