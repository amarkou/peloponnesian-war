"""Static data for the Peloponnesian War: sides, units, cities, routes and coastlines.

All positions are real longitude/latitude (a few crowded cities are nudged apart).
"""

ATH, SPA, NEU = "Athens", "Sparta", "Neutral"
SIDES = (ATH, SPA)
CAPITAL = {ATH: "athens", SPA: "sparta"}
LEAGUE = {ATH: "the Delian League", SPA: "the Peloponnesian League"}
PARTY = {ATH: "democrats", SPA: "oligarchs"}  # each side's friends inside every Greek city

LON0, LON1, LAT0, LAT1 = 19.2, 29.6, 34.85, 41.35  # map window

START_TREASURY = {ATH: 2000, SPA: 300}
START_MORALE = 75

LAND_UNITS = ("hop", "pel", "cav")
ALL_UNITS = LAND_UNITS + ("tri",)

# strength is per unit in open battle; moves are road hops (sea hops for triremes)
UNITS = {
    "hop": dict(name="Hoplites", cost=50, upkeep=5, str=3.0, moves=1,
                tip="Heavy infantry, the backbone of every army. Sparta's are the best in Greece."),
    "pel": dict(name="Peltasts", cost=20, upkeep=2, str=1.0, moves=1,
                tip="Cheap light troops. Weak in open battle, but worth double on city walls."),
    "cav": dict(name="Cavalry", cost=70, upkeep=6, str=3.0, moves=2,
                tip="Moves two roads a season through friendly land. Half strength in sieges."),
    "tri": dict(name="Triremes", cost=70, upkeep=15, str=3.0, moves=3,
                tip="Warships. Each squadron carries two land units. Costly to keep at sea. A quarter "
                    "cheaper with ship timber."),
}

# ---- trade and goods ----------------------------------------------------------------------
TRADE_RATE = 0.08      # each open sea lane adds this share of a port's income
GOODS = {              # what certain cities yield beyond ordinary revenue
    "byzantium": ("grain",), "amphipolis": ("timber", "silver"), "pella": ("timber",), "athens": ("silver",),
}
SILVER = {"athens": 40, "amphipolis": 20}  # talents a season from the mines (part of the city's income)
GRAIN_SOURCE, GRAIN_MARKET = "byzantium", "athens"  # Black Sea grain feeds Athens
TIMBER_GOODWILL = 60   # a neutral timber city sells to a side that has this much of its goodwill
GOODS_TIP = {
    "grain": "Grain: the Black Sea corn fleet sails from here to Athens.",
    "timber": "Timber: whoever holds this city (or its goodwill, if neutral) builds triremes a quarter cheaper.",
    "silver": "Silver: mines that pay their owner every season unless an enemy army stands in the countryside.",
}

# ---- Persia -------------------------------------------------------------------------------
SARDIS = (28.04, 38.49)     # seat of the satrap; not a city anyone can take
PERSIA_OPENS = 38           # summer 412 BC: until then the Great King only watches
PERSIAN_PAY = (0, 60, 120)  # subsidy a season at goodwill below 40, from 40, from 70

# key: (name, base cost per level, max level, tooltip)
BUILDINGS = {
    "walls": ("Walls", 120, 3, "Multiplies the garrison's strength and lets the city outlast a siege."),
    "agora": ("Agora", 100, 2, "+25% income from this city per level."),
    "barracks": ("Barracks", 80, 2, "-10% recruitment cost here per level."),
}


def other(side):
    return SPA if side == ATH else ATH


def no_units():
    return {u: 0 for u in ALL_UNITS}


