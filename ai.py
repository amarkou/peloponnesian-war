"""The opponent. It plays either side through the same Game calls the player uses: no bonus units,
no free moves, and under the same fog of war. Where it cannot see a city it plans from what it last
saw there (Game.memory). The same planning serves the player as an advisor (advise)."""
import pickle
from collections import deque

from game import LAST_TURN
from world import (ARGOS_TREATY_TURN, ATH, CAPITAL, GOODS, GRAIN_MARKET, LAND_UNITS, NEU, PERSIA_OPENS, SPA,
                   TRADE_RATE, UNITS, no_units, other)

GRAIN_GATES = ("byzantium", "sestos", "lemnos")  # every grain ship bound for Athens passes these
# how much stronger than the enemy it wants to be before it commits
EDGE = dict(field=1.25, siege=1.2, assault=1.35, storm=1.3, sortie=1.25, relief=1.15, sea=1.2, blockade=1.35)


# every order it can give, by the name of the Game call
ORDERS = ("change_party", "sally", "assault", "break_out", "move", "recruit", "build", "envoy", "embassy", "fund")


class _Advice(Exception):
    """Raised by a trial war in place of carrying out an order: (order, arguments)."""


def advise(g, side):
    """The order the computer would give first in this side's place, as (order, arguments), or None
    if it would give none. It is worked out on a copy of the war, with only what this side can see
    or remembers, and stops before the order is carried out: nothing changes and no dice are thrown."""
    trial = pickle.loads(pickle.dumps(g))

    def stop(name):
        def order(*args):
            raise _Advice(name, args)
        return order
    for name in ORDERS:
        setattr(trial, name, stop(name))
    try:
        take_turn(trial, side)
    except _Advice as first:
        return first.args
    return None


def take_turn(g, side):
    g.observe(side)
    subjects = [c for c in g.cities.values() if c.owner == side and not c.capital]
    g.heavy_tribute[side] = g.treasury[side] < 150 or (
        g.treasury[side] < 400 and all(c.loyalty >= 60 for c in subjects))
    want = "war" if g.morale[side] >= 45 else "peace"  # the home councils follow the mood
    if g.party[side] != want and g.can_change_party(side)[0]:
        g.change_party(side)
    for step in (_sicily, _sieges, _fleets, _armies, _recruit, _build, _envoys, _politics):
        if not g.winner:
            step(g, side)
    g.observe(side)


# ---- what it knows ------------------------------------------------------------------------

def _foe(g, side, c):
    """The enemy's units at a city as this side believes them to be: seen now, or as last seen."""
    return c.units[other(side)] if g.sees(side, c) else g.memory[side][c.id]


def _holders(g, side, c):
    """The units defending a city that is not ours (a neutral's militia is common knowledge)."""
    return c.units[NEU] if c.owner == NEU else _foe(g, side, c)


def _foe_totals(g, side):
    total = no_units()
    for c in g.cities.values():
        total = _joined(total, _foe(g, side, c))
    return total


# ---- judging the map ----------------------------------------------------------------------

def _worth(c):
    return c.income + (150 if c.capital else 0) + 25 * len(GOODS.get(c.id, ()))


def _vital(g, side, c):
    """Cities worth a proper garrison: mines, timber, and the gates of our own grain route."""
    return c.id in GOODS or (c.id in GRAIN_GATES and g.cities[GRAIN_MARKET].owner == side)


def _station_value(g, side, m):
    """What a squadron is worth lying off enemy port m: the trade it stops, and the grain."""
    enemy = other(side)
    partners = [g.cities[p] for p in g.sea[m.id] if not g.cities[p].units[side]["tri"]]
    cut = m.income * TRADE_RATE * sum(not (p.owner == side and g.at_war) for p in partners)
    cut += sum(p.income * TRADE_RATE for p in partners if p.owner == enemy)
    grain = m.id in GRAIN_GATES and g.cities[GRAIN_MARKET].owner == enemy
    return 1 + cut / 6 + (6 if grain else 0) + 1.5 * _foe(g, side, m)["tri"]  # ships kept bottled up


