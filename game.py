"""Rules engine for the Peloponnesian War.

No pygame in here: the interface and the AI both drive this, and whole wars can be simulated headless.
A season is one turn (summer, then winter), from summer 431 BC to winter 404 BC.
"""
import math
import random
from collections import deque

import events
import scenarios
from world import (ALL_UNITS, ARGOS_TREATY_TURN, ATH, BUILDINGS, CAPITAL, CITIES, FAVOR, GOODS, GRAIN_MARKET,
                   GRAIN_SOURCE, LAND_EDGES, LAND_UNITS, NEU, OPENING_SIEGE, PARTY, PERSIA_OPENS, PERSIAN_PAY,
                   SEA_EDGES, SIDES, SILVER, SPA, START_MORALE, START_TREASURY, TIMBER_GOODWILL, TRADE_RATE,
                   UNITS, no_units, other)

LAST_TURN = 55  # winter 404 BC
ENVOY_COST = 100
FUND_COST = 80      # silver for your party inside a city
EMBASSY_COST = 150  # gifts for the satrap at Sardis
STASIS = 40         # below this loyalty a city is paralysed by civil strife
PEACE_TURNS = 10    # a negotiated peace is sworn for five years
INDEMNITY = 200
TERMS = {
    "as_is": "Peace as things stand",
    "restore": "Peace, each side returning its conquests",
    "pay": f"Peace, and we pay {INDEMNITY} talents",
    "demand": f"Peace, and they pay {INDEMNITY} talents",
}


def describe(units):
    return ", ".join(f"{n} {UNITS[u]['name'].lower()}" for u, n in units.items() if n) or "nothing"


class City:
    def __init__(self, cid, name, lon, lat, owner, walls, income, port, loyalty, garrison):
        self.id, self.name, self.lon, self.lat = cid, name, lon, lat
        self.owner, self.walls, self.income, self.port, self.loyalty = owner, walls, income, port, loyalty
        self.home = owner                             # whose city it was when the war began
        self.funded = set()                           # sides whose agents were paid here this season
        self.units = {ATH: no_units(), SPA: no_units(), NEU: no_units()}
        self.units[owner].update(garrison)
        self.spent = {s: no_units() for s in SIDES}   # units that have already acted this season
        self.origin = {s: None for s in SIDES}        # where a besieging army marched from
        self.favor = dict(FAVOR.get(cid, {ATH: 0, SPA: 0}))
        self.base_favor = dict(self.favor)
        self.agora = self.barracks = 0
        self.supply = self.max_supply
        self.devastated = 0
        self.recruited = 0
        self.built = False
        self.fought = set()
        self.envoys = set()
        self.active = {s: False for s in SIDES}       # a force that side is manoeuvring here (for reminders)

    @property
    def capital(self):
        return self.id in CAPITAL.values()

    @property
    def max_supply(self):
        return 2 + self.walls + (1 if self.capital else 0)

    def land(self, side):
        return sum(self.units[side][u] for u in LAND_UNITS)