# id, name, lon, lat, owner, walls, income, port, loyalty, garrison
CITIES = [
    ("athens", "Athens", 23.82, 37.96, ATH, 3, 130, True, 100, dict(hop=8, pel=3, cav=1, tri=10)),
    ("chalcis", "Chalcis", 23.70, 38.52, ATH, 1, 35, True, 70, dict(hop=1)),
    ("lemnos", "Lemnos", 25.25, 39.90, ATH, 0, 10, True, 85, dict(pel=1)),
    ("naupactus", "Naupactus", 21.83, 38.39, ATH, 1, 10, True, 85, dict(hop=1, tri=2)),
    ("corcyra", "Corcyra", 19.92, 39.62, ATH, 1, 30, True, 65, dict(hop=2, tri=4)),
    ("cephallenia", "Cephallenia", 20.50, 38.22, ATH, 0, 10, True, 65, dict(pel=1)),
    ("amphipolis", "Amphipolis", 23.85, 40.82, ATH, 1, 45, True, 60, dict(hop=1)),
    ("sestos", "Sestos", 26.40, 40.28, ATH, 1, 25, True, 70, dict(pel=1)),
    ("byzantium", "Byzantium", 28.98, 41.01, ATH, 2, 45, True, 60, dict(hop=1)),
    ("mytilene", "Mytilene", 26.55, 39.11, ATH, 1, 35, True, 45, dict(hop=1, tri=2)),
    ("chios", "Chios", 26.14, 38.37, ATH, 1, 40, True, 65, dict(hop=1, tri=2)),
    ("samos", "Samos", 26.95, 37.75, ATH, 1, 35, True, 90, dict(hop=1, tri=2)),
    ("miletus", "Miletus", 27.30, 37.50, ATH, 1, 35, True, 60, dict(hop=1)),
    ("rhodes", "Rhodes", 28.20, 36.42, ATH, 1, 35, True, 60, dict(hop=1)),
    ("naxos", "Naxos", 25.40, 37.08, ATH, 0, 20, True, 65, dict(pel=1)),
    ("sparta", "Sparta", 22.43, 37.07, SPA, 0, 30, False, 100, dict(hop=8, pel=2, cav=1)),
    ("gythium", "Gythium", 22.57, 36.74, SPA, 0, 5, True, 95, dict(pel=1, tri=1)),
    ("pylos", "Pylos", 21.70, 36.92, SPA, 0, 10, True, 50, dict(pel=1)),
    ("cythera", "Cythera", 23.00, 36.25, SPA, 1, 5, True, 70, dict(hop=1, pel=1)),
    ("corinth", "Corinth", 22.84, 37.86, SPA, 2, 55, True, 90, dict(hop=4, tri=4)),
    ("sicyon", "Sicyon", 22.26, 38.13, SPA, 1, 20, True, 80, dict(hop=1, tri=2)),
    ("megara", "Megara", 23.30, 38.02, SPA, 1, 15, False, 65, dict(hop=2)),
    ("thebes", "Thebes", 23.15, 38.48, SPA, 2, 45, False, 90, dict(hop=5, pel=1, cav=2)),
    ("delphi", "Delphi", 22.50, 38.48, SPA, 0, 15, False, 75, dict(hop=1)),
    ("elis", "Elis", 21.40, 37.88, SPA, 0, 25, True, 60, dict(hop=2, tri=1)),
    ("mantinea", "Mantinea", 22.26, 37.60, SPA, 1, 15, False, 55, dict(hop=2)),
    ("epidaurus", "Epidaurus", 23.16, 37.60, SPA, 1, 15, True, 75, dict(hop=1)),
    ("ambracia", "Ambracia", 20.98, 39.14, SPA, 1, 15, True, 80, dict(hop=1, tri=1)),
    ("leucas", "Leucas", 20.68, 38.80, SPA, 1, 10, True, 80, dict(hop=1, pel=1, tri=1)),
    ("potidaea", "Potidaea", 23.33, 40.19, SPA, 2, 20, True, 80, dict(hop=2, pel=1)),
    ("argos", "Argos", 22.70, 37.52, NEU, 2, 40, False, 70, dict(hop=6, pel=1)),
    ("larissa", "Larissa", 22.42, 39.64, NEU, 1, 40, False, 70, dict(hop=3, cav=3)),
    ("pella", "Pella", 22.52, 40.76, NEU, 1, 40, False, 70, dict(hop=3, cav=2)),
    ("melos", "Melos", 24.43, 36.72, NEU, 1, 10, True, 70, dict(hop=1, pel=1)),
    ("cydonia", "Cydonia", 24.02, 35.50, NEU, 1, 20, True, 70, dict(hop=2, pel=1)),
    # smaller places in the crowded heart of Greece (drawn small until the map is zoomed in)
    ("plataea", "Plataea", 23.27, 38.26, ATH, 2, 5, False, 95, dict(hop=1, pel=1)),
    ("aegina", "Aegina", 23.45, 37.74, ATH, 1, 5, True, 70, dict(hop=1)),
    ("eretria", "Eretria", 23.93, 38.38, ATH, 1, 5, True, 65, dict(pel=1)),
    ("ephesus", "Ephesus", 27.34, 37.95, ATH, 1, 20, True, 55, dict(hop=1)),
    ("tegea", "Tegea", 22.42, 37.42, SPA, 1, 15, False, 95, dict(hop=2)),
    # Sicily, far to the west (drawn in an inset)
    ("syracuse", "Syracuse", 15.29, 37.07, NEU, 2, 60, True, 70, dict(hop=3, pel=1, cav=2, tri=3)),
    ("catana", "Catana", 15.20, 37.75, NEU, 0, 15, True, 70, dict(hop=1, pel=1)),
    ("messana", "Messana", 15.55, 38.19, NEU, 1, 20, True, 70, dict(hop=2)),
    ("himera", "Himera", 13.82, 37.97, NEU, 0, 10, True, 70, dict(hop=1, pel=1)),
    ("segesta", "Segesta", 12.83, 37.94, NEU, 0, 10, False, 70, dict(hop=1, pel=1)),
    ("selinus", "Selinus", 12.83, 37.58, NEU, 1, 15, True, 70, dict(hop=2)),
    ("acragas", "Acragas", 13.58, 37.31, NEU, 2, 35, True, 70, dict(hop=3, cav=1)),
    ("gela", "Gela", 14.25, 37.07, NEU, 1, 20, True, 70, dict(hop=2, cav=1)),
]