def _within(g, start, adj, hops):
    seen, queue = {start: 0}, deque([start])
    while queue:
        n = queue.popleft()
        if seen[n] < hops:
            for m in adj[n]:
                if m not in seen:
                    seen[m] = seen[n] + 1
                    queue.append(m)
    return seen


def _threat(g, side, c, ignore=None):
    """Enemy land strength that could stand before this city next season."""
    enemy = other(side)
    total = g.land_strength(enemy, _foe(g, side, c))
    for n in g.land[c.id]:
        if n != ignore:
            total += g.land_strength(enemy, _foe(g, side, g.cities[n]))
    if c.port and (c.capital or c.income >= 30 or c.units[side]["tri"] >= 3 or _vital(g, side, c)):
        landing = 0.0  # a fleet can put two units per squadron ashore
        for n in _within(g, c.id, g.sea, 3):
            u = _foe(g, side, g.cities[n])
            men = sum(u[k] for k in LAND_UNITS)
            if n != c.id and u["tri"] and men:
                landing = max(landing, g.land_strength(enemy, u) * min(1, 2 * u["tri"] / men))
        total += 0.6 * landing
    return total


def _need(g, side, c, ignore=None):
    """Open-field strength the garrison should keep: enough that its walls cannot be stormed."""
    if c.capital:  # the home army is sized against the enemy's whole field force, not just who is near today
        foe = g.land_strength(other(side), _foe_totals(g, side))
        floor = max(12.0, 0.6 * foe / (1 + c.walls)) if c.walls else max(20.0, 0.25 * foe)
    elif _vital(g, side, c):
        floor = 6.0
    else:
        floor = 3.0 if c.income >= 30 or c.units[side]["tri"] >= 3 else 1.0
    return max(floor, 1.2 * _threat(g, side, c, ignore) / (1 + c.walls))


def _spare(g, side, c, limit=None, ignore=None):
    """Ready land units that can leave while the garrison still meets its need."""
    send, left, ready = no_units(), dict(c.units[side]), g.ready(side, c)
    keep = _need(g, side, c, ignore) if c.owner == side else 0
    for u in ("hop", "cav", "pel"):
        for _ in range(ready[u]):
            if limit is not None and sum(send.values()) >= limit:
                return send
            left[u] -= 1
            if g.land_strength(side, left) < keep:
                left[u] += 1
                break
            send[u] += 1
    return send


def _joined(a, b):
    return {u: a[u] + b[u] for u in a}


def _attack_score(g, side, m, force):
    """How attractive is it to put `force` before city m (the enemy's, or a neutral's)? 0 means don't."""
    owner, holders = m.owner, _holders(g, side, m)
    total = _joined(m.units[side], force)
    att, dfn = g.land_strength(side, total), g.land_strength(owner, holders)
    relief = sum(g.land_strength(owner, _foe(g, side, g.cities[n])) for n in g.land[m.id]
                 if g.cities[n].owner == owner and owner != NEU)
    if relief >= 1.5 * att:
        return 0  # we would be thrown straight back out
    if m.walls == 0:
        return 6 + _worth(m) / 10 if att >= EDGE["field"] * dfn else 0
    if g.land_strength(side, total, "assault") >= EDGE["assault"] * g.land_strength(owner, holders, "walls", m.walls):
        return 7 + _worth(m) / 10
    if att < EDGE["siege"] * dfn:
        return 0
    if not m.port or m.units[side]["tri"] or force["tri"]:
        return 5 + _worth(m) / 12          # a siege that can starve the city
    return 2 + _worth(m) / 100 if g.summer and owner != NEU else 0  # a summer of ravaging


def _fair_game(g, side, m):
    """May this city be attacked? The enemy's in wartime. A neutral only while the great war sleeps,
    and only if it is no friend of ours (so Athens falls on Melos, and Sparta on Argos, during a peace)."""
    if m.owner == other(side):
        return g.at_war
    return (m.owner == NEU and not g.at_war and m.favor[side] < 40 and m.id != "syracuse"
            and not (m.id == "argos" and g.turn < ARGOS_TREATY_TURN))