class Game:
    VERSION = 8  # bump when saved games from older rules can no longer be loaded
    HANDICAP = {"easy": 0.8, "normal": 1.0, "hard": 1.25}  # the AI side's income on each difficulty

    def __init__(self, human=None, seed=None, difficulty="normal", fog=True, players=None, scenario="431"):
        """`human` is the side at the controls (None: the AI plays both). With two `players` on one
        computer it changes hands each turn. `scenario` is the starting year."""
        self.version = Game.VERSION
        self.rng = random.Random(seed)
        self.human, self.difficulty, self.fog = human, difficulty, fog
        self.players = set(players) if players else ({human} if human else set())
        self.cities = {row[0]: City(*row) for row in CITIES}
        cid, side, force, origin = OPENING_SIEGE
        self.cities[cid].units[side].update(force)
        self.cities[cid].origin[side] = origin
        self.cities[cid].active[side] = True
        self.land = {c: [] for c in self.cities}
        self.sea = {c: [] for c in self.cities}
        for adj, edges in ((self.land, LAND_EDGES), (self.sea, SEA_EDGES)):
            for a, b, _ in edges:
                adj[a].append(b)
                adj[b].append(a)
        self.start_income = {s: sum(c.income for c in self.cities.values() if c.owner == s) for s in SIDES}
        self.turn = 0
        self.treasury = dict(START_TREASURY)
        self.morale = {s: float(START_MORALE) for s in SIDES}
        self.heavy_tribute = {s: False for s in SIDES}
        self.truce_until = None
        self.flags = set()
        self.fired = set()
        self.persia = {s: 15 for s in SIDES}   # the Great King's goodwill toward each side
        self.embassies = set()                 # sides that have sent gifts to Sardis this season
        self.last_offer = {}                   # turn of each side's last peace proposal
        self.log = []
        self.private = {}                      # chronicle entries one side alone may read: place in the log -> side
        self.winner = None
        self.win_reason = ""
        self.party = {s: "war" for s in SIDES}       # which party leads each city's councils
        self.party_turn = {s: -99 for s in SIDES}    # when it last changed hands
        self.commanders = {name: dict(side=side, arm=arm, bonus=bonus, where=None, back=None, status="waiting")
                           for name, (side, arm, bonus, _, _, _) in events.COMMANDERS.items()}
        self.trials = []        # (commander, city name): defeated generals awaiting the player's verdict
        self.battles = []       # a record of every battle, for the battle screen
        self.trail, self.recording = [], False  # steps of the current turn, kept while the interface asks
        self.offers = []        # (proposer, terms): peace one player has offered the other
        self.captures = []      # (turn, city, old owner, new owner)
        self.history = []       # each season's standing, morale and map, for the end-of-war chart and replay
        self._commander_calendar()
        self.scenario = scenario
        scenarios.apply(self, scenario)
        # what each side last knew of the other's forces in every city (the AI plans from this through the fog)
        self.memory = {s: {c.id: dict(c.units[other(s)]) for c in self.cities.values()} for s in SIDES}
        self._chronicle()

    def _chronicle(self):
        self.history.append(dict(turn=self.turn, score={s: self.score(s) for s in SIDES}, morale=dict(self.morale),
                                 owners={c.id: c.owner for c in self.cities.values()}))

    def observe(self, side):
        """Note down the enemy forces in every city this side can see: what it will remember through the fog."""
        enemy = other(side)
        for c in self.cities.values():
            if self.sees(side, c):
                self.memory[side][c.id] = dict(c.units[enemy])

    # ---- calendar and chronicle ---------------------------------------------------------

    @property
    def year(self):
        return 431 - self.turn // 2

    @property
    def summer(self):
        return self.turn % 2 == 0

    @property
    def date(self):
        return f"{'Summer' if self.summer else 'Winter'} {self.year} BC"

    @property
    def at_war(self):
        return self.truce_until is None

    def say(self, text, kind="note", only=None):
        """Add to the chronicle. `only` names the one side that may read it while the fog of war is on."""
        if only:
            self.private[len(self.log)] = only
        self.log.append((self.turn, kind, text))

    def _shift_morale(self, side, delta):
        if side in self.morale:
            self.morale[side] = max(0.0, min(100.0, self.morale[side] + delta))

    # ---- fighting strength --------------------------------------------------------------

    def spirit(self, side):
        return 1.0 if side == NEU else 0.85 + 0.3 * self.morale[side] / 100

    def commanders_at(self, side, cid, kind=None):
        return [name for name, c in self.commanders.items()
                if c["side"] == side and c["status"] == "active" and c["where"] == cid
                and (kind is None or c["arm"] in (kind, "both"))]

    def command(self, side, city, kind, extra=()):
        """The edge the best commander of that arm gives this side's forces at a city (`extra`: men on their way)."""
        names = set(self.commanders_at(side, city.id, kind)) | {
            n for n in extra if self.commanders[n]["arm"] in (kind, "both")}
        return 1 + max((self.commanders[n]["bonus"] for n in names), default=0)

    def land_power(self, side, city, mode="field", units=None, extra=()):
        """Fighting strength of a side's troops at a city, commander included."""
        units = city.units[side] if units is None else units
        return self.land_strength(side, units, mode, city.walls) * self.command(side, city, "land", extra)

    def sea_power(self, side, city, ships=None, extra=()):
        ships = city.units[side]["tri"] if ships is None else ships
        return self.naval_strength(side, ships) * self.command(side, city, "sea", extra)

    def appoint(self, name, cid):
        """Give a commander his post: the named city if his side has it or is there, else the best fallback."""
        c = self.commanders[name]
        side = c["side"]
        city = self.cities[cid]
        if not (city.owner == side or any(city.units[side].values())):
            cid = CAPITAL[side]
        if c["arm"] == "sea" and not self.cities[cid].units[side]["tri"]:  # an admiral goes where the ships are
            fleets = [x for x in self.cities.values() if x.units[side]["tri"]]
            if fleets:
                cid = max(fleets, key=lambda x: x.units[side]["tri"]).id
        c.update(status="active", where=cid, back=None)
        self.say(f"{name} takes command at {self.cities[cid].name} ({events.ARM[c['arm']]} "
                 f"+{c['bonus']:.0%}).", "event" if side == self.human else "note")

    def _commander_calendar(self):
        for name, (_, _, _, start, end, post) in events.COMMANDERS.items():
            c = self.commanders[name]
            if c["status"] == "waiting" and start == self.turn:
                self.appoint(name, post)
            elif c["status"] == "active" and self.turn >= end:
                c.update(status="gone", where=None)
                self.say(f"{name} lays down his command.")

    def _settle_commanders(self):
        """A commander stays with his side's forces; if they have left him behind he follows them home."""
        for c in self.commanders.values():
            if c["status"] != "active":
                continue
            side = c["side"]

            def ok(cid):
                return cid and (self.cities[cid].owner == side or any(self.cities[cid].units[side].values()))
            if not ok(c["where"]):
                c["where"] = c["back"] if ok(c["back"]) else CAPITAL[side]

    def _misfortune(self, side, city, chance, how):
        """Commanders caught in a disaster may not come back from it."""
        for name in self.commanders_at(side, city.id):
            if self.rng.random() < chance:
                self.commanders[name].update(status="dead", where=None)
                self.say(f"{name} {how} {city.name}.", "battle")

    def resolve_trial(self, name, defend):
        """A defeated general before his people: defended at a cost in morale, or condemned to exile."""
        c = self.commanders[name]
        self.trials = [t for t in self.trials if t[0] != name]
        if c["status"] != "active":
            return
        if defend:
            self._shift_morale(c["side"], -3)
            self.say(f"{name} is acquitted, to the fury of his accusers.", "event")
        else:
            c.update(status="exiled", where=None)
            self._shift_morale(c["side"], 2)
            self.say(f"{name} is condemned and goes into exile.", "event")

    def sees(self, side, c):
        """Fog of war: a side knows the forces in its own and neutral cities, and wherever its troops,
        ships or cities are next door."""
        if not self.fog or side is None or c.owner in (side, NEU) or any(c.units[side].values()):
            return True
        return any(self.cities[n].owner == side or any(self.cities[n].units[side].values())
                   for n in self.land[c.id] + self.sea[c.id])

    def can_change_party(self, side):
        if self.turn - self.party_turn[side] < 6:
            return False, f"The {events.COUNCIL[side]} voted too recently: wait three years between changes."
        return True, ""

    def change_party(self, side, forced=False):
        self.party[side] = "peace" if self.party[side] == "war" else "war"
        self.party_turn[side] = self.turn
        if not forced:
            self._shift_morale(side, -3)
        self.say(f"At {side} the {self.party[side]} party, led by {events.party_leader(self, side)}, "
                 f"takes over the {events.COUNCIL[side]}.", "event")

    def _snapshot(self):
        return {c.id: (c.owner, {s: dict(c.units[s]) for s in (ATH, SPA, NEU)}) for c in self.cities.values()}

    def _record(self, kind, side, src, dst, log_mark, battle_mark, sea=False, units=None):
        """While the interface is recording, keep each step of the turn so it can be replayed on the map."""
        if self.recording:
            self.trail.append(dict(kind=kind, side=side, src=src, dst=dst, sea=sea, units=units,
                                   lines=[t for _, k, t in self.log[log_mark:] if k in ("battle", "city")],
                                   battles=self.battles[battle_mark:], after=self._snapshot()))

    def land_strength(self, side, units, mode="field", walls=0):
        """mode: 'field' (open battle), 'assault' (storming walls) or 'walls' (defending them)."""
        total = 0.0
        for u in LAND_UNITS:
            s = UNITS[u]["str"]
            if u == "hop" and side == SPA:
                s *= 1.25
            if u == "cav" and mode != "field":
                s *= 0.5
            if u == "pel" and mode == "walls":
                s *= 2
            total += s * units[u]
        if mode == "walls":
            total *= 1 + walls
        return total * self.spirit(side)

    def naval_strength(self, side, ships):
        s = ships * UNITS["tri"]["str"]
        if side == ATH:
            s *= 1.15 if "sicily_disaster" in self.flags else 1.35
            s *= 0.92 if "arginusae" in self.flags else 1  # her best admirals condemned
        return s * self.spirit(side)

    def assault_odds(self, side, cid):
        c = self.cities[cid]
        return self.land_power(side, c, "assault"), self.land_power(c.owner, c, "walls")

    def invested(self, side, c):
        """Is the city sealed off - enough besiegers by land and, for a port, ships offshore?"""
        enough = self.land_power(side, c) >= 0.6 * self.land_power(c.owner, c)
        return c.land(side) > 0 and enough and (not c.port or c.units[side]["tri"] > 0)

    # ---- economy ------------------------------------------------------------------------

    def open_lanes(self, c):
        """Ports this city is trading with by sea right now. An enemy fleet at either end closes a lane,
        and enemy ports only trade in peacetime."""
        side = c.owner
        if side == NEU or not c.port or c.units[other(side)]["tri"]:
            return []
        enemy = other(side)
        return [m for m in self.sea[c.id]
                if not self.cities[m].units[enemy]["tri"]
                and not (self.cities[m].owner == enemy and self.at_war)]

    def trade_income(self, c):
        return int(c.income * TRADE_RATE * len(self.open_lanes(c)))

    def mines_open(self, c):
        return c.id in SILVER and not c.devastated and not (c.id == "athens" and "decelea" in self.flags)

    def grain_flows(self):
        """Do the Black Sea grain ships reach Athens? They need a sea route that no enemy holds or patrols."""
        foe = other(self.cities[GRAIN_MARKET].owner)
        if not self.at_war:
            return True

        def clear(n):
            return self.cities[n].owner != foe and not self.cities[n].units[foe]["tri"]
        seen, queue = {GRAIN_SOURCE}, deque([GRAIN_SOURCE] if clear(GRAIN_SOURCE) else [])
        while queue:
            n = queue.popleft()
            if n == GRAIN_MARKET:
                return True
            for m in self.sea[n]:
                if m not in seen and clear(m):
                    seen.add(m)
                    queue.append(m)
        return False

    def grain_cut(self):
        return not self.grain_flows()

    def has_timber(self, side):
        """Ship timber comes from cities that yield it: owned, or neutral and well disposed."""
        return any(self.cities[cid].owner == side
                   or (self.cities[cid].owner == NEU and self.cities[cid].favor[side] >= TIMBER_GOODWILL)
                   for cid, goods in GOODS.items() if "timber" in goods)

    def persian_tier(self, side):
        favor = self.persia[side]
        return 0 if self.turn < PERSIA_OPENS or favor < 40 else 1 if favor < 70 else 2

    def helot_unrest(self):
        return any(self.cities[c].owner == ATH for c in ("pylos", "cythera"))

    def blockaded(self, c):
        return c.port and c.owner in SIDES and c.units[other(c.owner)]["tri"] > 0

    def city_income(self, c):
        side = c.owner
        if side == NEU:
            return 0
        v = c.income - (0 if self.mines_open(c) else SILVER.get(c.id, 0))
        v *= 1 + 0.25 * c.agora + TRADE_RATE * len(self.open_lanes(c))
        if self.heavy_tribute[side] and not c.capital:
            v *= 1.4
        if c.devastated:
            v *= 0.5 if c.port else 0
        if c.loyalty < STASIS and not c.capital:
            v *= 0.6  # civil strife: the factions fight each other instead of paying their dues
        if c.id == GRAIN_MARKET and self.grain_cut():
            v *= 0.6
        if c.id == "sparta" and self.helot_unrest():
            v *= 0.5
        return v

    def income(self, side):
        total = sum(self.city_income(c) for c in self.cities.values() if c.owner == side)
        if self.players and side not in self.players:
            total *= Game.HANDICAP[self.difficulty]
        return int(total) + PERSIAN_PAY[self.persian_tier(side)]

    def upkeep(self, side):
        total = 0.0
        for c in self.cities.values():
            for u in ALL_UNITS:
                cost = UNITS[u]["upkeep"] * c.units[side][u]
                total += cost * 0.5 if side == SPA and u != "tri" else cost  # allied levies serve at their own cost
        return int(round(total))

    def manpower(self, side):
        """How many land units a side can keep under arms. Athens' subjects pay in silver, Sparta's allies
        in soldiers: a city is worth two units to Athens and three to Sparta (one fewer if it is a small
        place, one more if it is rich, six more for a capital and ten for a great one)."""
        per_city = 2 if side == ATH else 3
        return sum(per_city - (c.income < 15) + (c.income >= 40) + ((6 + 4 * (c.income >= 100)) if c.capital else 0)
                   for c in self.cities.values() if c.owner == side)

    def army_size(self, side):
        return sum(c.land(side) for c in self.cities.values())

    def totals(self, side):
        return {u: sum(c.units[side][u] for c in self.cities.values()) for u in ALL_UNITS}

    def score(self, side):
        """Standing: how much of its starting wealth a side now holds (100 = all of it), plus its morale."""
        held = sum(c.income for c in self.cities.values() if c.owner == side)
        return int(100 * held / self.start_income[side] + self.morale[side])

    def _economy(self, side):
        self.treasury[side] += self.income(side) - self.upkeep(side)
        if self.treasury[side] < 0:
            lost = no_units()
            for _ in range(math.ceil(-self.treasury[side] / 40)):
                pools = [(c.units[side][u], c, u) for c in self.cities.values() for u in ("tri", "cav", "hop")
                         if c.units[side][u] > (2 if c.capital and u == "hop" else 0)]
                if not pools:
                    break
                fleets = [p for p in pools if p[2] == "tri"]
                _, c, u = max(fleets or pools, key=lambda p: p[0])
                c.units[side][u] -= 1
                lost[u] += 1
            self.treasury[side] = 0
            self._shift_morale(side, -2)
            self.say(f"The {side} treasury is empty: {describe(lost)} go home unpaid.", "city")

    def _loyalty(self, side):
        enemy, revolted = other(side), False
        for c in list(self.cities.values()):
            if c.owner != side or c.capital:
                continue
            garrison = c.land(side)
            target = 55 + 8 * min(garrison, 3) + (4 if c.units[side]["tri"] else 0) + 0.6 * (self.morale[side] - 60)
            if self.heavy_tribute[side]:
                target -= 25
            if c.land(enemy):
                target -= 20
            c.loyalty = max(0, min(100, c.loyalty + max(-6, min(4, target - c.loyalty))))
            if (c.loyalty < 30 and garrison < 2 and not revolted
                    and self.rng.random() < 0.05 + 0.02 * (30 - c.loyalty)):
                self.revolt(c)
                revolted = True

    def revolt(self, c, militia=1):
        old, new = c.owner, other(c.owner)
        for u in LAND_UNITS:
            c.units[old][u] = 0
        mark = len(self.log)
        c.owner = new
        c.units[new]["hop"] += militia
        c.loyalty, c.supply, c.origin[new] = 60, c.max_supply, None
        self._shift_morale(old, -2)
        self._shift_morale(new, 1)
        self.say(f"{c.name} revolts from {old} and goes over to {new}!", "city")
        self.captures.append((self.turn, c.id, old, new))
        self._settle_commanders()
        self._record("revolt", new, c.id, c.id, mark, len(self.battles))

    # ---- things a side can buy ----------------------------------------------------------

    def recruit_cost(self, side, c, u):
        cost = UNITS[u]["cost"] * (1 - 0.1 * c.barracks) * (0.85 if self.party[side] == "war" else 1.1)
        if u == "tri":
            cost *= (0.75 if self.has_timber(side) else 1) * (0.7 if self.persian_tier(side) == 2 else 1)
        return int(round(cost))

    def recruit_cap(self, c):
        return 3 if c.capital else 2 if c.income >= 30 else 1

    def can_recruit(self, side, cid, u):
        c, enemy = self.cities[cid], other(side)
        if c.owner != side:
            return False, "Not your city."
        if c.land(enemy):
            return False, "The enemy is at the gates."
        if u == "tri" and not c.port:
            return False, "No harbour here."
        if u != "tri" and self.army_size(side) >= self.manpower(side):
            return False, "No more men of fighting age: more cities mean more manpower."
        if c.recruited >= self.recruit_cap(c):
            return False, "No more men can be levied here this season."
        if self.treasury[side] < self.recruit_cost(side, c, u):
            return False, "Not enough silver."
        return True, ""

    def recruit(self, side, cid, u):
        c = self.cities[cid]
        self.treasury[side] -= self.recruit_cost(side, c, u)
        c.units[side][u] += 1
        c.spent[side][u] += 1
        c.recruited += 1

    def build_cost(self, c, b):
        return BUILDINGS[b][1] * (getattr(c, b) + 1)

    def can_build(self, side, cid, b):
        c = self.cities[cid]
        if c.owner != side:
            return False, "Not your city."
        if c.land(other(side)):
            return False, "The enemy is at the gates."
        if b == "walls" and cid == "sparta":
            return False, "Sparta's walls are her men: the law forbids fortifying the city."
        if getattr(c, b) >= BUILDINGS[b][2]:
            return False, "Already at its greatest extent."
        if c.built:
            return False, "The masons are already at work here this season."
        if self.treasury[side] < self.build_cost(c, b):
            return False, "Not enough silver."
        return True, ""

    def build(self, side, cid, b):
        c = self.cities[cid]
        self.treasury[side] -= self.build_cost(c, b)
        setattr(c, b, getattr(c, b) + 1)
        c.built = True
        if b == "walls":
            c.supply += 1

    def can_envoy(self, side, cid):
        c = self.cities[cid]
        if c.owner != NEU:
            return False, "Not a neutral city."
        if side in c.envoys:
            return False, "Your envoys have already spoken here this season."
        if c.land(ATH) or c.land(SPA):
            return False, "The city is under attack."
        if self.treasury[side] < ENVOY_COST:
            return False, "Not enough silver."
        return True, ""

    def envoy(self, side, cid):
        c = self.cities[cid]
        self.treasury[side] -= ENVOY_COST
        c.envoys.add(side)
        cold = c.base_favor[side] < 15  # a city that leans to your enemy takes twice the persuading
        c.favor[side] += self.rng.randint(8, 16) // (2 if cold else 1)
        c.favor[other(side)] = max(0, c.favor[other(side)] - 8)
        if cid == "argos" and self.turn < ARGOS_TREATY_TURN and c.favor[side] > 90:
            c.favor[side] = 90
            self.say("Argos hears the envoys kindly, but is bound by her peace with Sparta until 421 BC.", only=side)
        elif c.favor[side] >= 100:
            self.join(c, side)
        else:
            self.say(f"{side} envoys are heard at {c.name} (goodwill {c.favor[side]} of 100).", only=side)

    def in_reach(self, side, c):
        """Does this side have troops or ships at the city, or next to it by road or sea lane?"""
        return any(any(self.cities[n].units[side].values()) for n in [c.id] + self.land[c.id] + self.sea[c.id])

    def can_fund(self, side, cid):
        c = self.cities[cid]
        if c.owner == NEU or c.capital:
            return False, "Factions can only be bought in the subject and allied cities."
        if side in c.funded:
            return False, "Your agents have already been paid here this season."
        if c.owner != side and not self.in_reach(side, c):
            return False, ("Your friends there will not stir without help in sight: "
                           "bring troops or ships next to the city first.")
        if self.treasury[side] < FUND_COST:
            return False, "Not enough silver."
        return True, ""

    def fund(self, side, cid):
        """Pay your party in a city: it grows stronger, in your own cities or in the enemy's."""
        c = self.cities[cid]
        self.treasury[side] -= FUND_COST
        c.funded.add(side)
        swing = self.rng.randint(8, 14)
        c.loyalty = max(0, min(100, c.loyalty + (swing if c.owner == side else -swing)))
        # silver spent in the enemy's own city does not go unnoticed there; anywhere else it is the payer's secret
        self.say(f"{side} silver strengthens the {PARTY[side]} of {c.name}.", only=None if c.owner == other(side) else side)

    def can_embassy(self, side):
        if side in self.embassies:
            return False, "Your envoys are already on the road to Sardis."
        if self.treasury[side] < EMBASSY_COST:
            return False, "Not enough silver."
        return True, ""

    def embassy(self, side):
        """Send gifts to the satrap. Persia pays whoever stands high enough in the King's goodwill."""
        self.treasury[side] -= EMBASSY_COST
        self.embassies.add(side)
        ceiling = 35 if self.turn < PERSIA_OPENS else 100
        self.persia[side] = max(self.persia[side], min(ceiling, self.persia[side] + self.rng.randint(10, 18)))
        self.persia[other(side)] = max(0, self.persia[other(side)] - 6)
        waiting = " The King is content to watch the Greeks fight, for now." if self.turn < PERSIA_OPENS else ""
        self.say(f"{side} envoys bring gifts to the satrap at Sardis (goodwill {self.persia[side]}).{waiting}", only=side)

    def join(self, c, side):
        for u in ALL_UNITS:
            c.units[side][u] += c.units[NEU][u]
            c.units[NEU][u] = 0
        mark = len(self.log)
        c.owner, c.loyalty, c.origin[side] = side, 75, None
        self._shift_morale(side, 3)
        self.say(f"{c.name} joins {side}!", "city")
        self.captures.append((self.turn, c.id, NEU, side))
        self._record("join", side, c.id, c.id, mark, len(self.battles))

    # ---- movement -----------------------------------------------------------------------

    def ready(self, side, c):
        return {u: c.units[side][u] - c.spent[side][u] for u in ALL_UNITS}

    def sea_range(self):
        return UNITS["tri"]["moves"] - (0 if self.summer else 1)

    def is_hostile(self, side, dst, sel):
        """Would sending this force there mean a fight or an act of war?"""
        d, enemy = self.cities[dst], other(side)
        if sel["tri"] and d.units[enemy]["tri"]:
            return True
        if any(sel[u] for u in LAND_UNITS) and (d.owner != side or d.land(enemy)):
            return True
        return bool(sel["tri"]) and d.owner == enemy

    def breaks_truce(self, side, dst, sel):
        d, enemy = self.cities[dst], other(side)
        return (not self.at_war and self.is_hostile(side, dst, sel)
                and (d.owner == enemy or any(d.units[enemy].values())))

    def destinations(self, side, src, sel):
        """Cities this selection can reach now -> True if going there is hostile.

        Any triremes in the selection make it a voyage along sea lanes (two land units per squadron);
        otherwise it is a march along roads.
        """
        land_n, ships, enemy = sum(sel[u] for u in LAND_UNITS), sel["tri"], other(side)
        if land_n + ships == 0 or (ships and land_n > 2 * ships):
            return {}
        if ships:
            if self.cities[src].owner == side and self.cities[src].units[enemy]["tri"]:
                return {}  # bottled up: the blockade must be broken first
            adj, reach = self.sea, self.sea_range()

            def passable(n):
                return self.cities[n].units[enemy]["tri"] == 0
        else:
            adj, reach = self.land, min(UNITS[u]["moves"] for u in LAND_UNITS if sel[u])

            def passable(n):
                return self.cities[n].owner == side and self.cities[n].land(enemy) == 0
        out, seen, queue = {}, {src}, deque([(src, 0)])
        while queue:
            n, dist = queue.popleft()
            if dist == reach or (n != src and not passable(n)):
                continue
            for m in adj[n]:
                if m not in seen:
                    seen.add(m)
                    queue.append((m, dist + 1))
                    out[m] = self.is_hostile(side, m, sel)
        return out

    def forecast(self, side, dst, sel, leaders=()):
        """Plain-language estimate of what awaits a force (and the commanders going with it)."""
        d, enemy, lines = self.cities[dst], other(side), []
        if not self.sees(side, d):
            lines.append(f"You have no eyes on {d.name}: what waits there is unknown until your forces are "
                         f"next to it.")
        else:
            if sel["tri"] and d.units[enemy]["tri"]:
                ships = sel["tri"] + d.units[side]["tri"]
                mine = self.sea_power(side, d, ships, leaders)
                theirs = self.sea_power(enemy, d) * (1.15 if d.owner == enemy else 1)
                if self.refuses_battle(enemy, d, mine):
                    lines.append(f"The enemy's {d.units[enemy]['tri']} triremes will stay in harbour rather than "
                                 f"face you: your fleet will blockade the port.")
                else:
                    lines.append(f"Sea battle: your {ships} triremes (strength {mine:.0f}) against "
                                 f"{d.units[enemy]['tri']} (strength {theirs:.0f}).")
            elif sel["tri"] and d.owner == enemy:
                lines.append("Your fleet will blockade the harbour.")
            if any(sel[u] for u in LAND_UNITS):
                mine = {u: sel[u] + d.units[side][u] for u in ALL_UNITS}
                att = self.land_power(side, d, "field", mine, leaders)
                if d.owner == side:
                    if d.land(enemy):
                        lines.append(f"Relief battle: your {att:.0f} (with the garrison) against the besiegers' "
                                     f"{self.land_power(enemy, d):.0f}.")
                else:
                    who = d.owner
                    dfn = self.land_power(who, d)
                    if d.land(who) == 0:
                        lines.append("The city is undefended and will fall without a fight.")
                    elif d.walls == 0 or dfn >= att * 1.1:
                        lines.append(f"Open battle: your {att:.0f} against {dfn:.0f} ({describe(d.units[who])}).")
                    else:
                        a = self.land_power(side, d, "assault", mine, leaders)
                        lines.append(f"The garrison ({describe(d.units[who])}) will shelter behind its walls. "
                                     f"You may then besiege, or assault at {a:.0f} against "
                                     f"{self.land_power(who, d, 'walls'):.0f}.")
                        if d.port and not (sel["tri"] or d.units[side]["tri"]):
                            lines.append("Without ships offshore the port cannot be starved out.")
                    if who == NEU:
                        lines.append("Attacking a neutral will push it toward your enemy if it survives.")
        if self.breaks_truce(side, dst, sel):
            lines.append("THIS BREAKS THE PEACE, at a cost to your people's morale.")
        return lines

    def move(self, side, src, dst, sel, leaders=None):
        """Send a force. `leaders` names the commanders going with it; by default each goes with the
        larger part of his own arm."""
        s, d = self.cities[src], self.cities[dst]
        marks = len(self.log), len(self.battles)
        if leaders is None:
            men, ships = sum(sel[u] for u in LAND_UNITS), sel["tri"]
            going = {"land": men > s.land(side) - men, "sea": ships > s.units[side]["tri"] - ships}
            going["both"] = going["land"] or going["sea"]
            leaders = [n for n in self.commanders_at(side, src) if going[self.commanders[n]["arm"]]]
        if self.breaks_truce(side, dst, sel):
            self.break_truce(side)
        force = no_units()
        for u in ALL_UNITS:
            force[u] = sel[u]
            s.units[side][u] -= sel[u]
        if s.owner != side and not s.land(side):
            s.origin[side] = None
        for name in leaders:
            self.commanders[name].update(where=dst, back=src)
        self._arrive(side, d, force, src)
        self._tidy()
        if any(d.units[side].values()):
            d.active[side] = True
        self._record("move", side, src, dst, *marks, sea=bool(sel["tri"]), units=dict(sel))

    def _add(self, side, city, units, spent=True):
        for u, n in units.items():
            city.units[side][u] += n
            if spent:
                city.spent[side][u] += n

    def _tidy(self):
        for c in self.cities.values():
            for side in SIDES:
                for u in ALL_UNITS:
                    c.spent[side][u] = min(c.spent[side][u], c.units[side][u])
                if not any(c.units[side].values()):
                    c.active[side] = False
        self._settle_commanders()

    def idle(self, side):
        """Cities where a force this side has been manoeuvring still has units that could act this season."""
        return [c.id for c in self.cities.values() if c.active[side] and any(self.ready(side, c).values())]

    def hold(self, side, cid):
        """These units are staying put: no more reminders about them until others arrive."""
        self.cities[cid].active[side] = False

    def _arrive(self, side, city, force, origin):
        enemy = other(side)
        if force["tri"] and city.units[enemy]["tri"]:
            on_station = city.units[side]["tri"]  # ships already here join the line
            force["tri"] += on_station
            city.units[side]["tri"] = 0
            if self.refuses_battle(enemy, city, self.sea_power(side, city, force["tri"])):
                if not on_station:
                    self.say(f"The {enemy} ships at {city.name} stay in harbour; {side} blockades the port.", "battle")
            elif not self._sea_battle(side, city, force, origin):
                return
        self._add(side, city, {"tri": force["tri"]})
        land = {u: force[u] for u in LAND_UNITS}
        if not any(land.values()):
            return
        if city.owner == side:
            self._add(side, city, land)
            if city.land(enemy):
                self._relieve(side, city)
            return
        if not city.land(side):
            city.origin[side] = origin
        self._add(side, city, land)
        if city.owner == NEU and city.land(enemy):  # the enemy is already camped before this neutral city
            won = self._battle("Battle", city, side, city.units[side], self.land_power(side, city),
                               enemy, city.units[enemy], self.land_power(enemy, city))
            self._retreat(enemy if won else side, city)
            if not won:
                return
        self._engage(side, city)

    def _engage(self, side, city):
        """An army has reached a city that is not its own: the defenders fight outside or shut the gates."""
        owner = city.owner
        if owner == NEU:
            city.favor[other(side)] = min(95, city.favor[other(side)] + 40)
        if city.land(owner) == 0:
            return self._capture(side, city, "is occupied by")
        att = self.land_power(side, city)
        dfn = self.land_power(owner, city)
        if city.walls and dfn < att * 1.1:
            self.say(f"{side} lays siege to {city.name}; the garrison shelters behind its walls.", "battle")
            return
        won = self._battle("Battle", city, side, city.units[side], att, owner, city.units[owner], dfn)
        if not won:
            self._retreat(side, city)
        elif city.walls == 0 or city.land(owner) == 0:
            self._capture(side, city, "falls to")
        else:
            self.say(f"The beaten garrison of {city.name} retreats behind its walls; {side} begins a siege.", "battle")

    def _relieve(self, side, city, title="Battle"):
        enemy = other(side)
        won = self._battle(title, city, side, city.units[side], self.land_power(side, city),
                           enemy, city.units[enemy], self.land_power(enemy, city))
        if won:
            self._retreat(enemy, city)
            self.say(f"The siege of {city.name} is broken.", "battle")
        return won

    def refuses_battle(self, owner, city, attacker_strength):
        """A weaker fleet in its own harbour stays drawn up on the beach rather than fight."""
        return city.owner == owner and self.sea_power(owner, city) * 1.15 < attacker_strength

    def can_break_out(self, side, cid):
        c = self.cities[cid]
        return (c.owner == side and c.units[side]["tri"] > 0 and c.units[other(side)]["tri"] > 0
                and (side, "sea") not in c.fought)

    def break_out(self, side, cid):
        """The harbour fleet rows out against the blockading squadron."""
        c, enemy = self.cities[cid], other(side)
        marks = len(self.log), len(self.battles)
        c.fought.add((side, "sea"))
        won = self._battle("Sea battle", c, side, c.units[side], self.sea_power(side, c),
                           enemy, c.units[enemy], self.sea_power(enemy, c), keys=("tri",))
        if won:
            self._flee_fleet(enemy, c)
            self.say(f"The blockade of {c.name} is broken.", "battle")
        c.spent[side]["tri"] = c.units[side]["tri"]
        self._tidy()
        self._record("sortie", side, cid, cid, *marks, sea=True)
        return won

    def _sea_battle(self, side, city, force, origin):
        enemy = other(side)
        home = 1.15 if city.owner == enemy else 1.0
        before = force["tri"]
        won = self._battle("Sea battle", city, side, force, self.sea_power(side, city, before),
                           enemy, city.units[enemy], self.sea_power(enemy, city) * home, keys=("tri",))
        if won:
            self._flee_fleet(enemy, city)
        else:  # the beaten fleet limps home, and troops aboard the lost ships drown with them
            sunk = 1 - force["tri"] / before
            for u in LAND_UNITS:
                force[u] -= sum(self.rng.random() < sunk for _ in range(force[u]))
            self._add(side, city if city.owner == side else self.cities[origin], force)
        return won

    def _casualties(self, units, frac, keys, at_least_one=False):
        lost = {}
        for u in keys:
            n = sum(self.rng.random() < frac for _ in range(units[u]))
            if n:
                units[u] -= n
                lost[u] = n
        if at_least_one and not lost:
            alive = [u for u in keys if units[u]]
            if alive:
                u = max(alive, key=lambda k: units[k])
                units[u] -= 1
                lost[u] = 1
        return lost

    def _battle(self, title, city, a_side, a_units, a_str, d_side, d_units, d_str, keys=LAND_UNITS):
        """Resolve a clash in place and keep a record of it. Returns True if the attacker won."""
        kind = "sea" if keys == ("tri",) else "land"
        record = dict(turn=self.turn, title=title, city=city.id, kind=kind, sides=(a_side, d_side),
                      before=({u: a_units[u] for u in keys}, {u: d_units[u] for u in keys}),
                      strength=(a_str, d_str), walls=city.walls if title == "Assault" else 0,
                      leaders=(self.commanders_at(a_side, city.id, kind), self.commanders_at(d_side, city.id, kind)))
        luck = self.rng.uniform(0.8, 1.2), self.rng.uniform(0.8, 1.2)
        a, d = a_str * luck[0], d_str * luck[1]
        won = a > d
        ratio = max(a, d) / max(min(a, d), 0.01)
        win_frac, lose_frac = min(0.25, 0.2 / ratio), min(0.85, 0.3 + 0.2 * (ratio - 1))
        a_lost = self._casualties(a_units, win_frac if won else lose_frac, keys, at_least_one=not won)
        d_lost = self._casualties(d_units, lose_frac if won else win_frac, keys, at_least_one=won)
        winner, loser = (a_side, d_side) if won else (d_side, a_side)
        beaten = sum((d_lost if won else a_lost).values())
        self._shift_morale(winner, min(2.5, 0.3 * beaten))
        resolve = 0.7 if self.party.get(loser) == "war" else 1.0  # a war party's people shrug off defeats
        self._shift_morale(loser, -min(5, 0.3 + 0.5 * beaten) * resolve)

        def name(s):
            return city.name if s == NEU else s
        self.say(f"{title} of {city.name}: {name(winner)} victorious. {name(a_side)} lost {describe(a_lost)}; "
                 f"{name(d_side)} lost {describe(d_lost)}.", "battle")
        record.update(luck=luck, lost=(a_lost, d_lost), won=won)
        self.battles.append(record)
        for general in self.commanders_at(loser, city.id, kind):  # the beaten general answers for it
            if self.rng.random() < 0.12:
                self.commanders[general].update(status="dead", where=None)
                self.say(f"{general} falls in the fighting at {city.name}.", "battle")
            elif self.rng.random() < (0.25 if loser == ATH else 0.12):
                if loser in self.players:
                    self.trials.append((general, city.name))
                elif self.rng.random() < 0.5:
                    self.resolve_trial(general, defend=False)
        return won

    def _nearest(self, side, city, adj, port=False):
        """Closest friendly city along the given network (a harbour free of enemy ships if port=True)."""
        seen, queue = {city.id}, deque([city.id])
        while queue:
            for m in adj[queue.popleft()]:
                if m in seen:
                    continue
                seen.add(m)
                c = self.cities[m]
                if c.owner == side and (not port or (c.port and c.units[other(side)]["tri"] == 0)):
                    return m
                queue.append(m)
        return None

    def _flee_fleet(self, side, city, trapped=False):
        ships = city.units[side]["tri"]
        if not ships:
            return
        city.units[side]["tri"] = 0
        haven = None if trapped else self._nearest(side, city, self.sea, port=True)
        if trapped:
            self.say(f"{ships} {side} triremes are taken in the harbour of {city.name}.", "battle")
        elif haven:
            self._add(side, self.cities[haven], {"tri": ships})
            self.say(f"The {side} ships escape to {self.cities[haven].name}.")
        else:
            self.say(f"With no friendly harbour left, {ships} {side} triremes are taken.", "battle")

    def _retreat(self, side, city):
        """Beaten troops fall back to friendly ground - by road, or by sea if their ships are at hand."""
        land = {u: city.units[side][u] for u in LAND_UNITS}
        if not any(land.values()):
            return
        origin, by_sea = city.origin[side], False
        near = [n for n in self.land[city.id] if self.cities[n].owner == side]
        if origin in near:
            dest = origin
        elif near:
            dest = max(near, key=lambda n: self.cities[n].land(side))
        elif city.units[side]["tri"]:
            o = self.cities.get(origin)
            safe = o and o.owner == side and o.port and not o.units[other(side)]["tri"]
            dest, by_sea = (origin if safe else self._nearest(side, city, self.sea, port=True)), True
        else:
            dest = None
        for u in LAND_UNITS:
            city.units[side][u] = 0
        city.origin[side] = None
        if dest is None:
            self._shift_morale(side, -3)
            self.say(f"Cut off before {city.name}, the {side} survivors lay down their arms.", "battle")
            self._misfortune(side, city, 0.5, "is taken with his men before")
            return
        for general in self.commanders_at(side, city.id, "land"):
            self.commanders[general]["where"] = dest
        self._add(side, self.cities[dest], land)
        if by_sea:
            self._add(side, self.cities[dest], {"tri": city.units[side]["tri"]})
            city.units[side]["tri"] = 0
        self.say(f"The {side} survivors fall back to {self.cities[dest].name}.")

    def _capture(self, side, city, how):
        old = city.owner
        if old == NEU:
            city.units[NEU] = no_units()
        else:
            for u in LAND_UNITS:
                city.units[old][u] = 0
            self._flee_fleet(old, city, trapped=city.units[side]["tri"] > 0)
            self._shift_morale(old, -1 - city.income / 12)
            self._misfortune(old, city, 0.4, "is killed in the fall of")
        self._shift_morale(side, 0.5 + city.income / 25)
        city.owner, city.loyalty, city.supply, city.origin[side] = side, 50, city.max_supply, None
        self.say(f"{city.name} {how} {side}.", "city")
        self.captures.append((self.turn, city.id, old, side))
        if old != NEU and city.id == CAPITAL[old]:
            self.winner = side
            self.win_reason = f"{city.name} has fallen. {side} is master of Greece."

    def can_assault(self, side, cid):
        c = self.cities[cid]
        return (c.owner != side and c.land(side) > 0 and side not in c.fought
                and (self.at_war or c.owner == NEU))

    def assault(self, side, cid):
        c = self.cities[cid]
        owner = c.owner
        marks = len(self.log), len(self.battles)
        c.fought.add(side)
        att, dfn = self.assault_odds(side, cid)
        won = self._battle("Assault", c, side, c.units[side], att, owner, c.units[owner], dfn)
        for u in LAND_UNITS:
            c.spent[side][u] = c.units[side][u]
        if won or c.land(owner) == 0:
            self._capture(side, c, "is stormed by")
        self._tidy()
        self._record("assault", side, cid, cid, *marks)
        return won

    def can_sally(self, side, cid):
        c = self.cities[cid]
        return c.owner == side and c.land(other(side)) > 0 and c.land(side) > 0 and side not in c.fought

    def sally(self, side, cid):
        c = self.cities[cid]
        marks = len(self.log), len(self.battles)
        c.fought.add(side)
        won = self._relieve(side, c, "Sortie")
        for u in LAND_UNITS:
            c.spent[side][u] = c.units[side][u]
        self._tidy()
        self._record("sortie", side, cid, cid, *marks)
        return won

    # ---- peace and war ------------------------------------------------------------------

    def begin_truce(self, turns):
        self.truce_until = self.turn + turns
        for c in self.cities.values():
            for side in SIDES:
                if c.owner == other(side) and any(c.units[side].values()):
                    self._send_home(side, c)

    def conquests(self, side):
        """Cities this side holds that began the war on the other side."""
        return [c for c in self.cities.values() if c.owner == side and c.home == other(side)]

    def peace_appeal(self, side, terms, proposer):
        """How much `side` likes a peace on these terms; at 10 or more it will swear to it."""
        foe = other(side)
        want = 50 - self.morale[side]                           # a weary people wants peace
        want += 0.25 * (self.score(foe) - self.score(side))     # and so does a side that is losing
        if terms == "restore":
            want += 12 * (len(self.conquests(foe)) - len(self.conquests(side)))
        if terms in ("pay", "demand"):
            payer = proposer if terms == "pay" else other(proposer)
            want += -25 if payer == side else 20
        want += 10 if self.party[side] == "peace" else -10      # who holds the floor at home
        if self.party[proposer] == "peace" and proposer != side:
            want += 8                                            # known friends of peace are believed
        return want

    def can_offer_peace(self, side, terms="as_is"):
        if not self.at_war:
            return False, "You are at peace already."
        if self.turn - self.last_offer.get(side, -99) < 3:
            return False, "Your heralds have only just come back. Wait a year before sending them again."
        if terms == "pay" and self.treasury[side] < INDEMNITY:
            return False, "Not enough silver."
        return True, ""

    def answer_offer(self, proposer, terms, accept):
        """The other player's reply to terms of peace (two-player games)."""
        self.offers = [o for o in self.offers if o != (proposer, terms)]
        payer = proposer if terms == "pay" else other(proposer) if terms == "demand" else None
        if not accept or not self.at_war or (payer and self.treasury[payer] < INDEMNITY):
            self.say(f"{other(proposer)} rejects {proposer}'s terms of peace.", "event")
            return False
        self.make_peace(terms, payer)
        return True

    def offer_peace(self, side, terms):
        """`side` proposes peace to its enemy, who weighs the terms. Returns True if it is accepted,
        False if refused, None if the enemy is another player who will answer on their own turn."""
        foe = other(side)
        self.last_offer[side] = self.turn
        if foe in self.players:
            self.offers.append((side, terms))
            return None
        payer = side if terms == "pay" else foe if terms == "demand" else None
        appeal = self.peace_appeal(foe, terms, side) + self.rng.uniform(-5, 5)
        if appeal < 10 or (payer == foe and self.treasury[foe] < INDEMNITY):
            self.say(f"{foe} rejects {side}'s terms of peace.", "event")
            return False
        self.make_peace(terms, payer)
        return True

    def ai_sues_for_peace(self, side):
        """Does this (AI) side open talks this season? Returns the terms it offers, or None."""
        if not self.at_war or self.turn - self.last_offer.get(side, -99) < 6:
            return None
        appeal = self.peace_appeal(side, "as_is", side)
        if appeal < 25:
            return None
        self.last_offer[side] = self.turn
        return "pay" if appeal >= 45 and self.treasury[side] >= INDEMNITY else "as_is"

    def make_peace(self, terms, payer=None, turns=PEACE_TURNS):
        if payer:
            self.treasury[payer] -= INDEMNITY
            self.treasury[other(payer)] += INDEMNITY
        if terms == "restore":
            for c in self.cities.values():
                if c.home in SIDES and c.owner == other(c.home):
                    holder, c.owner = c.owner, c.home
                    self._send_home(holder, c)
                    c.loyalty, c.supply = 60, c.max_supply
        self.begin_truce(turns)
        for side in SIDES:  # a war party that makes peace has betrayed its own promises
            if self.party[side] == "war":
                self._shift_morale(side, -4)
        until = f"{'summer' if self.truce_until % 2 == 0 else 'winter'} {431 - self.truce_until // 2} BC"
        self.say(f"Peace is sworn between Athens and Sparta, to last until {until}.", "event")

    def break_truce(self, side):
        self.truce_until = None
        self._shift_morale(side, -8)
        self._shift_morale(other(side), 4)
        self.say(f"{side} breaks the peace! The war resumes.", "event")

    def _send_home(self, side, c):
        land = {u: c.units[side][u] for u in LAND_UNITS}
        ships = c.units[side]["tri"]
        c.units[side], c.origin[side] = no_units(), None
        port = self._nearest(side, c, self.sea, port=True)
        home = self._nearest(side, c, self.land) or port or CAPITAL[side]
        self._add(side, self.cities[home], land, spent=False)
        if ships and port:
            self._add(side, self.cities[port], {"tri": ships}, spent=False)

    # ---- the turn -----------------------------------------------------------------------

    def end_turn(self, side):
        """Close a side's season: its armies on hostile ground ravage the land and tighten their sieges."""
        for c in list(self.cities.values()):
            owner = c.owner
            if owner == side or not c.land(side) or self.winner:
                continue
            c.devastated = 2
            if owner != NEU:
                hurt = 0.6 if c.capital else 0.4
                if events.has_leader(self, owner, "steadfast"):
                    hurt *= 0.5
                self._shift_morale(owner, -hurt)
                if c.id == "athens":
                    self.flags.add("attica_ravaged")
            if self.invested(side, c):
                c.supply -= 1
                if c.supply <= 0:
                    mark = len(self.log)
                    self._capture(side, c, "is starved into surrender by")
                    self._record("siege", side, c.id, c.id, mark, len(self.battles))
            elif not self.summer and not (c.id == "athens" and "decelea" in self.flags):
                lost = self._casualties(c.units[side], 0.25, LAND_UNITS)
                if lost:
                    self.say(f"Winter thins the {side} army camped before {c.name}: {describe(lost)} lost.", "battle")
        self._tidy()
        self.observe(side)

    def start_round(self):
        """Open the next season for both sides: supplies, income, loyalty, and the slow pressures of the war."""
        if self.check_victory():
            return
        if self.turn >= LAST_TURN:
            a, s = self.score(ATH), self.score(SPA)
            need = scenarios.TARGET.get(self.scenario)
            if need:  # a start so late that Athens is judged against her real fate, not against Sparta
                self.winner = ATH if a >= need else SPA
                self.win_reason = f"The war ends with Athens unconquered and her standing at {a}. " + (
                    "She has outlasted the war that destroyed her." if a >= need else
                    f"Too little of her empire is left (she needed {need}): Sparta has won.")
            else:
                self.winner = ATH if a >= s else SPA
                self.win_reason = (f"After twenty-seven years the exhausted cities make peace. "
                                   f"{self.winner} emerges the stronger (standing {a} to {s}).")
            return
        self.turn += 1
        for c in self.cities.values():
            c.spent = {s: no_units() for s in SIDES}
            c.recruited, c.built, c.fought, c.envoys, c.funded = 0, False, set(), set(), set()
            c.devastated = max(0, c.devastated - 1)
            if c.supply < c.max_supply and not any(c.land(s) for s in SIDES if s != c.owner):
                c.supply += 1
            for s in SIDES:  # goodwill bought with silver fades
                c.favor[s] -= (c.favor[s] > c.base_favor[s]) - (c.favor[s] < c.base_favor[s])
        self.embassies = set()
        for s in SIDES:  # the King's memory of gifts is short
            self.persia[s] -= self.persia[s] > 15
        if self.truce_until is not None:
            if self.turn >= self.truce_until:
                self.truce_until = None
                self.say("The peace collapses: Athens and Sparta are openly at war again.", "event")
            else:
                for s in SIDES:
                    self._shift_morale(s, 1.5)
        for side in SIDES:
            self._economy(side)
            self._loyalty(side)
        if self.grain_cut():
            self._shift_morale(ATH, -1)
        if self.helot_unrest():
            self._shift_morale(SPA, -0.5)
        for side in SIDES:  # a people does not stay broken for ever
            if self.morale[side] < 50:
                self._shift_morale(side, 0.5)
            if self.party[side] == "peace":
                self._shift_morale(side, 0.5)
            elif self.morale[side] < 25 and self.can_change_party(side)[0]:
                self.change_party(side, forced=True)  # the people turn on the men who promised victory
        self._commander_calendar()
        self._settle_commanders()
        self._chronicle()
        self.check_victory()

    def check_victory(self):
        for side in SIDES:
            if not self.winner and self.morale[side] <= 0:
                self.winner = other(side)
                self.win_reason = f"{side} has lost the will to fight and sues for peace."
        return self.winner

    # ---- historical events --------------------------------------------------------------

    def due_events(self):
        return [e for e in events.EVENTS
                if e.turn in (self.turn, None) and e.id not in self.fired and (e.cond is None or e.cond(self))]

    def human_decides(self, ev):
        return ev.side in (None, "both", self.human)

    def resolve_event(self, ev, choice=None):
        """Apply an event option (the AI's pick if no choice is given). Returns the outcome text."""
        self.fired.add(ev.id)
        if choice is None:
            choice = ev.ai(self) if ev.ai else 0
        result = ev.options[choice][1](self)
        self.say(f"{ev.title}. {result}", "event")
        return result