# Athenian force already besieging rebel Potidaea when the war opens (432 BC)
OPENING_SIEGE = ("potidaea", ATH, dict(hop=3, tri=2), "lemnos")

# how warmly each neutral regards the two sides (100 = joins)
FAVOR = {
    "argos": {ATH: 35, SPA: 5},
    "larissa": {ATH: 40, SPA: 15},
    "pella": {ATH: 30, SPA: 30},
    "melos": {ATH: 5, SPA: 40},
    "cydonia": {ATH: 20, SPA: 20},
    "syracuse": {ATH: 0, SPA: 35},   # a Dorian city, daughter of Corinth
    "catana": {ATH: 55, SPA: 5},     # Ionian, and afraid of Syracuse
    "segesta": {ATH: 60, SPA: 0},    # Athens' ally, at war with Selinus
    "selinus": {ATH: 0, SPA: 35},    # Dorian, Syracuse's friend
    "gela": {ATH: 5, SPA: 35},
    "himera": {ATH: 10, SPA: 30},
    "messana": {ATH: 25, SPA: 25},   # holds the strait, and sells to both
    "acragas": {ATH: 15, SPA: 15},   # rich, and determined to stay out
}
ARGOS_TREATY_TURN = 20  # Argos' thirty-year peace with Sparta runs out in 421 BC