def _target_score(g, side, m, force):
    """Enemy cities first: a neutral is worth half as much, and never a mere raid."""
    score = _attack_score(g, side, m, force)
    return score if m.owner != NEU else 0.5 * score


def _storm_if_ripe(g, side, cid):
    if g.can_assault(side, cid):
        att, dfn = g.assault_odds(side, cid)
        if att >= EDGE["storm"] * dfn:
            g.assault(side, cid)


# ---- armies already in the field ----------------------------------------------------------

def _sicily(g, side):
    """Athens, having voted the expedition, lands her armada before neutral Syracuse and lays siege."""
    syr, base = g.cities["syracuse"], g.cities["catana"]
    if side != ATH or "sicily_voted" not in g.flags or syr.owner != NEU or base.owner != side:
        return
    ready = g.ready(side, base)
    force = {u: ready[u] if u in ("hop", "cav", "tri") else 0 for u in ready}
    men = force["hop"] + force["cav"]
    if (0 < men <= 2 * force["tri"]
            and 1.1 * g.land_strength(side, _joined(syr.units[side], force)) > g.land_strength(NEU, syr.units[NEU])
            and "syracuse" in g.destinations(side, base.id, force)):
        g.move(side, base.id, "syracuse", force)


def _sieges(g, side):
    enemy = other(side)
    for c in g.cities.values():  # a garrison strong enough to break its besiegers marches out
        if g.can_sally(side, c.id) and (g.land_strength(side, c.units[side])
                                        >= EDGE["sortie"] * g.land_strength(enemy, c.units[enemy])):
            g.sally(side, c.id)
    for c in list(g.cities.values()):
        if c.owner == side or not c.land(side):
            continue
        owner = c.owner
        _storm_if_ripe(g, side, c.id)
        if c.owner == side or not c.land(side):
            continue
        mine, theirs = g.land_strength(side, c.units[side]), g.land_strength(owner, c.units[owner])
        relief = sum(g.land_strength(owner, _foe(g, side, g.cities[n])) for n in g.land[c.id]
                     if g.cities[n].owner == owner and owner != NEU)
        wintering = (not g.summer and not g.invested(side, c)
                     and not (c.id == "athens" and "decelea" in g.flags))
        if mine < 0.8 * theirs or mine < 0.6 * (theirs + relief) or wintering:
            _go_home(g, side, c)


def _go_home(g, side, c):
    ready = g.ready(side, c)
    sel = {u: ready[u] if u in LAND_UNITS else 0 for u in ready}
    if not any(sel.values()):
        return
    safe = [d for d, hostile in g.destinations(side, c.id, sel).items() if not hostile]
    if not safe and ready["tri"]:
        sel["tri"] = ready["tri"]
        safe = [d for d, hostile in g.destinations(side, c.id, sel).items() if not hostile]
    if safe:
        home = c.origin[side] if c.origin[side] in safe else max(safe, key=lambda d: _worth(g.cities[d]))
        g.move(side, c.id, home, sel)


# ---- the fleet ----------------------------------------------------------------------------

def _shipyards(g, side):
    """Harbours to build the fleet in: the capital if it has one, else those with the best way out to sea."""
    enemy = other(side)
    cap = g.cities[CAPITAL[side]]
    if cap.port and cap.owner == side:
        return [cap]

    def reach(c):  # enemy harbours a fleet based here could get at without fighting its way through
        seen, queue, found = {c.id}, deque([(c.id, 0)]), 0
        while queue:
            n, dist = queue.popleft()
            if dist == 3 or (n != c.id and _foe(g, side, g.cities[n])["tri"]):
                continue
            for m in g.sea[n]:
                if m not in seen:
                    seen.add(m)
                    queue.append((m, dist + 1))
                    found += g.cities[m].owner == enemy
        return found
    ports = [c for c in g.cities.values() if c.owner == side and c.port]
    return sorted(ports, key=lambda c: (-reach(c), -c.units[side]["tri"], -c.income))[:2]


def _fleets(g, side):
    enemy = other(side)
    for c in g.cities.values():  # row out against blockaders we can beat
        if g.can_break_out(side, c.id) and (g.naval_strength(side, c.units[side]["tri"])
                                            >= EDGE["sortie"] * g.naval_strength(enemy, c.units[enemy]["tri"])):
            g.break_out(side, c.id)
    cap = g.cities[CAPITAL[side]]
    sea_power = cap.port and cap.owner == side
    guard = max(3, _foe_totals(g, side)["tri"] // 2) if sea_power else 0  # the home fleet
    # if the capital's harbour is blockaded, scattered squadrons gather at the nearest free port
    crisis = sea_power and cap.units[enemy]["tri"] > 0
    to_muster = {}
    if crisis:
        from_cap = _within(g, cap.id, g.sea, 99)
        havens = [c for c in g.cities.values() if c.owner == side and c.port and c is not cap
                  and not c.units[enemy]["tri"] and c.id in from_cap]
        if havens:
            muster = min(havens, key=lambda c: (from_cap[c.id], -c.units[side]["tri"]))
            to_muster = _within(g, muster.id, g.sea, 99)
    for c in list(g.cities.values()):
        ships = g.ready(side, c)["tri"]
        if c is cap:
            ships -= guard
        if ships <= 0:
            continue
        fleet = no_units()
        fleet["tri"] = ships
        troops = _spare(g, side, c, limit=2 * ships) if c.owner == side else no_units()
        # what the squadron is worth where it already is: a blockade, or a siege it completes
        best, best_score = None, 0.0
        if c.owner == enemy and not crisis:
            best_score = _station_value(g, side, c) + (20 if c.land(side) else 0)
        elif c.owner == NEU and c.land(side):
            best_score = 20  # our army is besieging this neutral city and needs the ships offshore
        for cid in g.destinations(side, c.id, fleet):
            m = g.cities[cid]
            foe = _foe(g, side, m)["tri"]
            score, sel = 0.0, fleet
            if foe:
                mine = g.naval_strength(side, ships + m.units[side]["tri"])
                theirs = g.naval_strength(enemy, foe)
                if not g.at_war:
                    continue
                if m.owner == enemy and theirs * 1.15 < mine:  # they will stay in harbour
                    if mine < EDGE["blockade"] * theirs:
                        continue  # a blockade they could break
                elif mine >= EDGE["sea"] * theirs * (1.15 if m.owner == enemy else 1):
                    score = 6 + 2 * foe + (6 if m.owner == side else 0) + (10 if m is cap else 0)
                    if m.id in GRAIN_GATES and g.cities[GRAIN_MARKET].owner == side:
                        score += 8  # they are sitting on our grain route
                else:
                    continue
            elif crisis and to_muster.get(cid, 99) < to_muster.get(c.id, 99):
                score = 5 + to_muster[c.id] - to_muster[cid]
            if m.owner != side and _fair_game(g, side, m) and not crisis:
                if m.owner == enemy and not m.units[side]["tri"]:
                    score += _station_value(g, side, m) + (9 if m.land(side) else 0)  # blockade, or seal a siege
                with_troops = _joined(fleet, troops)
                landing = _target_score(g, side, m, with_troops) if any(troops.values()) else 0
                if landing:
                    score, sel = score + landing, with_troops
            elif m.owner == side:
                besiegers = g.land_strength(enemy, m.units[enemy])
                with_troops = _joined(fleet, troops)
                if besiegers and g.land_strength(side, _joined(m.units[side], troops)) >= EDGE["relief"] * besiegers:
                    score, sel = score + 10, with_troops
                elif not besiegers and any(troops.values()) and \
                        g.land_strength(side, m.units[side]) < _need(g, side, m):
                    score, sel = score + 3 + _worth(m) / 20, with_troops
                if m is cap and not foe and m.units[side]["tri"] < guard:
                    score += 5  # the home fleet is under strength
            if score > best_score:
                best, best_score = (cid, sel), score
        if best:
            g.move(side, c.id, *best)
            _storm_if_ripe(g, side, best[0])


# ---- the army -----------------------------------------------------------------------------

def _friendly_roads(g, side, start):
    """Road distance from `start` to every city reachable through friendly territory."""
    dist, queue = {start: 0}, deque([start])
    while queue:
        n = queue.popleft()
        for m in g.land[n]:
            if m not in dist and g.cities[m].owner == side:
                dist[m] = dist[n] + 1
                queue.append(m)
    return dist


def _rally_point(g, side):
    """Where the field army should gather: beside the best objective its combined strength could take,
    or failing that the friendly city nearest the enemy capital."""
    enemy = other(side)
    best, best_score = None, 0.0
    spare = {c.id: _spare(g, side, c) for c in g.cities.values() if c.owner == side}
    for target in g.cities.values():
        staging = [g.cities[n] for n in g.land[target.id] if g.cities[n].owner == side]
        if target.owner == side or not staging or not _fair_game(g, side, target):
            continue
        camp = max(staging, key=lambda c: c.land(side))
        force = no_units()
        for cid in _friendly_roads(g, side, camp.id):
            force = _joined(force, spare[cid])
        score = _target_score(g, side, target, force)
        if score > best_score:
            best, best_score = camp, score
    if best:
        return best
    dist = _within(g, CAPITAL[enemy], g.land, 99)
    mine = [c for c in g.cities.values() if c.owner == side and c.id in dist]
    return min(mine, key=lambda c: (dist[c.id], -c.land(side))) if mine else None


def _armies(g, side):
    enemy = other(side)
    rally = _rally_point(g, side)
    toward = _friendly_roads(g, side, rally.id) if rally else {}
    # cities short of their garrison pull spare troops toward them; the capital comes first
    short = [c.id for c in g.cities.values() if c.owner == side
             and g.land_strength(side, c.units[side]) < _need(g, side, c) - 1]
    to_short = {cid: 0 for cid in ([CAPITAL[side]] if CAPITAL[side] in short else short)}
    queue = deque(to_short)
    while queue:
        n = queue.popleft()
        for m in g.land[n]:
            if m not in to_short and g.cities[m].owner == side:
                to_short[m] = to_short[n] + 1
                queue.append(m)
    for c in list(g.cities.values()):
        if c.owner != side:
            continue
        ready = g.ready(side, c)
        everyone = {u: ready[u] if u in LAND_UNITS else 0 for u in ready}
        if not any(everyone.values()):
            continue
        best, best_score = None, 0.0
        for cid in g.destinations(side, c.id, everyone):
            m = g.cities[cid]
            # an attack on a neighbour removes that neighbour's threat, so more men can go
            send = _spare(g, side, c, ignore=cid if m.owner == enemy else None)
            if not any(send.values()):
                continue
            score = 0.0
            if m.owner == side:
                besiegers = g.land_strength(enemy, m.units[enemy])
                if besiegers:
                    if g.land_strength(side, _joined(m.units[side], send)) >= EDGE["relief"] * besiegers:
                        score = 12
                elif to_short.get(cid, 99) < to_short.get(c.id, 99):
                    score = 4
                elif toward.get(cid, 99) < toward.get(c.id, 99):
                    score = 1
            elif _fair_game(g, side, m):
                score = _target_score(g, side, m, send)
            if score > best_score:
                best, best_score = (cid, send), score
        if best:
            g.move(side, c.id, *best)
            _storm_if_ripe(g, side, best[0])


# ---- spending -----------------------------------------------------------------------------

def _affordable(g, side, c, u, urgent=False):
    """Can we pay for this unit now and keep paying for it? Urgent levies only need the silver."""
    if not g.can_recruit(side, c.id, u)[0]:
        return False
    if urgent:
        return True
    left = g.treasury[side] - g.recruit_cost(side, c, u)
    heavy, g.heavy_tribute[side] = g.heavy_tribute[side], False  # budget on ordinary tribute
    income = g.income(side)
    g.heavy_tribute[side] = heavy
    upkeep = UNITS[u]["upkeep"] * (0.5 if side == SPA and u != "tri" else 1)
    net = 0.9 * income - g.upkeep(side) - upkeep
    return left >= max(100, 0.6 * income) and (net >= 0 or left >= -net * (LAST_TURN - g.turn + 1))


def _recruit(g, side):
    owned = sorted((c for c in g.cities.values() if c.owner == side), key=lambda c: -_worth(c))
    for c in owned:  # hold what is threatened or restless
        short = _need(g, side, c) - g.land_strength(side, c.units[side])
        while short > 0 and _affordable(g, side, c, "hop", urgent=c.capital):
            g.recruit(side, c.id, "hop")
            short -= 3.5
        if not c.capital and c.loyalty < 45 and c.land(side) < 2 and _affordable(g, side, c, "pel"):
            g.recruit(side, c.id, "pel")
    mine, theirs = g.totals(side)["tri"], _foe_totals(g, side)["tri"]
    if side == ATH:
        want = max(20, 1.3 * theirs)
    else:
        want = 0.9 * theirs if g.persian_tier(side) == 2 or g.treasury[side] > 700 else 0
    if g.treasury[side] > 1200:  # silver lying idle wins nothing
        want = min(40, max(want, mine) + 4)
    for yard in _shipyards(g, side):
        while mine < want and _affordable(g, side, yard, "tri"):
            g.recruit(side, yard.id, "tri")
            mine += 1
    rally = _rally_point(g, side)
    for c in ([rally] if rally else []) + owned[:3]:  # then build up the field army
        while _affordable(g, side, c, "hop"):
            g.recruit(side, c.id, "hop")


def _build(g, side):
    owned = [c for c in g.cities.values() if c.owner == side]
    for _ in range(3 if g.treasury[side] > 1200 else 1):
        if g.treasury[side] < (600 if side == ATH else 400) or g.income(side) - g.upkeep(side) < 20:
            return
        exposed = [c for c in owned if c.walls < 2 and g.can_build(side, c.id, "walls")[0]
                   and _threat(g, side, c) > 12]
        rich = [c for c in owned if g.can_build(side, c.id, "agora")[0] and c.income >= 30]
        if exposed:
            g.build(side, max(exposed, key=lambda c: _threat(g, side, c)).id, "walls")
        elif rich:
            g.build(side, max(rich, key=lambda c: c.income).id, "agora")


def _envoys(g, side):
    if g.treasury[side] < 800:
        return
    open_to_us = [c for c in g.cities.values() if c.owner == NEU and g.can_envoy(side, c.id)[0]
                  and c.base_favor[side] >= 25  # court natural friends, not the enemy's
                  and not (c.id == "argos" and c.favor[side] >= 90)]
    if open_to_us:
        g.envoy(side, max(open_to_us, key=lambda c: c.favor[side] + c.income).id)


def _politics(g, side):
    """Silver as a weapon: the King's goodwill, and the factions inside the cities."""
    enemy = other(side)
    courting = g.turn >= PERSIA_OPENS - 2 and g.persia[side] < 74
    if courting and g.treasury[side] >= (300 if side == SPA else 600) and g.can_embassy(side)[0]:
        g.embassy(side)
    for _ in range(3 if g.treasury[side] > 1200 else 1):
        if g.treasury[side] < 500:
            return
        shaky = [c for c in g.cities.values() if c.owner == side and c.loyalty < 50 and g.can_fund(side, c.id)[0]]
        ripe = [c for c in g.cities.values() if c.owner == enemy and c.loyalty < 60
                and sum(_foe(g, side, c)[u] for u in LAND_UNITS) < 2 and g.can_fund(side, c.id)[0]]
        if shaky:
            g.fund(side, min(shaky, key=lambda c: c.loyalty).id)
        elif ripe:
            g.fund(side, max(ripe, key=lambda c: _worth(c) / (10 + c.loyalty)).id)