# (a, b, waypoints) - waypoints only bend the drawn line round coasts
LAND_EDGES = [
    ("athens", "megara", []), ("athens", "thebes", []), ("megara", "corinth", []),
    ("thebes", "plataea", []), ("plataea", "megara", []), ("plataea", "athens", []), ("thebes", "delphi", []),
    ("thebes", "larissa", [(22.40, 38.92)]), ("delphi", "larissa", [(22.22, 39.02)]),
    ("delphi", "naupactus", []), ("naupactus", "ambracia", [(21.38, 38.95)]),
    ("larissa", "pella", []), ("pella", "potidaea", [(23.02, 40.68)]),
    ("potidaea", "amphipolis", []),
    ("amphipolis", "sestos", [(24.9, 41.12), (26.55, 40.88), (26.88, 40.58)]),
    ("sestos", "byzantium", [(26.88, 40.58), (27.5, 41.08), (28.3, 41.17)]),
    ("corinth", "sicyon", []), ("corinth", "argos", []), ("corinth", "epidaurus", []),
    ("corinth", "mantinea", []), ("sicyon", "elis", []), ("argos", "mantinea", []),
    ("argos", "epidaurus", []), ("argos", "tegea", []), ("mantinea", "tegea", []), ("tegea", "sparta", []),
    ("eretria", "chalcis", []), ("ephesus", "miletus", []),
    ("mantinea", "elis", []), ("elis", "pylos", [(21.82, 37.4)]),
    ("sparta", "pylos", [(22.05, 37.17)]), ("sparta", "gythium", []),
    # the coast road round Sicily
    ("messana", "catana", []), ("catana", "syracuse", []), ("syracuse", "gela", []), ("gela", "acragas", []),
    ("acragas", "selinus", []), ("selinus", "segesta", []), ("segesta", "himera", []), ("himera", "messana", []),
]

SEA_EDGES = [
    ("athens", "eretria", [(24.2, 37.98)]), ("eretria", "chalcis", []), ("athens", "naxos", [(24.1, 37.52)]),
    ("athens", "melos", [(23.95, 37.4)]), ("athens", "aegina", []), ("aegina", "epidaurus", []),
    ("samos", "ephesus", []),
    ("athens", "corinth", [(23.3, 37.84)]), ("corinth", "epidaurus", [(23.22, 37.8)]),
    ("melos", "naxos", [(24.95, 36.78)]), ("melos", "cythera", []), ("melos", "cydonia", []),
    ("cythera", "cydonia", []), ("cythera", "gythium", []), ("cythera", "pylos", [(22.3, 36.28)]),
    ("pylos", "elis", [(21.2, 37.4)]), ("pylos", "cephallenia", [(20.55, 37.5)]),
    ("elis", "cephallenia", []), ("cephallenia", "naupactus", [(21.3, 38.25)]),
    ("cephallenia", "leucas", []), ("naupactus", "sicyon", []),
    ("leucas", "corcyra", []), ("leucas", "ambracia", [(20.72, 38.96)]),
    ("chalcis", "lemnos", [(24.3, 39.25)]), ("chalcis", "potidaea", [(23.62, 39.4)]),
    ("lemnos", "potidaea", [(24.05, 39.82)]), ("lemnos", "amphipolis", []),
    ("lemnos", "sestos", [(25.9, 39.97)]), ("lemnos", "mytilene", [(26.52, 39.45)]),
    ("sestos", "byzantium", [(27.6, 40.72)]),
    ("mytilene", "chios", []), ("chios", "samos", []), ("chios", "naxos", []),
    ("samos", "naxos", []), ("samos", "miletus", []),
    ("miletus", "rhodes", [(27.12, 36.85)]), ("rhodes", "cydonia", []),
    # the two ways west: down the Italian coast from Corcyra, or straight across from the Peloponnese
    ("corcyra", "messana", [(20.07, 38.19), (20.28, 37.20), (20.95, 36.75)]),
    ("pylos", "syracuse", [(16.05, 37.90)]),
    ("messana", "catana", [(15.62, 37.97)]), ("catana", "syracuse", [(15.45, 37.38)]),
    ("syracuse", "gela", [(15.42, 36.78), (14.85, 36.62)]), ("gela", "acragas", [(13.90, 37.02)]),
    ("acragas", "selinus", [(13.15, 37.32)]), ("messana", "himera", [(15.20, 38.38), (14.30, 38.26)]),
]

# ---- coastlines (lon, lat), drawn as filled polygons -----------------------------------

MAINLAND = [
    (19.45, 41.7), (19.45, 41.30), (19.40, 40.95), (19.48, 40.60), (19.47, 40.46), (19.30, 40.43),
    (19.42, 40.30), (19.64, 40.15), (19.74, 40.08), (20.00, 39.86), (20.03, 39.72), (20.15, 39.63),
    (20.26, 39.50), (20.40, 39.28), (20.60, 39.08), (20.75, 38.96), (20.82, 38.98), (20.92, 39.05),
    (21.10, 39.03), (21.16, 38.95), (21.05, 38.88), (20.86, 38.90), (20.77, 38.92), (20.74, 38.83),
    (20.88, 38.75), (20.98, 38.65), (21.08, 38.53), (21.02, 38.40), (21.12, 38.31), (21.42, 38.34),
    (21.60, 38.32), (21.77, 38.33), (21.83, 38.37), (22.00, 38.36), (22.20, 38.33), (22.38, 38.36),
    (22.43, 38.43), (22.52, 38.37), (22.63, 38.37), (22.72, 38.28), (22.90, 38.22), (23.05, 38.20),
    (23.12, 38.19), (23.22, 38.14), (23.12, 38.08), (22.86, 38.03), (22.96, 37.97), (22.98, 37.93),
    (23.02, 37.90), (23.12, 37.92), (23.36, 37.96), (23.54, 38.03), (23.62, 37.95), (23.72, 37.89),
    (23.78, 37.80), (24.03, 37.65), (24.07, 37.75), (24.02, 37.95), (24.03, 38.15), (23.95, 38.28),
    (23.79, 38.32), (23.68, 38.38), (23.61, 38.43), (23.57, 38.49), (23.45, 38.51), (23.29, 38.57),
    (23.15, 38.63), (23.00, 38.72), (22.75, 38.78), (22.55, 38.80), (22.45, 38.87), (22.62, 38.91),
    (22.85, 38.90), (22.98, 38.98), (22.98, 39.10), (22.85, 39.20), (22.94, 39.36), (23.10, 39.33),
    (23.22, 39.22), (23.12, 39.12), (23.30, 39.10), (23.35, 39.18), (23.20, 39.40), (23.05, 39.55),
    (22.90, 39.70), (22.72, 39.87), (22.63, 39.95), (22.60, 40.20), (22.63, 40.40), (22.67, 40.50),
    (22.80, 40.56), (22.93, 40.63), (22.97, 40.55), (22.82, 40.48), (22.90, 40.38), (23.10, 40.30),
    (23.25, 40.24), (23.31, 40.19), (23.33, 40.10), (23.38, 39.96), (23.55, 39.93), (23.75, 39.92),
    (23.72, 40.02), (23.55, 40.10), (23.40, 40.20), (23.45, 40.27), (23.60, 40.27), (23.72, 40.22),
    (23.78, 40.10), (23.90, 39.98), (23.98, 39.95), (24.02, 40.05), (23.95, 40.20), (23.83, 40.30),
    (23.95, 40.33), (24.10, 40.25), (24.30, 40.13), (24.38, 40.15), (24.25, 40.30), (24.05, 40.38),
    (23.88, 40.40), (23.85, 40.50), (23.72, 40.62), (23.70, 40.67), (23.80, 40.75), (23.88, 40.78),
    (24.10, 40.75), (24.30, 40.83), (24.41, 40.93), (24.62, 40.88), (24.80, 40.84), (24.98, 40.93),
    (25.15, 40.97), (25.50, 40.87), (25.70, 40.85), (25.88, 40.84), (26.05, 40.73), (26.30, 40.62),
    (26.82, 40.62), (26.60, 40.48), (26.35, 40.30), (26.22, 40.15), (26.18, 40.04), (26.28, 40.08),
    (26.37, 40.19), (26.44, 40.27), (26.67, 40.41), (26.80, 40.50), (27.10, 40.61), (27.30, 40.70),
    (27.51, 40.97), (27.96, 40.97), (28.25, 41.07), (28.60, 41.02), (28.90, 40.98), (28.98, 41.00),
    (29.05, 41.10), (29.10, 41.25), (29.12, 41.7),
]

PELOPONNESE = [
    (22.97, 37.96), (23.03, 37.92), (23.00, 37.88), (23.10, 37.80), (23.17, 37.64), (23.33, 37.56),
    (23.52, 37.45), (23.27, 37.37), (23.15, 37.32), (23.00, 37.40), (22.86, 37.52), (22.80, 37.57),
    (22.73, 37.52), (22.77, 37.41), (22.89, 37.15), (22.98, 36.95), (23.05, 36.69), (23.20, 36.44),
    (23.07, 36.50), (22.95, 36.52), (22.80, 36.80), (22.65, 36.80), (22.59, 36.73), (22.50, 36.60),
    (22.48, 36.39), (22.38, 36.48), (22.35, 36.70), (22.23, 36.88), (22.11, 37.02), (21.98, 36.98),
    (21.96, 36.80), (21.88, 36.72), (21.70, 36.82), (21.66, 36.93), (21.60, 37.05), (21.67, 37.25),
    (21.57, 37.45), (21.32, 37.64), (21.25, 37.75), (21.13, 37.93), (21.25, 38.05), (21.36, 38.18),
    (21.73, 38.25), (21.78, 38.31), (22.08, 38.25), (22.35, 38.15), (22.63, 38.08), (22.74, 38.01),
    (22.88, 37.94),
]

ASIA = [
    (29.9, 41.7), (29.18, 41.7), (29.15, 41.22), (29.08, 41.12), (29.03, 40.98), (29.25, 40.85),
    (29.50, 40.78), (29.9, 40.76), (29.9, 40.70), (29.45, 40.70), (29.27, 40.65), (28.95, 40.62),
    (28.78, 40.53), (29.00, 40.47), (29.15, 40.43), (28.88, 40.37), (28.50, 40.38), (27.98, 40.35),
    (27.95, 40.45), (27.85, 40.52), (27.70, 40.50), (27.79, 40.40), (27.60, 40.33), (27.30, 40.40),
    (27.00, 40.40), (26.70, 40.35), (26.50, 40.22), (26.41, 40.14), (26.32, 40.06), (26.20, 40.00),
    (26.16, 39.85), (26.15, 39.75), (26.08, 39.60), (26.06, 39.48), (26.34, 39.49), (26.60, 39.53),
    (26.95, 39.58), (26.85, 39.42), (26.72, 39.31), (26.88, 39.07), (26.94, 38.93), (26.82, 38.78),
    (26.75, 38.67), (26.95, 38.60), (27.05, 38.47), (27.14, 38.42), (26.95, 38.40), (26.77, 38.36),
    (26.63, 38.50), (26.40, 38.66), (26.36, 38.50), (26.30, 38.32), (26.45, 38.22), (26.79, 38.20),
    (26.95, 38.07), (27.18, 38.00), (27.27, 37.95), (27.26, 37.86), (27.22, 37.72), (27.06, 37.66),
    (27.16, 37.60), (27.24, 37.53), (27.22, 37.42), (27.25, 37.37), (27.40, 37.32), (27.58, 37.28),
    (27.60, 37.22), (27.45, 37.12), (27.24, 37.05), (27.42, 37.02), (27.80, 37.00), (28.30, 37.04),
    (28.00, 36.90), (27.70, 36.78), (27.37, 36.68), (27.70, 36.69), (27.95, 36.74), (28.05, 36.57),
    (28.15, 36.65), (28.27, 36.83), (28.62, 36.80), (28.85, 36.70), (29.10, 36.63), (29.10, 36.45),
    (29.32, 36.26), (29.64, 36.19), (29.9, 36.2),
]

EUBOEA = [
    (22.83, 38.84), (23.09, 38.95), (23.33, 39.02), (23.50, 38.88), (23.85, 38.72), (24.16, 38.63),
    (24.25, 38.42), (24.58, 38.16), (24.42, 38.00), (24.24, 38.06), (24.20, 38.20), (24.03, 38.37),
    (23.79, 38.39), (23.64, 38.44), (23.55, 38.60), (23.32, 38.77), (23.23, 38.81), (23.05, 38.86),
]

CRETE = [
    (23.52, 35.30), (23.58, 35.62), (23.75, 35.52), (24.02, 35.53), (24.18, 35.59), (24.25, 35.42),
    (24.47, 35.37), (24.80, 35.42), (25.13, 35.34), (25.45, 35.30), (25.72, 35.19), (25.80, 35.12),
    (26.10, 35.21), (26.31, 35.31), (26.25, 35.02), (25.74, 35.00), (25.30, 34.95), (25.00, 34.93),
    (24.75, 34.98), (24.40, 35.15), (24.14, 35.20), (23.68, 35.23),
]

ISLANDS = [
    [(25.85, 39.20), (25.95, 39.30), (26.17, 39.38), (26.42, 39.36), (26.61, 39.18), (26.61, 39.02),
     (26.40, 38.96), (26.18, 39.02), (26.12, 39.12), (25.98, 39.12)],                      # Lesbos
    [(25.86, 38.52), (26.00, 38.60), (26.16, 38.55), (26.16, 38.25), (26.00, 38.15), (25.90, 38.22),
     (25.99, 38.33), (25.86, 38.43)],                                                      # Chios
    [(26.57, 37.72), (26.63, 37.80), (26.85, 37.81), (27.07, 37.75), (27.05, 37.68), (26.85, 37.64),
     (26.62, 37.66)],                                                                      # Samos
    [(25.98, 37.51), (26.10, 37.63), (26.36, 37.69), (26.30, 37.60), (26.05, 37.50)],      # Icaria
    [(28.23, 36.46), (28.20, 36.25), (28.09, 36.08), (27.72, 35.88), (27.75, 36.10), (27.92, 36.33),
     (28.12, 36.44)],                                                                      # Rhodes
    [(27.10, 35.88), (27.22, 35.85), (27.25, 35.45), (27.10, 35.42)],                      # Karpathos
    [(25.35, 37.10), (25.46, 37.20), (25.60, 37.12), (25.60, 36.98), (25.50, 36.92), (25.38, 36.97)],  # Naxos
    [(24.69, 37.97), (24.80, 38.00), (25.00, 37.75), (24.95, 37.68), (24.75, 37.82)],      # Andros
    [(19.63, 39.75), (19.93, 39.81), (19.96, 39.72), (19.90, 39.50), (20.11, 39.37), (19.85, 39.44),
     (19.70, 39.62)],                                                                      # Corcyra
    [(20.40, 38.20), (20.55, 38.47), (20.62, 38.33), (20.80, 38.12), (20.62, 38.05), (20.45, 38.07),
     (20.34, 38.18)],                                                                      # Cephallenia
    [(20.56, 38.60), (20.60, 38.84), (20.73, 38.84), (20.72, 38.62), (20.62, 38.56)],      # Leucas
    [(25.03, 39.85), (25.10, 40.02), (25.30, 39.98), (25.45, 39.90), (25.35, 39.79), (25.15, 39.80)],  # Lemnos
]

# small islands: (lon, lat, half-width, half-height) in degrees
ISLETS = [
    (20.80, 37.78, 0.17, 0.12),   # Zacynthus
    (20.68, 38.40, 0.04, 0.09),   # Ithaca
    (23.00, 36.25, 0.10, 0.13),   # Cythera
    (23.48, 37.73, 0.07, 0.05),   # Aegina
    (23.47, 37.94, 0.07, 0.045),  # Salamis
    (24.33, 37.62, 0.06, 0.07),   # Ceos
    (24.42, 37.40, 0.05, 0.07),   # Cythnos
    (24.48, 37.16, 0.06, 0.05),   # Seriphos
    (24.70, 36.97, 0.05, 0.07),   # Siphnos
    (24.43, 36.70, 0.12, 0.07),   # Melos
    (24.92, 37.44, 0.05, 0.07),   # Syros
    (25.13, 37.60, 0.12, 0.07),   # Tenos
    (25.38, 37.45, 0.08, 0.05),   # Myconos
    (25.19, 37.06, 0.09, 0.09),   # Paros
    (25.29, 36.72, 0.06, 0.05),   # Ios
    (25.42, 36.40, 0.07, 0.07),   # Thera
    (25.90, 36.85, 0.15, 0.05),   # Amorgos
    (26.35, 36.56, 0.10, 0.04),   # Astypalaea
    (24.57, 38.87, 0.10, 0.10),   # Scyros
    (23.48, 39.16, 0.05, 0.035),  # Sciathos
    (23.70, 39.12, 0.07, 0.045),  # Peparethos
    (23.90, 39.20, 0.05, 0.05),   # Icos
    (24.65, 40.68, 0.14, 0.11),   # Thasos
    (25.58, 40.45, 0.12, 0.06),   # Samothrace
    (25.85, 40.16, 0.17, 0.06),   # Imbros
    (26.05, 39.82, 0.04, 0.04),   # Tenedos
    (26.98, 36.98, 0.06, 0.08),   # Calymnos
]

MINOR = ("plataea", "aegina", "eretria", "tegea")  # shown as small markers until the map is zoomed in
INSET = (12.2, 16.2, 36.5, 38.5)  # lon/lat window of the Sicily inset
SICILY = [
    (12.43, 37.80), (12.50, 38.02), (12.73, 38.18), (13.36, 38.12), (14.02, 38.04), (14.74, 38.16),
    (15.24, 38.22), (15.65, 38.27), (15.56, 38.19), (15.29, 37.85), (15.09, 37.50), (15.22, 37.23),
    (15.31, 37.07), (15.14, 36.67), (14.45, 36.87), (14.25, 37.07), (13.58, 37.29), (13.08, 37.51),
    (12.83, 37.58), (12.59, 37.65),
]

# (text, lon, lat, size, kind)
MAP_LABELS = [
    ("THRACE", 25.55, 41.17, 15, "land"), ("MACEDON", 21.55, 40.95, 15, "land"),
    ("EPIRUS", 20.55, 39.72, 13, "land"), ("THESSALY", 21.85, 39.42, 13, "land"),
    ("AETOLIA", 21.55, 38.68, 11, "land"),
    ("CRETE", 25.05, 35.16, 14, "land"), ("PERSIAN EMPIRE", 28.25, 39.35, 17, "land"),
    ("IONIA", 27.75, 38.12, 11, "land"),
    ("CARIA", 28.45, 37.35, 11, "land"), ("PHRYGIA", 28.55, 40.05, 12, "land"),
    ("Aegean Sea", 24.95, 38.65, 19, "sea"), ("Ionian Sea", 19.72, 36.98, 17, "sea"),
    ("Sea of Crete", 25.6, 35.98, 15, "sea"), ("Propontis", 28.05, 40.68, 11, "sea"),
    ("SICILY", 14.45, 37.56, 12, "land"),
]
