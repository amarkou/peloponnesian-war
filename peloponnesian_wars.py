"""The Peloponnesian War, 431-404 BC: a turn-based strategy game.

Run:  python peloponnesian_wars.py
This file is only the interface. The rules live in game.py, the opponent in ai.py,
the history in events.py and the map in world.py.
"""
import math
import os
import pickle
import sys

import pygame
import pygame.gfxdraw
from pygame._sdl2.video import WINDOWPOS_CENTERED, Window

import ai
import events
import notes
from scenarios import INTRO, SCENARIOS, TARGET
from sounds import Silent, Sounds
from game import EMBASSY_COST, ENVOY_COST, FUND_COST, INDEMNITY, STASIS, TERMS, Game, describe
from world import (ALL_UNITS, ASIA, ATH, BUILDINGS, CITIES, CRETE, EUBOEA, GOODS, GOODS_TIP, ISLANDS, ISLETS,
                   LAND_EDGES, LAND_UNITS, LAT0, LAT1, LEAGUE, LON0, LON1, MAINLAND, MAP_LABELS, NEU, PARTY,
                   PELOPONNESE, PERSIA_OPENS, PERSIAN_PAY, SARDIS, SEA_EDGES, SIDES, SILVER, SPA, UNITS,
                   no_units, other)

from world import INSET, MINOR, SICILY


def data_dir():
    """Where saved wars are kept: beside the game when it is run from source, but in the user's own
    folder when it runs as a packaged app, which must not write inside itself."""
    if not getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(__file__))
    home = os.path.expanduser("~")
    base = (os.path.join(home, "Library", "Application Support") if sys.platform == "darwin"
            else os.environ.get("APPDATA", home) if sys.platform == "win32"
            else os.path.join(home, ".local", "share"))
    path = os.path.join(base, "Peloponnesian War")
    os.makedirs(path, exist_ok=True)
    return path


W, H, TOP, MAP_W = 1280, 760, 40, 960
INSET_BOX = pygame.Rect(8, 568, 232, 184)  # where the Sicily inset sits on screen
MAP_H, PANEL_X, PANEL_W = H - TOP, MAP_W, W - MAP_W
MAP_RECT = pygame.Rect(0, TOP, MAP_W, MAP_H)
ZOOMS = (1.0, 1.5, 2.0)
SAVE = os.path.join(data_dir(), "savegame.pkl")
SLOTS = 3  # save slots the player can use, besides the autosave
FONTS = "palatino,palatinolinotype,bookantiqua,georgia,timesnewroman,dejavuserif"

SEA, SHALLOW, LAND, COAST = (150, 182, 194), (172, 200, 206), (228, 214, 176), (128, 108, 76)
ROAD, LANE = (160, 128, 86), (236, 244, 246)
INK, PARCH, HALO = (46, 36, 26), (238, 226, 194), (244, 236, 212)
BG, EDGE, TEXT, DIM, GOLD = (36, 30, 26), (96, 80, 56), (236, 226, 204), (168, 156, 134), (220, 182, 88)
BTN, BTN_OFF, WARN, GOOD = (84, 64, 44), (52, 46, 40), (232, 132, 96), (126, 196, 120)
SIDE_COL = {ATH: (40, 88, 170), SPA: (176, 44, 40), NEU: (112, 104, 92)}
SIDE_LIGHT = {ATH: (136, 178, 240), SPA: (240, 128, 116), NEU: (196, 186, 168)}
PERSIA, PERSIA_LIGHT = (116, 58, 136), (206, 160, 226)
GOODS_COL = {"grain": (228, 186, 56), "timber": (48, 112, 60), "silver": (226, 230, 236)}
STONE, TIMBER_BROWN, SAIL = (214, 204, 184), (104, 68, 40), (250, 248, 240)
LOG_COL = {"note": DIM, "battle": (236, 160, 140), "city": GOLD, "event": (160, 200, 232)}
LABEL_SIDE = {  # where each city's name sits relative to its marker (default: right)
    "argos": "b", "cephallenia": "b", "byzantium": "b", "cydonia": "b",
    "thebes": "t", "megara": "t", "naupactus": "t", "delphi": "t", "amphipolis": "t", "samos": "t",
    "mantinea": "l", "sparta": "l", "pylos": "l", "elis": "l", "leucas": "l", "potidaea": "l", "chios": "l",
    "corinth": "l", "sicyon": "l",
    "syracuse": "b", "gela": "b", "catana": "l", "messana": "l", "himera": "t", "segesta": "t",
    "plataea": "l", "tegea": "b",
}
LABEL_ZOOMED = {"megara": "b"}  # better placements once the map is zoomed in and neighbours spread apart
LABEL_DROP = {"corinth": 6, "sicyon": 4}  # nudge a few names clear of their neighbours' badges
LONLAT = {row[0]: (row[2], row[3]) for row in CITIES}
EMPTY = {side: no_units() for side in (ATH, SPA, NEU)}  # the forces of a city shown without any

HELP = [
    ("How to play: the war",
     "Each turn is a season: summer, then winter, from 431 to 404 BC. Take a capital, break the enemy's morale, "
     "or hold the stronger standing when the war ends (standing is the share of your starting wealth you still "
     "hold, plus your morale).\n\n"
     "ORDERS  Click a city, choose how many units to send, then click a ringed city. Troops march one road a "
     "season (cavalry two). Add triremes and the force sails instead: three sea lanes in summer, two in winter, "
     "two land units per squadron. Red rings mean a fight, and you are shown the odds first.\n\n"
     "SIEGES  A walled garrison that is outmatched shuts its gates. Assault at once, or starve it: a city loses "
     "supplies each season it is sealed off, and a port is only sealed if your triremes lie offshore. Armies "
     "camped before a city they cannot seal suffer in winter.\n\n"
     "THE SEA  A weaker fleet stays in its own harbour and is blockaded until it breaks out or the port falls. "
     "Fleets at sea, or off a hostile coast, must fight.\n\n"
     "COMMANDERS  A star on a city marks a commander. He strengthens the army or fleet he is with, and goes "
     "with a force if you name him under 'Led by'. A beaten commander may fall, or be put on trial at home. "
     "Click his name, or History beside a city's name, to read what really happened.\n\n"
     "FOG OF WAR  You see the forces in your own and neutral cities, and in any city next to your troops, ships "
     "or cities. Elsewhere a garrison shows as a question mark.\n\n"
     "THE MAP  Turn the mouse wheel (or press + and -) to zoom; drag with the right mouse button or use the "
     "arrow keys to move around. Small square markers are minor towns: zoom in to see them properly. A ship "
     "beside a city marks a port; walls, towers and a gate show how strongly it is fortified. Space ends the "
     "season, U takes back your last order, Tab jumps to the next force still waiting for orders (marked with a "
     "gold dot), A asks your advisor what to do next, Esc clears the selection, M opens the options (sound "
     "volume and full screen), F switches between a window and the full screen, H shows these pages."),
    ("How to play: empire and politics",
     "TRADE AND GOODS  A port earns 8% more for every sea lane open to a friendly or neutral port; an enemy fleet "
     "at either end closes the lane (drawn red). Grain (gold) must reach Athens by sea from Byzantium, timber "
     "(green) makes triremes a quarter cheaper, and silver mines (white) pay until an enemy army camps outside."
     "\n\n"
     "FACTIONS  In every city democrats favour Athens and oligarchs Sparta. The ruling party's share is the "
     "city's loyalty: garrisons, squadrons and high morale raise it; heavy tribute and enemies at the gates sap "
     "it. Below 40 the city falls into civil strife, below 30 it may change sides. You can fund your party in "
     "your own cities, or in enemy cities your forces are next to. Manpower caps your land units: more cities "
     "mean more men.\n\n"
     "AT HOME  A war party or a peace party leads your councils (the Council button in the overview). The war "
     "party makes units 15% cheaper and steadies the people after a defeat, but making peace costs it 4 morale. "
     "The peace party restores half a point of morale each season and is believed when it offers peace, but "
     "units cost 10% more. If morale falls below 25 the people turn the war party out.\n\n"
     "DIPLOMACY  Envoys win over neutral cities, in Greece and in Sicily. The Diplomacy button offers the enemy "
     "peace on terms. Click Sardis to court the Persian King, who from 412 BC pays silver to whoever holds his "
     "goodwill.\n\n"
     "DIFFICULTY  On Easy the enemy's income is a fifth lower; on Hard it is a quarter higher."),
]


def project(lon, lat):
    if lon < LON0 - 1:  # Sicily lies off the western edge of the map: it has an inset of its own
        lon0, lon1, lat0, lat1 = INSET
        return (INSET_BOX.x + (lon - lon0) / (lon1 - lon0) * INSET_BOX.w,
                INSET_BOX.y + (lat1 - lat) / (lat1 - lat0) * INSET_BOX.h)
    return (lon - LON0) / (LON1 - LON0) * MAP_W, TOP + (LAT1 - lat) / (LAT1 - LAT0) * MAP_H


def curve(points, steps=12):
    """A smooth line through the given points (Catmull-Rom)."""
    if len(points) == 2:
        return points
    pts = [points[0]] + points + [points[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for s in range(steps):
            t = s / steps
            out.append(tuple(0.5 * (2 * p1[k] + (p2[k] - p0[k]) * t
                                    + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t * t
                                    + (3 * p1[k] - p0[k] - 3 * p2[k] + p3[k]) * t ** 3) for k in (0, 1)))
    return out + [points[-1]]


def dashed(surf, color, path, width, dash, gap):
    pen, left = True, dash
    for a, b in zip(path, path[1:]):
        seg = math.dist(a, b)
        at = 0.0
        while seg - at > 1e-6:
            step = min(left, seg - at)
            if pen:
                p = [(a[k] + (b[k] - a[k]) * (at / seg), a[k] + (b[k] - a[k]) * ((at + step) / seg)) for k in (0, 1)]
                pygame.draw.line(surf, color, (p[0][0], p[1][0]), (p[0][1], p[1][1]), width)
            at, left = at + step, left - step
            if left <= 1e-6:
                pen = not pen
                left = dash if pen else gap


def disc(surf, color, pos, radius):
    """A filled circle with a smooth edge."""
    pygame.gfxdraw.filled_circle(surf, pos[0], pos[1], radius, color)
    pygame.gfxdraw.aacircle(surf, pos[0], pos[1], radius, color)


def star(surf, color, cx, cy, r):
    pts = [(cx + (r if i % 2 == 0 else r * 0.45) * math.sin(i * math.pi / 5),
            cy - (r if i % 2 == 0 else r * 0.45) * math.cos(i * math.pi / 5)) for i in range(10)]
    pygame.draw.polygon(surf, color, pts)
    pygame.draw.polygon(surf, INK, pts, 1)


def temple(color, walls, port, capital, size):
    """A small temple in its owner's colour. Fortified cities stand behind a wall (towers at level 2,
    a great gate at level 3), ports have a ship alongside, capitals a gilded roof.
    Drawn at four times its size on a 28 x 24 grid, then scaled down for smooth edges."""
    k = 4 * size
    surf = pygame.Surface((round(28 * k), round(24 * k)), pygame.SRCALPHA)

    def block(x, y, w, h, fill, edge=True):
        if edge:
            pygame.draw.rect(surf, INK, ((x - 0.6) * k, (y - 0.6) * k, (w + 1.2) * k, (h + 1.2) * k))
        pygame.draw.rect(surf, fill, (x * k, y * k, w * k, h * k))

    def shape(points, fill):
        pygame.draw.polygon(surf, fill, [(x * k, y * k) for x, y in points])
    shape([(1.3, 8.5), (12, 0.3), (22.7, 8.5)], INK)                       # pediment
    shape([(3.4, 7.7), (12, 1.9), (20.6, 7.7)], GOLD if capital else color)
    block(3, 8.2, 18, 1.9, color)                                          # entablature
    block(3.6, 10.1, 16.8, 7.2, HALO)                                      # pale cella between the columns
    for x in (4.1, 8.5, 12.9, 17.3):
        block(x, 10.1, 2.4, 7.2, color, edge=False)
    block(3, 17.3, 18, 1.8, color)                                         # steps
    if walls:
        top = 16.6 - 1.3 * walls
        block(0.8, top, 22.4, 22.6 - top, STONE)
        for x in (1.4, 5.9, 10.4, 14.9, 19.4):
            block(x, top - 1.9, 2.6, 2.2, STONE)                           # battlements
        if walls >= 2:
            for x in (0.4, 18.4):
                block(x, top - 3.6, 5.2, 26.2 - top, STONE)                # towers
                block(x - 0.2, top - 5.2, 2.1, 1.9, STONE)
                block(x + 3.3, top - 5.2, 2.1, 1.9, STONE)
        if walls >= 3:
            block(10.2, 18.4, 3.6, 4.2, TIMBER_BROWN)                      # the great gate
    if port:
        shape([(22.8, 12.0), (22.8, 20.6), (28, 20.6)], INK)               # sail
        shape([(23.5, 13.9), (23.5, 19.9), (27, 19.9)], SAIL)
        shape([(19.2, 19.9), (28, 19.9), (26.7, 23.9), (20.7, 23.9)], INK)  # hull
        shape([(20.3, 20.6), (27, 20.6), (26.2, 23.2), (21.2, 23.2)], TIMBER_BROWN)
    return pygame.transform.smoothscale(surf, (round(28 * size), round(24 * size)))


def app_icon(px):
    """The game's own icon, for its window and for the packaged app: its mark on parchment."""
    surf = pygame.Surface((px, px), pygame.SRCALPHA)
    pygame.draw.rect(surf, COAST, surf.get_rect(), border_radius=px // 5)
    pygame.draw.rect(surf, PARCH, surf.get_rect().inflate(-px // 10, -px // 10), border_radius=px // 7)
    art = logo_mark(round(px * 0.8))
    surf.blit(art, art.get_rect(center=(px // 2, px // 2)))
    return surf


def emblem(side, px):
    """Each league's badge. Athens: the owl of Athena with an olive sprig, as on her silver coins.
    Sparta: the lambda, for Lacedaemon, that her hoplites carried on their bronze shields.
    Drawn at four times its size on a 100 x 100 grid, then scaled down for smooth edges."""
    k = px / 25
    surf = pygame.Surface((round(100 * k), round(100 * k)), pygame.SRCALPHA)

    def circle(color, x, y, r):
        pygame.draw.circle(surf, color, (x * k, y * k), r * k)

    def shape(color, points, width=0):
        pygame.draw.polygon(surf, color, [(x * k, y * k) for x, y in points], width)
    circle(INK, 50, 50, 50)
    if side == ATH:
        silver, owl, leaf = (218, 218, 208), (70, 54, 36), (62, 110, 56)
        circle((176, 176, 166), 50, 50, 46.5)
        circle(silver, 50, 50, 43)
        pygame.draw.line(surf, leaf, (15 * k, 46 * k), (23 * k, 24 * k), max(1, round(2 * k)))  # the olive sprig
        shape(leaf, [(22, 27), (13, 28), (17, 34)])
        shape(leaf, [(19, 38), (10, 41), (15, 46)])
        pygame.draw.ellipse(surf, owl, (30 * k, 40 * k, 40 * k, 50 * k))                     # body
        circle(owl, 50, 36, 22)                                                              # head
        for x in (40.5, 59.5):                                                               # the great eyes
            circle((246, 240, 220), x, 35, 9)
            circle(INK, x, 35, 4.2)
        shape(GOLD, [(46, 41), (54, 41), (50, 50)])                                          # beak
        for y, xs in ((59, (42, 50, 58)), (67, (38, 46, 54, 62)), (75, (42, 50, 58))):       # breast feathers
            for x in xs:
                circle(silver, x, y, 1.9)
        for x in (41, 54):                                                                   # feet
            pygame.draw.rect(surf, GOLD, (x * k, 88 * k, 5 * k, 5 * k))
    else:
        crimson = (150, 26, 30)
        circle((146, 104, 44), 50, 50, 46.5)                                                 # the bronze rim
        circle((196, 152, 76), 50, 50, 39)                                                   # and bowl
        arms = [(50, 20), (75, 76), (63, 76), (50, 46), (37, 76), (25, 76)]
        shape(crimson, arms)
        shape(INK, arms, max(1, round(1.2 * k)))
    return pygame.transform.smoothscale(surf, (px, px))


def logo_mark(px):
    """The game's mark: the owl of Athens and the lambda of Sparta, shield against shield, over crossed
    spears. Drawn at four times its size on a 100 x 100 grid, then scaled down for smooth edges."""
    k = px / 25
    surf = pygame.Surface((round(100 * k), round(100 * k)), pygame.SRCALPHA)
    wood, iron, bronze = (168, 124, 72), (210, 212, 214), (196, 152, 76)
    for foot, tip in ((33, 67), (67, 33)):  # each spear runs from its butt-spike at the foot to its head
        length = math.hypot(tip - foot, 96)
        ux, uy = (tip - foot) / length, -96 / length
        for color, outline in (
                (wood, [(5, -1.3), (length - 16, -1.3), (length - 16, 1.3), (5, 1.3)]),
                (iron, [(length - 18, -1.2), (length - 14, -3.9), (length - 9, -3.5), (length, 0),
                        (length - 9, 3.5), (length - 14, 3.9), (length - 18, 1.2)]),
                (bronze, [(0, 0), (6, -1.9), (6, 1.9)])):
            points = [((foot + ux * d - uy * o) * k, (99 + uy * d + ux * o) * k) for d, o in outline]
            pygame.draw.polygon(surf, color, points)
            pygame.draw.polygon(surf, INK, points, max(1, round(0.7 * k)))
    for side, x in ((ATH, 3), (SPA, 43)):
        surf.blit(emblem(side, round(54 * k)), (round(x * k), round(31 * k)))
    return pygame.transform.smoothscale(surf, (px, px))


def logo(height, backdrop=False):
    """The game's logo: its mark beside its name. It is drawn to stand on a dark ground, as in the game;
    with a backdrop it brings that ground with it, for pages that are not the game's own."""
    def line(words, size, color, gap, bold=False, italic=False):
        """A line of text with its letters spaced out, trimmed to the ink."""
        font = pygame.font.SysFont(FONTS, round(height * size), bold, italic)
        letters = [font.render(ch, True, color) for ch in words]
        gap = round(height * gap)
        img = pygame.Surface((sum(ch.get_width() + gap for ch in letters) - gap, font.get_height()), pygame.SRCALPHA)
        x = 0
        for ch in letters:
            img.blit(ch, (x, 0))
            x += ch.get_width() + gap
        return img.subsurface(img.get_bounding_rect())
    mark = logo_mark(height)
    lines = [line("THE", 0.13, TEXT, 0.07), line("PELOPONNESIAN WAR", 0.38, GOLD, 0.02, bold=True),
             line("431 - 404 BC", 0.16, TEXT, 0.025, italic=True)]
    wide, gap = lines[1].get_width(), round(height * 0.085)
    surf = pygame.Surface((height + round(height * 0.2) + wide, height), pygame.SRCALPHA)
    surf.blit(mark, (0, 0))
    x, y = surf.get_width() - wide, (height - sum(img.get_height() for img in lines) - 2 * gap) // 2
    for img in lines:
        at = surf.blit(img, img.get_rect(midtop=(x + wide // 2, y)))
        y += img.get_height() + gap
    for x0, x1 in ((x, at.left - gap), (at.right + gap, x + wide)):  # a rule either side of the years
        pygame.draw.line(surf, (156, 128, 68), (x0, at.centery), (x1, at.centery), max(1, height // 70))
    if not backdrop:
        return surf
    pad = round(height * 0.22)
    panel = pygame.Surface((surf.get_width() + 2 * pad, height + 2 * pad), pygame.SRCALPHA)
    pygame.draw.rect(panel, BG, panel.get_rect(), border_radius=pad)
    pygame.draw.rect(panel, EDGE, panel.get_rect(), max(2, height // 50), border_radius=pad)
    panel.blit(surf, (pad, pad))
    return panel


class CityView:
    """A city as it stood at one moment of a replayed turn: live details, but that moment's owner and units."""

    def __init__(self, city, owner, units):
        self._city, self.owner, self.units = city, owner, units

    def land(self, side):
        return sum(self.units[side][u] for u in LAND_UNITS)

    def __getattr__(self, name):
        return getattr(self._city, name)


def slot_path(slot):
    """Slot 0 is the autosave; the others are the player's own. All live beside the game."""
    return SAVE if slot == 0 else os.path.join(os.path.dirname(SAVE), f"save{slot}.pkl")


def turn_date(turn):
    return f"{'Summer' if turn % 2 == 0 else 'Winter'} {431 - turn // 2} BC"


class App:
    def __init__(self, screen, sounds=None):
        self.screen = screen
        self.sounds = sounds or Silent()
        self.sounded = None  # the dialog whose sound has already been played
        self.undo = []       # the war as it stood before each order that can still be taken back
        # two players on one computer: whose turn is about to begin (shown as a hand-over screen), what each
        # has yet to be shown of the other's moves, the map as each last saw it, and where their news begins
        self.cover, self.pending, self.last_seen, self.seat_marks = None, {}, {}, {}
        self.saves = False   # is there any saved war to load? (refreshed on the title screen)
        self.clock = pygame.time.Clock()
        self._fonts, self._texts, self._wraps, self._icons = {}, {}, {}, {}
        self.pos = {cid: tuple(int(round(v)) for v in project(*ll)) for cid, ll in LONLAT.items()}
        self.master = self.build_map()          # the map, painted once at double size
        self.maps = {}                          # scaled copies, one per zoom level
        self.zoom, self.cam = 1.0, (0.0, 0.0)   # camera: zoom, and the map point shown at the top-left corner
        self.drag = None                        # a right-button drag in progress: [start, camera then, moved]
        self.sardis = tuple(int(round(v)) for v in project(*SARDIS))
        self.lanes = [(a, b, curve([project(*LONLAT[a])] + [project(*v) for v in via] + [project(*LONLAT[b])]))
                      for a, b, via in SEA_EDGES]
        self.g = None
        self.dialogs = []      # queue of dict(title, text, options=[(label, callback)])
        self.buttons = []      # (rect, action, belongs_to_dialog) registered while drawing
        self.in_dialog = False
        self.tip = None
        self.mouse = (0, 0)
        self.selected = None
        self.pick = no_units()
        self.dests = {}
        self.scroll = 0
        self.tick = 0
        self.options = dict(difficulty="normal", fog=True, guide=True, music=1.0, effects=1.0, players=1, start="431")
        self.lead, self.lead_touched = set(), False  # commanders named to go with the force being ordered
        self.play = None    # replay of the enemy's turn on the map
        self.shown = None   # the cities as they stood at the replayed moment (None: as they are now)
        self.guide = None   # which lesson of the guided opening is showing (None: no guide)
        self.guide_met = None  # was that lesson's task already done when it came up? (then it is only read)
        self.did = set()    # things the lessons wait for that leave no trace in the war itself
        self.sliders = []   # (reach, track, option) of each volume bar, registered while drawing
        self.rewind = None  # the whole war replayed from the summary: its frames, and where it has got to
        self.marks = (0, 0)
        self.shade = pygame.Surface((W, H), pygame.SRCALPHA)
        self.shade.fill((14, 11, 9, 160))

    # ---- drawing helpers ----------------------------------------------------------------

    def font(self, size, bold=False, italic=False):
        key = (size, bold, italic)
        if key not in self._fonts:
            self._fonts[key] = pygame.font.SysFont(FONTS, size, bold, italic)
        return self._fonts[key]

    def text(self, s, pos, size=15, color=TEXT, bold=False, italic=False, anchor="topleft", surf=None):
        key = (s, size, color, bold, italic)
        img = self._texts.get(key)
        if img is None:
            if len(self._texts) > 3000:
                self._texts.clear()
            img = self._texts[key] = self.font(size, bold, italic).render(s, True, color)
        rect = img.get_rect(**{anchor: pos})
        (surf or self.screen).blit(img, rect)
        return rect

    def wrap(self, s, size, width, bold=False):
        key = (s, size, width, bold)
        if key not in self._wraps:
            if len(self._wraps) > 3000:
                self._wraps.clear()
            f, lines = self.font(size, bold), []
            for para in s.split("\n"):
                line = ""
                for word in para.split(" "):
                    trial = f"{line} {word}".strip()
                    if not line or f.size(trial)[0] <= width:
                        line = trial
                    else:
                        lines.append(line)
                        line = word
                lines.append(line)
            self._wraps[key] = lines
        return self._wraps[key]

    def paragraph(self, s, x, y, width, size=14, color=TEXT, gap=4):
        for line in self.wrap(s, size, width):
            self.text(line, (x, y), size, color)
            y += size + gap
        return y

    def button(self, rect, label, action, enabled=True, tip=None, size=14, fill=BTN):
        rect = pygame.Rect(rect)
        live = self.in_dialog or not self.dialogs
        over = live and rect.collidepoint(self.mouse)
        color = BTN_OFF if not enabled else tuple(min(255, c + 30) for c in fill) if over else fill
        pygame.draw.rect(self.screen, color, rect, border_radius=5)
        pygame.draw.rect(self.screen, EDGE, rect, 1, border_radius=5)
        self.text(label, rect.center, size, TEXT if enabled else DIM, bold=True, anchor="center")
        if over and tip:
            self.tip = tip
        if enabled:
            self.buttons.append((rect, action, self.in_dialog))

    def link(self, label, pos, size, color, action, tip=None):
        """Text that can be clicked: underlined while the mouse is over it."""
        rect = self.text(label, pos, size, color, bold=True)
        if not self.dialogs and rect.collidepoint(self.mouse):
            pygame.draw.line(self.screen, color, rect.bottomleft, rect.bottomright)
            self.tip = tip
        self.buttons.append((rect, action, False))
        return rect

    def slider(self, key, rect, ink=TEXT):
        """A volume bar for one of the options: click or drag along it, from nothing to full."""
        rect = pygame.Rect(rect)
        level = self.options[key]
        track = pygame.Rect(rect.x + 8, rect.centery - 5, rect.w - 62, 10)
        self.bar(track.x, track.y, track.w, track.h, level, GOLD)
        knob = (round(track.x + level * track.w), track.centery)
        disc(self.screen, INK, knob, 8)
        disc(self.screen, HALO, knob, 6)
        self.text(f"{level:.0%}" if level else "off", (rect.right, rect.y + 5), 14, ink, anchor="topright")
        if self.in_dialog or not self.dialogs:
            self.sliders.append((track.inflate(24, 20), track, key))

    def slide(self, pos):
        """Set a volume bar from a click or a drag on it. True if the mouse was on one."""
        for reach, track, key in self.sliders:
            if reach.collidepoint(pos):
                self.options[key] = round(max(0.0, min(1.0, (pos[0] - track.x) / track.w)), 1)
                return True
        return False

    def bar(self, x, y, w, h, frac, color):
        pygame.draw.rect(self.screen, (20, 16, 14), (x, y, w, h), border_radius=3)
        if frac > 0:
            pygame.draw.rect(self.screen, color, (x, y, max(2, int(w * min(1, frac))), h), border_radius=3)
        pygame.draw.rect(self.screen, EDGE, (x, y, w, h), 1, border_radius=3)

    # ---- the map ------------------------------------------------------------------------

    def build_map(self):
        """Paint the static map once at double size and scale it down for smooth coastlines."""
        k = 2
        surf = pygame.Surface((MAP_W * k, MAP_H * k))
        surf.fill(SEA)

        def at(lonlat):
            x, y = project(*lonlat)
            return x * k, (y - TOP) * k

        isles = [[(lon + rx * math.cos(a / 14 * math.tau), lat + ry * math.sin(a / 14 * math.tau))
                  for a in range(14)] for lon, lat, rx, ry in ISLETS]
        shapes = [[at(p) for p in poly] for poly in [MAINLAND, PELOPONNESE, ASIA, EUBOEA, CRETE] + ISLANDS + isles]
        for pts in shapes:  # pale shallows hugging every coast
            pygame.draw.lines(surf, SHALLOW, True, pts, 16)
            for p in pts:
                pygame.draw.circle(surf, SHALLOW, p, 8)
        for pts in shapes:
            pygame.draw.polygon(surf, LAND, pts)
        for pts in shapes:
            pygame.draw.lines(surf, COAST, True, pts, 2)
        box = pygame.Rect(INSET_BOX.x * k, (INSET_BOX.y - TOP) * k, INSET_BOX.w * k, INSET_BOX.h * k)
        pygame.draw.rect(surf, (138, 170, 184), box)
        surf.set_clip(box)
        isle = [at(p) for p in SICILY]
        pygame.draw.lines(surf, SHALLOW, True, isle, 16)
        pygame.draw.polygon(surf, LAND, isle)
        pygame.draw.lines(surf, COAST, True, isle, 2)
        surf.set_clip(None)
        pygame.draw.rect(surf, COAST, box, 4)
        for a, b, via in SEA_EDGES:
            dashed(surf, LANE, curve([at(LONLAT[a])] + [at(v) for v in via] + [at(LONLAT[b])]), 3, 12, 11)
        for a, b, via in LAND_EDGES:
            pygame.draw.lines(surf, ROAD, False, curve([at(LONLAT[a])] + [at(v) for v in via] + [at(LONLAT[b])]), 5)
        for label, lon, lat, size, kind in MAP_LABELS:
            if kind == "sea":
                self.text(label, at((lon, lat)), size * k, (98, 136, 152), italic=True, anchor="center", surf=surf)
            else:
                spaced = " ".join(label) if label.isupper() else label
                self.text(spaced, at((lon, lat)), size * k, (176, 156, 112), anchor="center", surf=surf)
        self._texts.clear()
        return surf

    def map_at(self, zoom):
        if zoom not in self.maps:
            size = (round(MAP_W * zoom), round(MAP_H * zoom))
            self.maps[zoom] = self.master if zoom == 2 else pygame.transform.smoothscale(self.master, size)
        return self.maps[zoom]

    def scr(self, p):
        """A map position as a screen position, under the current zoom and scroll."""
        return (round((p[0] - self.cam[0]) * self.zoom), round(TOP + (p[1] - TOP - self.cam[1]) * self.zoom))

    def pan_to(self, x, y):
        self.cam = (max(0.0, min(MAP_W - MAP_W / self.zoom, x)), max(0.0, min(MAP_H - MAP_H / self.zoom, y)))

    def step_zoom(self, step, anchor=None):
        """Zoom in or out one level, keeping the map point under `anchor` (a screen position) in place."""
        zoom = ZOOMS[max(0, min(len(ZOOMS) - 1, ZOOMS.index(self.zoom) + step))]
        ax, ay = anchor if anchor and MAP_RECT.collidepoint(anchor) else MAP_RECT.center
        wx, wy = self.cam[0] + ax / self.zoom, self.cam[1] + (ay - TOP) / self.zoom
        self.zoom = zoom
        self.pan_to(wx - ax / zoom, wy - (ay - TOP) / zoom)

    def shown_cities(self):
        if self.rewind:  # the whole war replayed: who held each city that season, and nothing else
            owners = self.rewind["frames"][self.rewind["i"]][1]
            return [CityView(c, owners[c.id], EMPTY) for c in self.g.cities.values()]
        if self.shown is None:
            return list(self.g.cities.values())
        return [CityView(c, *self.shown[c.id]) for c in self.g.cities.values()]

    def city_at(self, pos):
        if not self.g or not MAP_RECT.collidepoint(pos):
            return None
        cid = min(self.pos, key=lambda c: math.dist(self.scr(self.pos[c]), pos))
        reach = 9 if cid in MINOR and self.zoom < 1.5 else 15
        return cid if math.dist(self.scr(self.pos[cid]), pos) <= reach else None

    def badge(self, cx, y, side, land, ships, known=True):
        """Unit counts beside a city: a shield for land units, a hull for triremes ('?' through the fog)."""
        s = self.screen
        parts = [(kind, str(n)) for kind, n in (("land", land), ("sea", ships)) if n] if known else [("fog", "?")]
        widths = [(15 if kind != "fog" else 6) + self.font(11, True).size(t)[0] for kind, t in parts]
        x = cx - (sum(widths) + 2 * (len(parts) - 1)) // 2
        for (kind, t), wd in zip(parts, widths):
            rect = pygame.Rect(x, y, wd, 13)
            pygame.draw.rect(s, SIDE_COL[side], rect, border_radius=4)
            pygame.draw.rect(s, HALO, rect, 1, border_radius=4)
            if kind == "land":
                pygame.draw.circle(s, HALO, (x + 7, y + 6), 3, 1)
            elif kind == "sea":
                pygame.draw.polygon(s, HALO, [(x + 3, y + 6), (x + 11, y + 6), (x + 9, y + 9), (x + 5, y + 9)])
                pygame.draw.line(s, HALO, (x + 7, y + 2), (x + 7, y + 6))
            self.text(t, (x + (12 if kind != "fog" else 3), y), 11, HALO, bold=True)
            x += wd + 2
        return bool(parts)

    def emblem(self, side, px):
        key = ("emblem", side, px)
        if key not in self._icons:
            self._icons[key] = emblem(side, px)
        return self._icons[key]

    def city_icon(self, color, walls, port, capital, size):
        key = (color, walls, port, capital, size)
        if key not in self._icons:
            self._icons[key] = temple(*key)
        return self._icons[key]

    def draw_city(self, c):
        s, g, me = self.screen, self.g, self.g.human
        x, y = self.scr(self.pos[c.id])
        if not MAP_RECT.inflate(90, 90).collidepoint(x, y):
            return
        foes = [sd for sd in SIDES if sd != c.owner and any(c.units[sd].values())]
        besieged = any(c.land(sd) for sd in foes)
        if c.id in MINOR and self.zoom < 1.5:  # a minor town is only a small marker until you zoom in
            if besieged:
                pygame.draw.circle(s, (200, 40, 30), (x, y), 10, 2)
            pygame.draw.rect(s, INK, (x - 5, y - 5, 10, 10), border_radius=2)
            pygame.draw.rect(s, SIDE_COL[c.owner], (x - 4, y - 4, 8, 8), border_radius=2)
            return
        bare = bool(self.rewind)  # the replay of the whole war shows who held each city, not its forces
        known = bare or g.sees(me, c)
        size = 1.15 if c.capital else 0.9 if c.income >= 30 else 0.75
        left, right = round(12.5 * size), round((16.5 if c.port else 12.5) * size)
        up, down = round(12 * size), round(12.5 * size)
        if besieged:
            pygame.draw.circle(s, (200, 40, 30), (x, y), up + 8, 2)
        s.blit(self.city_icon(SIDE_COL[c.owner], c.walls, c.port, c.capital, size),
               (x - round(12 * size), y - round(11.5 * size)))
        for i, good in enumerate(GOODS.get(c.id, ())):
            self.good_icon(good, x - left - 7 - 12 * i, y)
        led = [] if bare else sorted({cm["side"] for cm in g.commanders.values() if cm["status"] == "active"
                                      and cm["where"] == c.id and (known or cm["side"] == me)})
        for i, sd in enumerate(led):  # a star for each side with a commander here: gold for yours
            star(s, GOLD if sd == me else SIDE_LIGHT[sd], x - left + 1 + (2 * left - 2) * i, y - up + 1, 7)
        below = self.badge(x, y + down + 1, c.owner, c.land(c.owner), c.units[c.owner]["tri"], known)
        above = False
        if foes and c.id == "megara" and self.zoom == 1:  # no room above Megara: the badge goes beside it
            self.badge(x + right + 12, y - 6, foes[0], c.land(foes[0]), 0, known)
        elif foes:
            above = self.badge(x, y - up - 15, foes[0], c.land(foes[0]), c.units[foes[0]]["tri"], known)
        if c.active[me] and not self.play and not bare and any(g.ready(me, c).values()):
            disc(s, INK, (x + right, y - up + 1), 6)  # a force of yours here is still waiting for orders
            disc(s, GOLD, (x + right, y - up + 1), 4)
        side = LABEL_SIDE.get(c.id, "r")
        if self.zoom > 1:
            side = LABEL_ZOOMED.get(c.id, side)
        y += LABEL_DROP.get(c.id, 0)
        where, anchor = {"r": ((x + right + 2, y), "midleft"), "l": ((x - left - 2, y), "midright"),
                         "t": ((x, y - up - (15 if above else 0)), "midbottom"),
                         "b": ((x, y + down + (15 if below else 0)), "midtop")}[side]
        self.map_label(c.name, where, anchor)

    def good_icon(self, good, cx, cy):
        """Grain is a gold diamond, timber a green pine, silver a white coin."""
        s, color = self.screen, GOODS_COL[good]
        if good == "silver":
            disc(s, INK, (cx, cy), 5)
            disc(s, color, (cx, cy), 4)
            return
        pts = ([(cx, cy - 6), (cx + 5, cy), (cx, cy + 6), (cx - 5, cy)] if good == "grain"
               else [(cx, cy - 6), (cx + 6, cy + 5), (cx - 6, cy + 5)])
        pygame.draw.polygon(s, color, pts)
        pygame.draw.polygon(s, INK, pts, 1)

    def map_label(self, label, where, anchor):
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            self.text(label, (where[0] + dx, where[1] + dy), 13, HALO, bold=True, anchor=anchor)
        self.text(label, where, 13, INK, bold=True, anchor=anchor)

    def draw_map(self):
        s, g, z = self.screen, self.g, self.zoom
        s.set_clip(MAP_RECT)
        s.blit(self.map_at(z), (0, TOP), pygame.Rect(round(self.cam[0] * z), round(self.cam[1] * z), MAP_W, MAP_H))
        cities = self.shown_cities()
        state = {c.id: c for c in cities}
        if g.at_war:  # sea lanes a hostile fleet has closed to trade
            for a, b, path in self.lanes:
                ends = (state[a], state[b])
                traders = {c.owner for c in ends} - {NEU}
                if len(traders) == 1 and any(c.units[other(min(traders))]["tri"] for c in ends):
                    dashed(s, (198, 58, 46), [self.scr(q) for q in path], 2, 6, 5)
        for c in cities:
            self.draw_city(c)
        x, y = self.scr(self.sardis)  # the satrap's court: a place to send embassies, not a city to take
        s.blit(self.city_icon(PERSIA, 0, False, True, 0.9), (x - 11, y - 10))
        self.map_label("Sardis", (x + 13, y), "midleft")
        pulse = 2 * math.sin(self.tick / 8)
        for cid, hostile in self.dests.items():
            pygame.draw.circle(s, (214, 48, 36) if hostile else (40, 150, 70), self.scr(self.pos[cid]),
                               int(18 + pulse), 3)
        if self.selected:
            at = self.sardis if self.selected == "sardis" else self.pos[self.selected]
            pygame.draw.circle(s, GOLD, self.scr(at), int(22 + pulse), 3)
        if self.play:
            self.draw_playback()
        if self.rewind:
            for c, _, new in self.rewind_changes(self.rewind["i"]):  # a ring round each city that changed hands
                pygame.draw.circle(s, SIDE_COL[new], self.scr(self.pos[c.id]),
                                   int(23 + 4 * math.sin(self.tick / 4)), 4)
        s.set_clip(None)
        if self.play or self.dialogs or self.rewind:
            return
        self.button((8, TOP + 8, 24, 24), "+", lambda: self.step_zoom(1), self.zoom < ZOOMS[-1],
                    "Zoom in (mouse wheel)", 16)
        self.button((36, TOP + 8, 24, 24), "-", lambda: self.step_zoom(-1), self.zoom > ZOOMS[0],
                    "Zoom out (mouse wheel)", 16)
        if self.zoom > 1:
            self.map_label(f"{self.zoom:g}x - drag with the right button, or use the arrow keys, to move",
                           (68, TOP + 20), "midleft")
        hover = self.city_at(self.mouse)
        if hover:
            self.tip = self.city_tip(g.cities[hover])
        elif MAP_RECT.collidepoint(self.mouse) and math.dist(self.scr(self.sardis), self.mouse) <= 15:
            self.tip = (f"Sardis - court of the Persian satrap\nThe King's goodwill: Athens {g.persia[ATH]}, "
                        f"Sparta {g.persia[SPA]}\nClick to send an embassy.")

    # ---- the enemy's turn, replayed on the map ------------------------------------------

    def start_playback(self, before, trail):
        """Replay what happened since the player ended the season: marches, voyages, battles, cities lost."""
        g, me = self.g, self.g.human
        for st in trail:
            ends = (g.cities[st["src"]], g.cities[st["dst"]])
            seen = st["side"] == me or any(g.sees(me, c) for c in ends)
            contact = st["after"][st["dst"]][0] != st["side"]
            st["show"] = seen and bool(st["lines"] or st["kind"] != "move" or contact)
        if not any(st["show"] for st in trail):
            return self.finish_turn(set())
        self.play = dict(steps=trail, i=-1, t=0, phase="", path=None, view=(self.zoom, self.cam), told=set())
        self.shown, self.zoom, self.cam = before, 1.0, (0.0, 0.0)
        self.next_step()

    def next_step(self):
        play = self.play
        while True:
            play["i"] += 1
            if play["i"] >= len(play["steps"]):
                return self.end_playback()
            st = play["steps"][play["i"]]
            if st["show"]:
                break
            self.shown = st["after"]
        play["t"], play["path"] = 0, None
        if st["kind"] == "move" and st["src"] != st["dst"]:
            play["path"], play["phase"] = self.route(st["src"], st["dst"], st["sea"]), "move"
            self.sounds.play("sail" if st["sea"] else "march")
        else:
            self.show_result(st)

    def route(self, src, dst, sea):
        """The cities a force passes on its way, for drawing its march."""
        adj = self.g.sea if sea else self.g.land
        came, queue = {src: None}, [src]
        for n in queue:
            for m in adj[n]:
                if m not in came:
                    came[m] = n
                    queue.append(m)
        if dst not in came:
            return [self.pos[src], self.pos[dst]]
        path = [dst]
        while came[path[-1]] is not None:
            path.append(came[path[-1]])
        return [self.pos[c] for c in reversed(path)]

    def show_result(self, st):
        play, me = self.play, self.g.human
        play["phase"], play["t"] = "result", 0
        self.shown = st["after"]
        if any(word in line for line in st["lines"] for word in ("falls to", "stormed", "starved", "revolts", "occupied")):
            self.sounds.play("win" if st["after"][st["dst"]][0] == me else "lose")
        play["told"].update(st["lines"])
        for record in st["battles"]:
            if me in record["sides"]:
                self.ask("", "", battle=record)

    def update_playback(self):
        play = self.play
        st = play["steps"][play["i"]]
        play["t"] += 1
        if play["phase"] == "move":
            if play["t"] >= 14 + 6 * len(play["path"]):
                self.show_result(st)
        elif play["t"] >= (40 if st["lines"] and not st["battles"] else 12):
            self.next_step()

    def draw_playback(self):
        s, play = self.screen, self.play
        st = play["steps"][play["i"]]
        if play["phase"] == "move":
            path, f = play["path"], min(1.0, play["t"] / (14 + 6 * len(play["path"])))
            legs = [math.dist(a, b) for a, b in zip(path, path[1:])]
            along = f * sum(legs)
            for (a, b), leg in zip(zip(path, path[1:]), legs):
                if along <= leg or (a, b) == (path[-2], path[-1]):
                    k = min(1.0, along / max(leg, 1e-6))
                    x, y = self.scr((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k))
                    break
                along -= leg
            units = st.get("units") or {}
            pygame.draw.circle(s, HALO, (x, y), 5)
            pygame.draw.circle(s, SIDE_COL[st["side"]], (x, y), 4)
            self.badge(x, y - 20, st["side"], sum(units.get(u, 0) for u in LAND_UNITS), units.get("tri", 0))
        elif st["lines"]:
            fight = any("victorious" in line for line in st["lines"])
            pygame.draw.circle(s, (220, 50, 36) if fight else GOLD, self.scr(self.pos[st["dst"]]),
                               int(24 + 5 * math.sin(play["t"] / 3)), 4)
            lines = [ln for text in st["lines"][:3] for ln in self.wrap(text, 14, 700)]
            box = pygame.Rect(120, TOP + 12, 720, 12 + 19 * len(lines))
            shade = pygame.Surface(box.size, pygame.SRCALPHA)
            shade.fill((20, 16, 14, 215))
            s.blit(shade, box)
            pygame.draw.rect(s, EDGE, box, 1)
            for i, ln in enumerate(lines):
                self.text(ln, (box.centerx, box.y + 6 + 19 * i), 14, TEXT, anchor="midtop")
        self.text("Click or press Space to skip", (MAP_W - 12, H - 22), 12, INK, anchor="topright")

    def end_playback(self):
        told, (self.zoom, self.cam) = self.play["told"], self.play["view"]
        self.play, self.shown = None, None
        self.finish_turn(told)

    def city_tip(self, c):
        g, me = self.g, self.g.human
        known = g.sees(me, c)
        lines = [f"{c.name} - {c.owner if c.owner != NEU else 'neutral'}"]
        if known:
            lines.append(f"Garrison: {describe(c.units[c.owner])}")
            for sd in SIDES:
                if sd != c.owner and any(c.units[sd].values()):
                    lines.append(f"{sd} before the city: {describe(c.units[sd])}")
            for sd in SIDES:
                for name in g.commanders_at(sd, c.id):
                    cm = g.commanders[name]
                    lines.append(f"{name} commands the {sd} {events.ARM[cm['arm']]} here (+{cm['bonus']:.0%}).")
        else:
            lines.append("Garrison unknown: none of your forces are near.")
        lines.append(("Walls " + "I" * c.walls if c.walls else "Unwalled") + f", income {c.income}"
                     + (f", loyalty {c.loyalty:.0f}" if c.owner != NEU and not c.capital else ""))
        lines += [GOODS_TIP[good] for good in GOODS.get(c.id, ())]
        if c.id in self.dests and any(self.pick.values()):
            lines += g.forecast(me, c.id, self.pick, tuple(self.lead)) or ["Click to send your force here."]
        return "\n".join(lines)

    # ---- top bar and side panel ---------------------------------------------------------

    def draw_top(self):
        s, g, me = self.screen, self.g, self.g.human
        pygame.draw.rect(s, BG, (0, 0, W, TOP))
        pygame.draw.line(s, EDGE, (0, TOP - 1), (W, TOP - 1))
        r = self.text(g.date, (14, 8), 22, GOLD, bold=True)
        r = self.text(f"year {g.turn // 2 + 1} of 27", (r.right + 10, 15), 13, DIM)
        net = g.income(me) - g.upkeep(me)
        r = self.text(f"Treasury {g.treasury[me]} talents", (r.right + 28, 11), 16, TEXT, bold=True)
        r = self.text(f"{net:+d} a season", (r.right + 8, 13), 14, GOOD if net >= 0 else WARN)
        r = self.text(f"Manpower {g.army_size(me)}/{g.manpower(me)}", (r.right + 26, 13), 14, TEXT)
        x = r.right + 26
        chips = []
        if not g.at_war:
            chips.append((f"PEACE until {turn_date(g.truce_until)}", GOOD))
        if g.grain_cut():
            chips.append(("GRAIN ROUTE CUT", WARN))
        if g.helot_unrest():
            chips.append(("HELOTS RESTLESS", WARN))
        if "decelea" in g.flags:
            chips.append(("DECELEA", WARN))
        chips += [(f"PERSIA PAYS {sd.upper()}", PERSIA_LIGHT) for sd in SIDES if g.persian_tier(sd)]
        for label, color in chips:
            rect = self.text(label, (x + 6, 14), 11, color, bold=True)
            pygame.draw.rect(s, color, rect.inflate(12, 6), 1, border_radius=4)
            x = rect.right + 16
        for i, side in enumerate(SIDES):
            y = 4 + i * 17
            self.text(side, (PANEL_X + 12, y), 12, SIDE_LIGHT[side], bold=True)
            self.bar(PANEL_X + 66, y + 3, 170, 9, g.morale[side] / 100, SIDE_COL[side])
            self.text(f"morale {g.morale[side]:.0f}", (PANEL_X + 244, y), 12, DIM)

    def draw_panel(self):
        s, g, me = self.screen, self.g, self.g.human
        pygame.draw.rect(s, BG, (PANEL_X, TOP, PANEL_W, MAP_H))
        pygame.draw.line(s, EDGE, (PANEL_X, TOP), (PANEL_X, H))
        pygame.draw.rect(s, SIDE_COL[me], (PANEL_X + 1, TOP, PANEL_W - 1, 44))
        s.blit(self.emblem(me, 36), (PANEL_X + 9, TOP + 4))
        self.text(me.upper(), (PANEL_X + 54, TOP + 2), 21, HALO, bold=True)
        self.text(f"and {LEAGUE[me]}", (PANEL_X + 54, TOP + 25), 12, HALO, italic=True)
        if self.selected == "sardis":
            self.draw_persia_panel()
        elif self.selected:
            self.draw_city_panel(g.cities[self.selected])
        else:
            self.draw_overview()
        self.draw_log()
        self.button((PANEL_X + 14, H - 44, 72, 34), "Undo", self.undo_last, bool(self.undo) and not self.play,
                    "Take back your last order (U). Battles, chance and anything that showed\n"
                    "you something new cannot be undone.", 15)
        if g.winner:
            self.button((PANEL_X + 92, H - 44, PANEL_W - 106, 34), "The war is over: summary", self.game_over,
                        size=16, fill=(112, 78, 40), tip="How the war went, and a replay of it on the map.")
            return
        self.button((PANEL_X + 92, H - 44, PANEL_W - 106, 34), "End the season  (Space)", self.end_turn,
                    enabled=not self.play, size=16, fill=(112, 78, 40),
                    tip="Your sieges tighten, then the enemy moves and the next season opens.")

    def draw_overview(self):
        g, me, foe = self.g, self.g.human, other(self.g.human)
        x, y, w = PANEL_X + 14, TOP + 56, PANEL_W - 28
        count = {sd: sum(c.owner == sd for c in g.cities.values()) for sd in (ATH, SPA, NEU)}
        mine, theirs = g.totals(me), g.totals(foe)
        ports = [c for c in g.cities.values() if c.owner == me and c.port]
        mines = sum(g.mines_open(c) for c in g.cities.values() if c.owner == me)
        goods = [("grain " if me == ATH else "Athens' grain ") + ("flowing" if g.grain_flows() else "CUT"),
                 "timber" if g.has_timber(me) else "no timber",
                 f"{mines} silver mine{'s' if mines > 1 else ''}" if mines else "no silver"]

        def spied(n):  # through the fog the enemy's numbers are only an estimate
            return f"about {5 * round(n / 5)}" if g.fog else str(n)
        rows = [("Cities", f"Athens {count[ATH]}   Sparta {count[SPA]}   neutral {count[NEU]}"),
                ("Standing", f"Athens {g.score(ATH)}   Sparta {g.score(SPA)}"
                             + (f"   (Athens needs {TARGET[g.scenario]} in 404 BC)" if g.scenario in TARGET else "")),
                ("Income", f"{g.income(me)} - upkeep {g.upkeep(me)} = {g.income(me) - g.upkeep(me):+d} a season"),
                ("Sea trade", f"{sum(g.trade_income(c) for c in ports)} talents over "
                              f"{sum(len(g.open_lanes(c)) for c in ports)} open lanes"),
                ("Goods", ", ".join(goods)),
                ("Persia", f"Athens {g.persia[ATH]}   Sparta {g.persia[SPA]}"
                           + ("   (only watching)" if g.turn < PERSIA_OPENS else "")),
                ("At home", f"the {g.party[me]} party leads ({events.party_leader(g, me)})"),
                ("Army", f"{describe({u: mine[u] for u in LAND_UNITS})}  (enemy "
                         f"{spied(sum(theirs[u] for u in LAND_UNITS))} units)"),
                ("Fleet", f"{mine['tri']} triremes  (enemy {spied(theirs['tri'])})")]
        self.text("The war", (x, y), 20, GOLD, bold=True)
        y += 29
        for label, value in rows:
            self.text(label, (x, y), 13, DIM)
            y = self.paragraph(value, x + 66, y, w - 66, 13) + 1
        y += 3
        who = "Click to read who he really was."
        for leader in events.leaders(g, me):
            self.link(leader["name"], (x, y), 13, SIDE_LIGHT[me], lambda n=leader["name"]: self.show_note(n), who)
            y = self.paragraph(leader["note"], x + 78, y, w - 78, 13, DIM) + 1
        for name, cm in g.commanders.items():
            if cm["status"] == "active" and cm["side"] == me:
                self.link(name, (x, y), 13, SIDE_LIGHT[me], lambda n=name: self.show_note(n), who)
                self.text(f"{g.cities[cm['where']].name}, {events.ARM[cm['arm']]} +{cm['bonus']:.0%}",
                          (x + 96, y), 13, DIM)
                y += 17
        y += 6
        half = (w - 6) // 2
        self.button((x, y, half, 28), f"Tribute: {'HEAVY' if g.heavy_tribute[me] else 'normal'}", self.toggle_tribute,
                    tip="Heavy tribute brings 40% more silver from every city but your capital,\n"
                        "and steadily drains their loyalty.")
        self.button((x + half + 6, y, half, 28), "Diplomacy", self.show_diplomacy, not g.winner,
                    tip=f"Offer {foe} peace, on terms.")
        y += 33
        self.button((x, y, half, 28), "Council", self.show_council, not g.winner,
                    tip=f"The {events.COUNCIL[me]} at home: which party leads, and what it means.")
        self.button((x + half + 6, y, half, 28), "How to play (H)", self.show_help)
        y += 33
        self.button((x, y, half, 28), "Save", self.show_save, not g.winner, "Save this war in one of three slots.")
        self.button((x + half + 6, y, half, 28), "Load", self.show_load, tip="Return to a saved war.")
        y += 33
        self.button((x, y, half, 28), "Advisor (A)", self.show_advice, not g.winner,
                    tip="Ask what the computer would do first in your place.\nIt sees only what you can see.")
        self.button((x + half + 6, y, half, 28), "Options (M)", self.show_options,
                    tip="Sound volume, and the full screen.")

    def draw_persia_panel(self):
        g, me = self.g, self.g.human
        x, y, w = PANEL_X + 14, TOP + 54, PANEL_W - 28
        r = self.text("Sardis", (x, y), 24, GOLD, bold=True)
        self.button((r.right + 10, y + 6, 60, 20), "History", lambda: self.show_note("sardis"), size=12,
                    tip="What really happened here.")
        self.text("Persian Empire", (x + w, y + 9), 14, PERSIA_LIGHT, bold=True, anchor="topright")
        y += 31
        y = self.paragraph("Court of the satrap Tissaphernes, who speaks for the Great King in the west.",
                           x, y, w, 13, DIM) + 8
        self.text("The King's goodwill", (x, y), 13, DIM)
        self.text("pays", (x + w, y), 13, DIM, anchor="topright")
        y += 19
        for side in SIDES:
            tier = g.persian_tier(side)
            self.text(side, (x, y), 14, SIDE_LIGHT[side], bold=True)
            self.bar(x + 62, y + 5, 130, 9, g.persia[side] / 100, PERSIA)
            self.text(str(g.persia[side]), (x + 200, y), 14, TEXT, bold=True)
            self.text(f"+{PERSIAN_PAY[tier]}" if tier else "-", (x + w, y), 14, GOLD if tier else DIM, anchor="topright")
            y += 21
        y += 6
        y = self.paragraph("Persia does not fight in Greece: she pays. At goodwill 40 a side receives "
                           f"{PERSIAN_PAY[1]} talents a season; at 70, {PERSIAN_PAY[2]} talents and triremes "
                           "at 30% less. An embassy adds 10 to 18 and costs your rival 6. Goodwill fades by "
                           "1 a season.", x, y, w, 13) + 6
        if g.turn < PERSIA_OPENS:
            y = self.paragraph("Until 412 BC the King only watches the Greeks bleed each other: no silver is "
                               "paid, and goodwill cannot pass 35.", x, y, w, 13, WARN) + 6
        ok, why = g.can_embassy(me)
        self.button((x, y, w, 28), f"Send an embassy  ({EMBASSY_COST} talents)", lambda: self.final(lambda: g.embassy(me), "coin"),
                    ok and not g.winner, tip=why or "Gifts for the satrap.")

    def status_lines(self, c):
        g, lines = self.g, []
        for sd in SIDES:
            if sd != c.owner and c.land(sd):
                if g.invested(sd, c):
                    how = "sealed off and starving"
                elif c.port and not c.units[sd]["tri"]:
                    how = "but the harbour keeps it fed"
                else:
                    how = "but the besiegers are too few to seal it"
                lines.append(f"Besieged by {sd}: supplies {c.supply}/{c.max_supply}, {how}.")
        if g.blockaded(c):
            lines.append("Harbour blockaded: no sea trade.")
        if c.owner != NEU and not c.capital and c.loyalty < STASIS:
            lines.append("Civil strife: the factions fight in the streets (income -40%).")
        if c.devastated and c.owner != NEU:
            lines.append("Countryside ravaged: " + ("half its income lost." if c.port else "no income."))
        if c.id in SILVER and c.owner != NEU and not g.mines_open(c):
            lines.append("The silver mines are closed.")
        if c.id == "athens" and c.owner == ATH and g.grain_cut():
            lines.append("The grain ships cannot get through from Byzantium.")
        if c.id == "sparta" and c.owner == SPA and g.helot_unrest():
            lines.append("Helots are deserting to the enemy fort.")
        return lines

    def draw_factions(self, c, x, y, w):
        """The two parties in a city. The owner's friends hold power; their share is its loyalty."""
        g, me, s = self.g, self.g.human, self.screen
        dem = c.loyalty if c.owner == ATH else 100 - c.loyalty
        self.text(f"Democrats {dem:.0f}", (x, y), 12, SIDE_LIGHT[ATH], bold=c.owner == ATH)
        bx, bw = x + 86, 66
        pygame.draw.rect(s, SIDE_COL[SPA], (bx, y + 3, bw, 9), border_radius=3)
        pygame.draw.rect(s, SIDE_COL[ATH], (bx, y + 3, max(2, int(bw * dem / 100)), 9), border_radius=3)
        pygame.draw.rect(s, EDGE, (bx, y + 3, bw, 9), 1, border_radius=3)
        self.text(f"{100 - dem:.0f} Oligarchs", (bx + bw + 6, y), 12, SIDE_LIGHT[SPA], bold=c.owner == SPA)
        if pygame.Rect(x, y - 2, 230, 18).collidepoint(self.mouse) and not self.dialogs:
            self.tip = (f"The {PARTY[c.owner]} hold power in {c.name} and keep it on {c.owner}'s side "
                        f"(loyalty {c.loyalty:.0f}).\nBelow {STASIS} the city falls into civil strife; below 30 "
                        f"a thin garrison may see it change sides.")
        ok, why = g.can_fund(me, c.id)
        if c.owner == me:
            tip = f"Pay your friends the {PARTY[me]} here: loyalty rises by 8 to 14."
        else:
            tip = (f"Pay the {PARTY[me]} here to undermine {c.owner}'s hold: loyalty falls by 8 to 14.\n"
                   f"Your troops or ships must be at the city or next to it.")
        self.button((x + w - 58, y - 3, 58, 20), f"Fund {FUND_COST}", lambda: self.final(lambda: g.fund(me, c.id), "coin"), ok and not g.winner,
                    tip + (f"\n{why}" if why else ""), 12)
        return y + 21

    def draw_city_panel(self, c):
        g, me = self.g, self.g.human
        x, y, w = PANEL_X + 14, TOP + 54, PANEL_W - 28
        r = self.text(c.name, (x, y), 24, GOLD, bold=True)
        self.button((r.right + 10, y + 6, 60, 20), "History", lambda: self.show_note(c.id), size=12,
                    tip="What really happened here.")
        self.text(c.owner if c.owner != NEU else "neutral", (x + w, y + 9), 14, SIDE_LIGHT[c.owner], bold=True,
                  anchor="topright")
        y += 31
        facts = (["Capital"] if c.capital else []) + ["Walls " + "I" * c.walls if c.walls else "Unwalled",
                                                       "port" if c.port else "inland", f"income {c.income}"]
        facts += [f"{BUILDINGS[b][0]} {'I' * getattr(c, b)}" for b in ("agora", "barracks") if getattr(c, b)]
        facts += list(GOODS.get(c.id, ()))
        y = self.paragraph(" · ".join(facts), x, y, w, 13, DIM)
        if c.port and c.owner != NEU:
            lanes = len(g.open_lanes(c))
            self.text(f"Sea trade: {lanes} of {len(g.sea[c.id])} lanes open, +{g.trade_income(c)} talents",
                      (x, y), 13, DIM if lanes else WARN)
            y += 18
        if c.owner == NEU:
            self.text(f"Goodwill: Athens {c.favor[ATH]}, Sparta {c.favor[SPA]}  (joins at 100)", (x, y), 13, TEXT)
            y += 19
            if "timber" in GOODS.get(c.id, ()):
                self.text("Sells ship timber to a side at goodwill 60.", (x, y), 13, DIM)
                y += 18
        elif not c.capital:
            y = self.draw_factions(c, x, y, w)
        for line in self.status_lines(c):
            y = self.paragraph(line, x, y, w, 13, WARN, gap=3)
        y += 6
        # forces table
        cols = [x + 110 + i * 52 for i in range(4)]
        for cx, u in zip(cols, ALL_UNITS):
            r = self.text(UNITS[u]["name"][:3], (cx, y), 12, DIM, anchor="midtop")
            if r.inflate(16, 6).collidepoint(self.mouse) and not self.dialogs:
                self.tip = f"{UNITS[u]['name']}: {UNITS[u]['tip']}\nUpkeep {UNITS[u]['upkeep']} a season."
        y += 17
        known = g.sees(me, c)
        present = [c.owner] + [sd for sd in SIDES if sd != c.owner and any(c.units[sd].values())]
        for sd in present:
            self.text(sd if sd != NEU else "Militia", (x, y), 14, SIDE_LIGHT[sd], bold=True)
            for cx, u in zip(cols, ALL_UNITS):
                n = c.units[sd][u]
                label = "?" if not known else str(n) if n else "-"
                self.text(label, (cx, y), 15, TEXT if n and known else DIM, bold=bool(n) and known, anchor="midtop")
            y += 20
        if not known:
            y = self.paragraph("None of your forces are near: its garrison is unknown.", x, y, w, 13, DIM)
        cx = x
        for name in [n for sd in SIDES if known or sd == me for n in g.commanders_at(sd, c.id)]:
            cm = g.commanders[name]
            label = f"{name} ({events.ARM[cm['arm']]} +{cm['bonus']:.0%})"
            wd = self.font(13, True).size(label)[0]
            if cx > x and cx + wd > x + w:
                cx, y = x, y + 17
            self.link(label, (cx, y), 13, GOLD, lambda n=name: self.show_note(n), "Click to read who he really was.")
            cx += wd + 14
        if cx > x:
            y += 19
        ready = g.ready(me, c)
        if any(ready.values()) and not g.winner:
            y = self.draw_orders(c, ready, x, y + 4, w, cols)
        y += 6
        if g.can_assault(me, c.id):
            att, dfn = g.assault_odds(me, c.id)
            self.button((x, y, w, 28), f"Assault the walls  ({att:.0f} against {dfn:.0f})",
                        lambda: self.act(g.assault, c.id, f"The assault on {c.name}"), fill=(130, 50, 40),
                        tip="Storm the city now. Bloody if it fails; otherwise wait and let hunger do the work.")
            y += 34
        if g.can_sally(me, c.id):
            foe = other(me)
            self.button((x, y, w, 28), f"Sortie  ({g.land_power(me, c):.0f} against {g.land_power(foe, c):.0f})",
                        lambda: self.act(g.sally, c.id, f"The sortie from {c.name}"), fill=(130, 50, 40),
                        tip="Lead the garrison out against the besiegers in open battle.")
            y += 34
        if g.can_break_out(me, c.id):
            foe = other(me)
            self.button((x, y, w, 28), f"Break the blockade  ({g.sea_power(me, c):.0f} "
                        f"against {g.sea_power(foe, c):.0f})",
                        lambda: self.act(g.break_out, c.id, f"The sea fight off {c.name}"), fill=(130, 50, 40),
                        tip="Row out against the blockading squadron.")
            y += 34
        if c.owner == me and c.land(other(me)):
            self.paragraph("No levies or building while the enemy is at the gates.", x, y, w, 13, DIM)
        elif c.owner == me and not g.winner:
            self.draw_city_works(c, x, y, w)
        elif c.owner == NEU and not g.winner:
            ok, why = g.can_envoy(me, c.id)
            self.button((x, y, w, 28), f"Send envoys  ({ENVOY_COST} talents)", lambda: self.final(lambda: g.envoy(me, c.id), "coin"), ok,
                        tip=why or "Gifts and fair words raise the city's goodwill toward you;\nat 100 it joins "
                                   "your alliance with all its troops.")

    def draw_orders(self, c, ready, x, y, w, cols):
        g, me = self.g, self.g.human
        self.text("Ready", (x, y), 13, DIM)
        for cx, u in zip(cols, ALL_UNITS):
            self.text(str(ready[u]) if ready[u] else "-", (cx, y), 13, DIM, anchor="midtop")
        y += 19
        self.text("Send", (x, y + 1), 14, GOLD, bold=True)
        for cx, u in zip(cols, ALL_UNITS):
            if ready[u]:
                self.button((cx - 24, y, 13, 18), "-", lambda u=u: self.set_pick(u, self.pick[u] - 1), self.pick[u] > 0)
                self.text(str(self.pick[u]), (cx, y), 15, GOLD if self.pick[u] else DIM, bold=True, anchor="midtop")
                self.button((cx + 11, y, 13, 18), "+", lambda u=u: self.set_pick(u, self.pick[u] + 1),
                            self.pick[u] < ready[u])
        y += 24
        quarter = (w - 15) // 4
        self.button((x, y, quarter, 24), "Army", lambda: self.pick_all(LAND_UNITS, ready), size=13,
                    tip="Select every land unit that can still move.")
        self.button((x + quarter + 5, y, quarter, 24), "Fleet", lambda: self.pick_all(("tri",), ready), size=13,
                    tip="Select every trireme that can still move.")
        self.button((x + 2 * (quarter + 5), y, quarter, 24), "Clear", lambda: self.pick_all((), ready), size=13)
        self.button((x + 3 * (quarter + 5), y, quarter, 24), "Hold", lambda: g.hold(me, c.id), c.active[me], size=13,
                    tip="These units are staying here: stop reminding me about them\nuntil others arrive. "
                        "(A gold dot marks forces still waiting for orders;\nTab jumps to the next.)")
        y += 29
        chiefs = g.commanders_at(me, c.id)
        if chiefs:  # who goes with the force
            self.text("Led by", (x, y + 3), 13, DIM)
            cx = x + 48
            for name in chiefs:
                cm, on = g.commanders[name], name in self.lead
                wd = self.font(13, True).size(name)[0] + 14
                if cx + wd > x + w:
                    cx, y = x + 48, y + 25
                self.button((cx, y, wd, 22), name, lambda n=name: self.toggle_lead(n), size=13,
                            fill=(134, 104, 36) if on else BTN,
                            tip=f"{name}: {events.ARM[cm['arm']]} +{cm['bonus']:.0%}. He "
                                + ("goes with this force." if on else "stays here.") + " Click to change.")
                cx += wd + 5
            y += 27
        men, ships = sum(self.pick[u] for u in LAND_UNITS), self.pick["tri"]
        if not men and not ships:
            hint = "Choose units to send, then click a ringed city."
        elif ships and c.owner == me and c.units[other(me)]["tri"]:
            hint = "The harbour is blockaded: break out first."
        elif ships and men > 2 * ships:
            hint = f"Too many men: {ships} squadrons carry only {2 * ships} units."
        elif ships:
            hint = f"Sailing, {g.sea_range()} sea lanes this season" + (f", carrying {men} of {2 * ships}." if men else ".")
        elif not self.dests:
            hint = "No road leads on from here. Add triremes to go by sea."
        else:
            hint = "Marching by road. Click a ringed city."
        return self.paragraph(hint, x, y, w, 13, TEXT if self.dests else DIM)

    def draw_city_works(self, c, x, y, w):
        g, me = self.g, self.g.human
        self.text(f"Recruit  ({g.recruit_cap(c) - c.recruited} more this season)", (x, y), 13, DIM)
        y += 18
        half = (w - 6) // 2
        for i, u in enumerate(ALL_UNITS):
            ok, why = g.can_recruit(me, c.id, u)
            tip = f"{UNITS[u]['tip']}\nUpkeep {UNITS[u]['upkeep']} a season." + (f"\n{why}" if why else "")
            self.button((x + (i % 2) * (half + 6), y + (i // 2) * 30, half, 26),
                        f"{UNITS[u]['name']}  {g.recruit_cost(me, c, u)}", lambda u=u: self.undoable(lambda: g.recruit(me, c.id, u), "coin"), ok, tip, 13)
        y += 66
        self.text("Build", (x, y), 13, DIM)
        y += 18
        third = (w - 12) // 3
        for i, (b, (name, _, top, what)) in enumerate(BUILDINGS.items()):
            level = getattr(c, b)
            ok, why = g.can_build(me, c.id, b)
            label = f"{name} max" if level >= top else f"{name} {g.build_cost(c, b)}"
            tip = f"{what}\nNow level {level} of {top}." + (f"\n{why}" if why else "")
            self.button((x + i * (third + 6), y, third, 26), label, lambda b=b: self.undoable(lambda: g.build(me, c.id, b), "coin"), ok, tip, 13)

    def chronicle(self):
        """The latest entries of the chronicle that the player may read. With the fog of war on, the other
        side's envoys, embassies and bribes are its own affair."""
        g = self.g
        return [g.log[i] for i in range(max(0, len(g.log) - 240), len(g.log))
                if not g.fog or g.private.get(i) in (None, g.human)][-60:]

    def draw_log(self):
        g = self.g
        x, top, bottom, w = PANEL_X + 14, H - 194, H - 54, PANEL_W - 28
        pygame.draw.line(self.screen, EDGE, (PANEL_X + 8, top - 8), (W - 8, top - 8))
        self.text("Chronicle", (x, top - 4), 13, GOLD, bold=True)
        lines, last = [], None
        for turn, kind, text in self.chronicle():
            if turn != last:
                lines.append((turn_date(turn), EDGE, True))
                last = turn
            lines += [(line, LOG_COL[kind], False) for line in self.wrap(text, 12, w)]
        rows = (bottom - top - 16) // 14
        self.scroll = max(0, min(self.scroll, len(lines) - rows))
        end = len(lines) - self.scroll
        for i, (line, color, head) in enumerate(lines[max(0, end - rows):end]):
            self.text(line, (x, top + 14 + i * 14), 12, color, bold=head)

    # ---- dialogs, tooltips, title -------------------------------------------------------

    def ask(self, title, text, options=None, first=False, wide=False, battle=None, sound=None):
        d = dict(title=title, text=text, options=options or [("Continue", None)], wide=wide, battle=battle,
                 sound="battle" if battle else sound)
        self.dialogs.insert(0, d) if first else self.dialogs.append(d)

    def draw_battle(self, record):
        """The battle screen: both sides' forces, commanders, strength and fortune, and what each lost."""
        s, g = self.screen, self.g
        city = g.cities[record["city"]]
        units = [u for u in ALL_UNITS if record["before"][0].get(u) or record["before"][1].get(u)]
        box = pygame.Rect((W - 700) // 2, 140, 700, 296 + 24 * len(units))
        pygame.draw.rect(s, PARCH, box, border_radius=8)
        pygame.draw.rect(s, COAST, box, 3, border_radius=8)
        pygame.draw.rect(s, (176, 156, 112), box.inflate(-12, -12), 1, border_radius=5)
        kind = {"Battle": "Battle", "Sortie": "Sortie", "Assault": "Assault on", "Sea battle": "Sea battle off"}
        self.text(f"{kind.get(record['title'], record['title'])} {city.name}".replace("Battle ", "Battle of ")
                  .replace("Sortie ", "Sortie at "), (box.centerx, box.y + 18), 25, (120, 36, 28), bold=True,
                  anchor="midtop")
        self.text(turn_date(record["turn"]), (box.centerx, box.y + 50), 13, (120, 100, 70), italic=True, anchor="midtop")
        self.text("against", (box.centerx, box.y + 84), 14, (120, 100, 70), italic=True, anchor="midtop")
        for i, role in enumerate(("attacking", "defending")):
            side = record["sides"][i]
            cx = box.x + (190 if i == 0 else 510)
            ink = SIDE_COL[side]
            r = self.text(city.name if side == NEU else side, (cx, box.y + 76), 22, ink, bold=True, anchor="midtop")
            if side != NEU:
                s.blit(self.emblem(side, 30), (r.left - 38, box.y + 74))
            walls = f" behind walls {'I' * record['walls']}" if i == 1 and record["walls"] else ""
            self.text(role + walls, (cx, box.y + 104), 13, INK, italic=True, anchor="midtop")
            chiefs = record["leaders"][i]
            lead = ("led by " + " and ".join(f"{n} (+{g.commanders[n]['bonus']:.0%})" for n in chiefs)
                    if chiefs else "no commander")
            self.text(lead, (cx, box.y + 124), 13, (120, 36, 28) if chiefs else (120, 100, 70), anchor="midtop")
            y = box.y + 152
            for u in units:
                before, lost = record["before"][i].get(u, 0), record["lost"][i].get(u, 0)
                self.text(UNITS[u]["name"], (cx - 100, y), 15, INK)
                self.text(str(before), (cx + 30, y), 15, INK, bold=True, anchor="topright")
                if lost:
                    self.text(f"lost {lost}", (cx + 44, y), 15, (176, 44, 40), bold=True)
                y += 24
            luck = record["luck"][i] - 1
            self.text(f"strength {record['strength'][i]:.0f}", (cx, y + 6), 17, INK, bold=True, anchor="midtop")
            self.text(f"fortune {luck:+.0%}", (cx, y + 30), 13, (60, 120, 60) if luck >= 0 else (176, 44, 40),
                      anchor="midtop")
        winner = record["sides"][0 if record["won"] else 1]
        y = box.y + 210 + 24 * len(units)
        self.text(f"{city.name if winner == NEU else winner} victorious", (box.centerx, y), 22,
                  SIDE_COL[winner], bold=True, anchor="midtop")
        self.in_dialog = True
        self.button((box.centerx - 110, box.bottom - 44, 220, 32), "Continue", lambda: self.answer(None), size=16)
        self.in_dialog = False

    def chart(self, rect, label, key, top=None):
        """A small line chart of both sides' standing or morale over the war."""
        s, history = self.screen, self.g.history
        pygame.draw.rect(s, (246, 238, 214), rect)
        pygame.draw.rect(s, (176, 156, 112), rect, 1)
        high = top or max(max(h[key].values()) for h in history) * 1.1
        first, last = history[0]["turn"], max(history[-1]["turn"], history[0]["turn"] + 1)
        for frac in (0.25, 0.5, 0.75):
            yy = rect.bottom - frac * rect.h
            pygame.draw.line(s, (224, 212, 184), (rect.x + 1, yy), (rect.right - 2, yy))
        for side in SIDES:
            pts = [(rect.x + 4 + (h["turn"] - first) / (last - first) * (rect.w - 8),
                    rect.bottom - 3 - min(1.0, h[key][side] / high) * (rect.h - 8)) for h in history]
            if len(pts) > 1:
                pygame.draw.lines(s, SIDE_COL[side], False, pts, 3)
        self.text(label, (rect.x, rect.y - 20), 15, INK, bold=True)
        self.text(f"{431 - first // 2} BC", (rect.x, rect.bottom + 3), 12, (120, 100, 70))
        self.text(f"{431 - last // 2} BC", (rect.right, rect.bottom + 3), 12, (120, 100, 70), anchor="topright")

    def war_verdict(self):
        """How this war compares with the one that was fought."""
        g = self.g
        fallen, year = "fallen" in g.win_reason, g.year
        if g.winner == SPA and fallen:
            when = ("exactly when she did in history" if year == 404 else
                    f"{year - 404} years sooner than she did in history" if year > 404 else "a little later than in history")
            return (f"Athens has fallen in {year} BC - {when}. The real city was starved into surrender in the "
                    f"spring of 404 BC, after Lysander destroyed her last fleet at Aegospotami.")
        if g.winner == SPA:
            return ("As in history, Sparta comes out of the war the stronger - though the real Athens was "
                    "starved into surrender in 404 BC, and yours still stands behind her walls.")
        if fallen:
            return ("History went the other way. Sparta was never taken: in 404 BC it was Athens that "
                    "surrendered, her Long Walls pulled down to the music of flute-girls.")
        return ("History went the other way. The real Athens lost her fleet at Aegospotami in 405 BC and "
                "surrendered the next spring; yours has outlasted the Peloponnesians.")

    def draw_summary(self, d):
        """The end of the war: how it went, season by season, and what it cost."""
        s, g = self.screen, self.g
        box = pygame.Rect((W - 880) // 2, 70, 880, 620)
        pygame.draw.rect(s, PARCH, box, border_radius=8)
        pygame.draw.rect(s, COAST, box, 3, border_radius=8)
        pygame.draw.rect(s, (176, 156, 112), box.inflate(-12, -12), 1, border_radius=5)
        self.text(d["title"], (box.centerx, box.y + 14), 30, (120, 36, 28), bold=True, anchor="midtop")
        y = box.y + 56
        for line in self.wrap(f"{g.win_reason} ({g.date}, year {g.turn // 2 + 1} of the war.)", 16, 800):
            self.text(line, (box.centerx, y), 16, INK, anchor="midtop")
            y += 21
        y += 30
        self.chart(pygame.Rect(box.x + 40, y, 385, 140), "Standing", "score")
        self.chart(pygame.Rect(box.x + 455, y, 385, 140), "Morale", "morale", 100)
        for i, side in enumerate(SIDES):
            pygame.draw.line(s, SIDE_COL[side], (box.right - 240 + 110 * i, y - 12), (box.right - 216 + 110 * i, y - 12), 3)
            self.text(side, (box.right - 210 + 110 * i, y - 20), 13, INK)
        y += 172

        def won(side, kind):
            return sum(b["kind"] == kind and b["sides"][0 if b["won"] else 1] == side for b in g.battles)
        rows = [("Battles won on land", [won(sd, "land") for sd in SIDES]),
                ("Battles won at sea", [won(sd, "sea") for sd in SIDES]),
                ("Cities won", [sum(new == sd for _, _, _, new in g.captures) for sd in SIDES]),
                ("Cities lost", [sum(old == sd for _, _, old, _ in g.captures) for sd in SIDES]),
                ("Cities held at the end", [sum(c.owner == sd for c in g.cities.values()) for sd in SIDES]),
                ("Commanders fallen", [sum(c["side"] == sd and c["status"] == "dead" for c in g.commanders.values())
                                       for sd in SIDES]),
                ("Final standing", [g.score(sd) for sd in SIDES])]
        for i, side in enumerate(SIDES):
            r = self.text(side, (box.x + 520 + 130 * i, y), 16, SIDE_COL[side], bold=True, anchor="midtop")
            s.blit(self.emblem(side, 22), (r.left - 28, y - 2))
        y += 24
        for label, values in rows:
            self.text(label, (box.x + 230, y), 15, INK)
            for i, value in enumerate(values):
                self.text(str(value), (box.x + 520 + 130 * i, y), 15, INK, bold=True, anchor="midtop")
            y += 22
        y += 10
        for line in self.wrap(self.war_verdict(), 15, 780):
            self.text(line, (box.centerx, y), 15, (120, 36, 28), italic=True, anchor="midtop")
            y += 20
        self.in_dialog = True
        left = box.centerx - (250 * len(d["options"]) - 10) // 2
        for i, (label, callback) in enumerate(d["options"]):
            self.button((left + 250 * i, box.bottom - 50, 240, 34), label, lambda cb=callback: self.answer(cb), size=16)
        self.in_dialog = False

    def show_options(self):
        """Sound and screen (M)."""
        if not self.dialogs:
            self.ask("Options", "")
            self.dialogs[-1]["panel"] = True

    def draw_options(self, d):
        """Two volume bars and the full-screen switch."""
        s = self.screen
        box = pygame.Rect((W - 520) // 2, 230, 520, 272)
        pygame.draw.rect(s, PARCH, box, border_radius=8)
        pygame.draw.rect(s, COAST, box, 3, border_radius=8)
        pygame.draw.rect(s, (176, 156, 112), box.inflate(-12, -12), 1, border_radius=5)
        self.text(d["title"], (box.centerx, box.y + 22), 25, (120, 36, 28), bold=True, anchor="midtop")
        self.in_dialog = True
        for i, (label, key) in enumerate((("Music", "music"), ("Effects", "effects"))):
            y = box.y + 76 + 40 * i
            self.text(label, (box.x + 126, y + 4), 16, INK, anchor="topright")
            self.slider(key, (box.x + 138, y, 330, 28), INK)
        self.button((box.x + 60, box.y + 208, box.w - 120, 34), "Close", lambda: self.answer(None), size=16)
        self.button((box.x + 60, box.y + 166, box.w - 120, 34), "Full screen or window  (F)", self.toggle_fullscreen, size=16)
        self.in_dialog = False

    def draw_dialog(self):
        s, d = self.screen, self.dialogs[0]
        if self.sounded is not d:  # each dialog announces itself once, as it comes to the front
            self.sounded = d
            self.sounds.play(d.get("sound"))
        s.blit(self.shade, (0, 0))
        if d.get("battle"):
            return self.draw_battle(d["battle"])
        if d.get("summary"):
            return self.draw_summary(d)
        if d.get("panel"):
            return self.draw_options(d)
        width, size = (900, 15) if d["wide"] else (640, 16)
        lines = self.wrap(d["text"], size, width - 64)
        height = 78 + len(lines) * (size + 5) + len(d["options"]) * 42 + 12
        box = pygame.Rect((W - width) // 2, max(10, (H - height) // 2), width, height)
        pygame.draw.rect(s, PARCH, box, border_radius=8)
        pygame.draw.rect(s, COAST, box, 3, border_radius=8)
        pygame.draw.rect(s, (176, 156, 112), box.inflate(-12, -12), 1, border_radius=5)
        self.text(d["title"], (box.centerx, box.y + 22), 25, (120, 36, 28), bold=True, anchor="midtop")
        y = box.y + 66
        for line in lines:
            self.text(line, (box.x + 32, y), size, INK)
            y += size + 5
        y += 10
        self.in_dialog = True
        for label, callback in d["options"]:
            self.button((box.x + 60, y, width - 120, 34), label, lambda cb=callback: self.answer(cb), size=16)
            y += 42
        self.in_dialog = False

    def answer(self, callback):
        self.dialogs.pop(0)
        if callback:
            callback()

    def draw_tip(self):
        lines = [ln for part in self.tip.split("\n") for ln in self.wrap(part, 13, 330)]
        w = max(self.font(13).size(ln)[0] for ln in lines) + 16
        h = len(lines) * 17 + 10
        x = min(self.mouse[0] + 16, W - w - 4)
        y = self.mouse[1] + 20 if self.mouse[1] + 20 + h < H else self.mouse[1] - h - 8
        pygame.draw.rect(self.screen, (24, 20, 18), (x, y, w, h), border_radius=5)
        pygame.draw.rect(self.screen, EDGE, (x, y, w, h), 1, border_radius=5)
        for i, ln in enumerate(lines):
            self.text(ln, (x + 8, y + 5 + i * 17), 13, GOLD if i == 0 else TEXT)

    def draw_title(self):
        s, opts = self.screen, self.options
        s.fill(BG)
        s.blit(self.map_at(1.0), (0, TOP))
        s.blit(self.shade, (0, 0))
        if "logo" not in self._icons:
            self._icons["logo"] = logo(138)
        s.blit(self._icons["logo"], self._icons["logo"].get_rect(midtop=(W // 2, 34)))
        blurbs = {
            ATH: "Mistress of the sea. Three hundred triremes, the tribute of an empire and Long Walls no army "
                 "can storm - but on land you cannot face the Spartan phalanx. Outlast them, and keep your "
                 "restless subjects in hand.",
            SPA: "Master of the land. The finest hoplites in Greece and allies who send soldiers, not silver. "
                 "Athens laughs at you from behind her walls and her fleet: ravage Attica, raise her empire in "
                 "revolt, and learn to fight at sea.",
        }
        two = opts["players"] == 2
        for i, side in enumerate(SIDES):
            box = pygame.Rect(W // 2 - 430 + i * 450, 196, 410, 250)
            pygame.draw.rect(s, (30, 25, 22), box, border_radius=8)
            pygame.draw.rect(s, SIDE_COL[side], box, 3, border_radius=8)
            pygame.draw.rect(s, SIDE_COL[side], (box.x, box.y, box.w, 54), border_top_left_radius=8, border_top_right_radius=8)
            self.text(side.upper(), (box.centerx, box.y + 9), 30, HALO, bold=True, anchor="midtop")
            for ex in (box.x + 12, box.right - 56):
                s.blit(self.emblem(side, 44), (ex, box.y + 5))
            self.text(f"and {LEAGUE[side]}", (box.centerx, box.y + 64), 15, SIDE_LIGHT[side], italic=True, anchor="midtop")
            self.paragraph(blurbs[side], box.x + 24, box.y + 92, box.w - 48, 15, TEXT, gap=5)
            self.button((box.x + 70, box.bottom - 50, box.w - 140, 38),
                        f"Two players: {side} " + ("moves first" if side == ATH else "second") if two else f"Lead {side}",
                        lambda side=side: self.new_game(side), size=17 if two else 18, fill=SIDE_COL[side],
                        tip="Both of you play on this computer, passing it at the end of each turn." if two else None)
        columns = [
            [("Difficulty", "difficulty", [("easy", "Easy", "The enemy's income is a fifth lower."),
                                           ("normal", "Normal", "Both sides play by the same rules."),
                                           ("hard", "Hard", "The enemy's income is a quarter higher.")]),
             ("Fog of war", "fog", [(True, "On", "Enemy garrisons are hidden unless your forces are near."),
                                    (False, "Off", "Every garrison on the map is visible.")]),
             ("Guide", "guide", [(True, "On", "Lessons through your first two seasons (one player, from 431 BC)."),
                                 (False, "Off", "Straight into the war.")])],
            [("Start", "start", [(key, label, tip) for key, (label, tip) in SCENARIOS.items()]),
             ("Players", "players", [(1, "One", "You against the computer."),
                                     (2, "Two", "Two players take turns on this computer. Athens moves first.")])]]
        for col, rows in enumerate(columns):
            x0 = W // 2 - 430 + col * 450
            for row, (label, key, values) in enumerate(rows):
                y = 462 + row * 34
                self.text(label, (x0 + 104, y + 5), 15, DIM, anchor="topright")
                for i, (value, name, tip) in enumerate(values):
                    self.button((x0 + 116 + i * 96, y, 90, 28), name, lambda k=key, v=value: opts.update({k: v}),
                                tip=tip, fill=(134, 104, 36) if opts[key] == value else BTN)
        for row, (label, key) in enumerate((("Music", "music"), ("Effects", "effects")), 2):  # under Start and Players
            self.text(label, (W // 2 + 124, 467 + row * 34), 15, DIM, anchor="topright")
            self.slider(key, (W // 2 + 136, 462 + row * 34, 282, 28))
        if self.tick % 30 == 1:  # look for saved wars now and then, not on every frame
            self.saves = any(self.slot_label(slot) for slot in range(SLOTS + 1))
        if self.saves:
            self.button((W // 2 - 140, 612, 280, 36), "Load a saved war", self.show_load, size=17)
        self.text("A season is one turn. Twenty-seven years. One Greece.", (W // 2, 664), 15, DIM, italic=True, anchor="midtop")
        self.text("F: full screen", (W - 16, H - 26), 13, DIM, anchor="topright")

    def draw_cover(self):
        """Two players: the screen between turns, so that neither sees the other's map."""
        s, g, side = self.screen, self.g, self.cover
        s.fill(BG)
        box = pygame.Rect(W // 2 - 300, 220, 600, 280)
        pygame.draw.rect(s, (30, 25, 22), box, border_radius=8)
        pygame.draw.rect(s, SIDE_COL[side], box, 3, border_radius=8)
        pygame.draw.rect(s, SIDE_COL[side], (box.x, box.y, box.w, 60), border_top_left_radius=8, border_top_right_radius=8)
        self.text(f"{side.upper()} TO MOVE", (box.centerx, box.y + 12), 30, HALO, bold=True, anchor="midtop")
        for ex in (box.x + 14, box.right - 62):
            s.blit(self.emblem(side, 48), (ex, box.y + 6))
        self.text(g.date, (box.centerx, box.y + 78), 20, GOLD, bold=True, anchor="midtop")
        self.paragraph(f"Pass the computer to whoever plays {side}. Nothing of either side's plans is shown "
                       f"until the turn begins; it opens with a replay of what {other(side)} was seen to do.",
                       box.x + 50, box.y + 116, box.w - 100, 15, TEXT, gap=5)
        self.button((box.centerx - 150, box.bottom - 64, 300, 40), f"Begin {side}'s turn  (Space)",
                    lambda: self.begin_seat(side), size=18, fill=SIDE_COL[side])

    def guide_steps(self):
        """The lessons of the guided opening: (what to say, what to point at, how to tell it has been done).
        A lesson with no test is only read. One with a test moves on by itself when the player does the thing."""
        g, me = self.g, self.g.human
        home = g.cities["athens" if me == ATH else "sparta"]
        hx, hy = self.scr(self.pos[home.id])
        advice = {
            ATH: "Sparta will march on Attica this summer. Do not meet her in the field: keep enough men on the "
                 "walls and let the fleet raid the Peloponnese instead. Your army is already starving out rebel "
                 "Potidaea in the north; Plataea, your ally beside Thebes, will need help.",
            SPA: "You cannot storm the walls of Athens, nor starve her while her fleet holds the sea. Gather your "
                 "army at Megara or Thebes and ravage Attica each summer; take what you can reach by road - "
                 "Plataea is close - and court Persia when the King begins to pay, in 412 BC.",
        }[me]
        def around(cid):
            x, y = self.scr(self.pos[cid])
            return pygame.Rect(x - 30, y - 28, 60, 56)
        panel = pygame.Rect(PANEL_X + 4, TOP + 48, PANEL_W - 8, 470)
        sieged = next((c for c in g.cities.values() if any(c.land(sd) for sd in SIDES if sd != c.owner)), None)
        friend = max((c for c in g.cities.values() if c.owner == NEU), key=lambda c: c.favor[me], default=None)
        fleet = {
            ATH: ("THE FLEET  Triremes are your strength. Added to a force they carry two land units a squadron along "
                  "the sea lanes (the white dashes). Sent against an enemy port they blockade it and stop its trade; "
                  "a weaker fleet stays in harbour rather than fight. Select Athens, press Fleet, and click a "
                  "red-ringed port such as Corinth.", None, lambda: any(c.spent[me]["tri"] for c in g.cities.values())),
            SPA: ("THE FLEET  At sea you are the weaker side. A fleet that is outmatched stays in its own harbour, "
                  "safe but blockaded, and Athens will close your ports to trade. Triremes also carry troops, two "
                  "land units a squadron, along the sea lanes (the white dashes). Build ships when you can pay for "
                  "them: Persian silver will help, later.", None, None),
        }[me]
        return [
            ("It is the summer of 431 BC. Each season you give your orders, then end the season, and the enemy "
             "moves. Up here are your silver and what you gain each season, your manpower, and on the right the "
             "morale of both peoples.", pygame.Rect(2, 2, W - 4, TOP - 4), None),
            (f"Click {home.name}, your capital.", around(home.id), lambda: self.selected == home.id),
            ("The panel shows the city: its walls and income, its commanders, and every unit here. 'Army' and "
             "'Fleet' pick units to send; - and + fine-tune. Pick some units now.",
             pygame.Rect(PANEL_X + 4, TOP + 48, PANEL_W - 8, 330), lambda: any(self.pick.values())),
            ("Rings mark where that force can go this season: green is friendly ground, red means a fight, and "
             "you are shown the odds before you commit. Click a ringed city - or press Esc to keep them at home.",
             MAP_RECT.inflate(-6, -6), lambda: not any(self.pick.values())),
            ("RAISING TROOPS  With one of your own cities selected you can recruit units (manpower caps your land "
             "units) and build walls, an agora or barracks; hover over a button to see what it does. Select one of "
             "your cities and raise a unit now.", panel,
             lambda: any(c.recruited for c in g.cities.values() if c.owner == me)),
            (advice, None, None),
            ((f"SIEGES  The red ring round {sieged.name} is a siege: an army has shut the defenders inside their "
              f"walls. Click {sieged.name}.", around(sieged.id), lambda: self.selected == sieged.id) if sieged else
             ("SIEGES  A red ring round a city marks a siege: an army has shut the defenders inside their walls. "
              "(No city is besieged at this moment.)", None, None)),
            ("A besieged city's panel shows its supplies. Sealed off by land - and by sea too, if it is a port - it "
             "loses supplies every season and surrenders when they run out. The besieger may instead assault the "
             "walls: quicker, and bloodier. Besiegers who cannot seal a city off suffer in winter.", panel, None),
            fleet,
            ("ENVOYS  Grey cities are neutral. Click one" + (f" - {friend.name} leans your way already -" if friend else "")
             + " and its panel shows its goodwill toward each side. Envoys (100 talents) raise yours, and at 100 the "
             "city joins you with all its troops. Send envoys now, if you can spare the silver.", None,
             lambda: any(me in c.envoys for c in g.cities.values())),
            ("FACTIONS  In every city democrats favour Athens and oligarchs Sparta. The share your friends hold is "
             "the city's loyalty: below 40 it falls into civil strife, below 30 it may change sides. The Fund button "
             "in a city's panel pays your party there - in your own cities, or in enemy cities your forces are next "
             "to. Heavy tribute brings in silver and drains loyalty.", None, None),
            ("YOUR ADVISOR  Not sure what to do next? Press A, or Advisor in the overview (click empty sea to see "
             "it). He names the one order the computer would give in your place, and 'Show me' takes you to it. "
             "Ask him now.", None, lambda: "advice" in self.did),
            ("When your orders are given, press Space to end the season and watch the enemy move. A gold dot marks a "
             "force you moved earlier and have left idle; Tab finds the next one.",
             pygame.Rect(PANEL_X + 10, H - 48, PANEL_W - 20, 42), lambda: g.turn > 0),
            ("A new season. The map has just replayed what the enemy was seen to do, and the Chronicle here keeps "
             "every report (the mouse wheel scrolls it). Winter is hard on campaigns: fleets sail two sea lanes "
             "instead of three, and armies camped before a city they cannot seal off lose men.",
             pygame.Rect(PANEL_X + 6, H - 204, PANEL_W - 12, 154), None),
            ("HOW THE WAR IS WON  These bars are the morale of the two peoples. Lost battles, lost cities and "
             "ravaged land wear it down, and a people with none left gives up. You win by taking the enemy's "
             "capital, by breaking his morale, or by holding the stronger standing when the war ends in 404 BC.",
             pygame.Rect(PANEL_X + 4, 2, PANEL_W - 8, TOP - 4), None),
            ("AT HOME  Click empty sea for the overview. Council shows which party leads at home - the war party "
             "raises units more cheaply, the peace party restores morale - and Diplomacy offers the enemy peace on "
             "terms. Open one of them.", None, lambda: bool(self.did & {"council", "diplomacy"})),
            ("HISTORY  Every city and commander has a short true history: press History beside a city's name, or "
             "click a commander's name. Turn the mouse wheel over the map to zoom, and press H for the rules at "
             "any time. The war is yours.", None, None),
        ]

    def draw_guide(self):
        """The guided opening: a coach's note at the foot of the map, pointing at what it describes."""
        s, steps = self.screen, self.guide_steps()
        text, target, done = steps[self.guide]
        if self.guide_met is None:  # a task already done when its lesson comes up: the lesson is read, not skipped
            self.guide_met = bool(done and done())
        task = bool(done) and not self.guide_met
        if task and done():
            return self.guide_next()
        if target:
            pygame.draw.rect(s, GOLD, target, 2 + (self.tick // 12) % 2, border_radius=6)
        lines = self.wrap(text, 14, 520)
        box = pygame.Rect(260, H - 76 - 19 * len(lines), 560, 64 + 19 * len(lines))
        pygame.draw.rect(s, PARCH, box, border_radius=8)
        pygame.draw.rect(s, COAST, box, 2, border_radius=8)
        self.text(f"Guide  {self.guide + 1} of {len(steps)}", (box.x + 18, box.y + 8), 12, (120, 36, 28), bold=True)
        for i, ln in enumerate(lines):
            self.text(ln, (box.x + 18, box.y + 26 + 19 * i), 14, INK)
        last = self.guide + 1 == len(steps)
        self.button((box.right - 196, box.bottom - 32, 86, 24), "Done" if last else "Skip" if task else "Next",
                    self.guide_next, size=13)
        self.button((box.right - 104, box.bottom - 32, 90, 24), "End guide", lambda: setattr(self, "guide", None), size=13)

    def guide_next(self):
        steps = self.guide_steps()
        self.guide = self.guide + 1 if self.guide + 1 < len(steps) else None
        done = steps[self.guide][2] if self.guide is not None else None
        self.guide_met = bool(done and done())  # judged as the lesson comes up, before the player can act on it

    # ---- orders -------------------------------------------------------------------------

    def select(self, cid):
        self.selected, self.pick, self.dests = cid, no_units(), {}
        self.lead, self.lead_touched = set(), False

    def refresh_orders(self):
        """Recompute where the picked force can go, and who would lead it unless the player has chosen."""
        if not self.lead_touched:
            self.lead = self.natural_lead(self.selected, self.pick)
        self.dests = self.g.destinations(self.g.human, self.selected, self.pick)

    def natural_lead(self, cid, sel):
        """The commanders who go with a force unless the player says otherwise: those of its own arm."""
        g = self.g
        men, ships = any(sel[u] for u in LAND_UNITS), sel["tri"] > 0
        arms = {"land": men, "sea": ships, "both": men or ships}
        return {n for n in g.commanders_at(g.human, cid) if arms[g.commanders[n]["arm"]]}

    def focus(self, cid):
        """Select a city (or Sardis) and bring it to the middle of the map."""
        self.select(cid)
        x, y = self.sardis if cid == "sardis" else self.pos[cid]
        self.pan_to(x - MAP_W / (2 * self.zoom), y - TOP - MAP_H / (2 * self.zoom))

    def set_pick(self, u, n):
        self.pick[u] = n
        self.refresh_orders()

    def pick_all(self, units, ready):
        for u in units or ALL_UNITS:
            self.pick[u] = ready[u] if u in units else 0
        self.refresh_orders()

    def toggle_lead(self, name):
        self.lead ^= {name}
        self.lead_touched = True

    def eyes(self):
        g = self.g
        return frozenset(c.id for c in g.cities.values() if g.sees(g.human, c))

    def undoable(self, action, sound=None):
        """Carry out an order that can be taken back - unless it turns into a fight, changes the map,
        or shows the player something the fog was hiding."""
        g = self.g
        before, eyes, fights, news = pickle.dumps(g), self.eyes(), len(g.battles), len(g.log)
        action()
        told = any(kind != "note" for _, kind, _ in g.log[news:])
        if len(g.battles) > fights or told or self.eyes() - eyes or g.winner:
            self.undo = []
        else:
            self.undo.append(before)
        self.sounds.play(sound)

    def final(self, action, sound=None):
        """Carry out something that cannot be taken back: chance was involved, or the enemy has answered."""
        self.undo = []
        action()
        self.sounds.play(sound)

    def undo_last(self):
        if self.undo and not self.dialogs and not self.play:
            self.g = pickle.loads(self.undo.pop())
            self.select(None)
            self.sounds.play("undo")

    def next_idle(self):
        """Jump to the next of your forces that is still waiting for orders (Tab)."""
        g = self.g
        idle = g.idle(g.human)
        if idle and not self.dialogs and not self.play:
            at = idle.index(self.selected) + 1 if self.selected in idle else 0
            self.focus(idle[at % len(idle)])
            self.sounds.play("click")

    def show_note(self, key):
        """What really happened: a short history of a city, of Sardis, or of a commander."""
        if not self.dialogs:
            name = self.g.cities[key].name if key in self.g.cities else key.capitalize()
            self.ask(f"{name} in history", notes.CITIES.get(key) or notes.PEOPLE[key])

    def show_advice(self):
        """The advisor (A): the one order the computer would give first in the player's place."""
        g, me, foe = self.g, self.g.human, other(self.g.human)
        if self.dialogs or self.play or self.rewind or self.cover or g.winner:
            return
        self.did.add("advice")
        advice = ai.advise(g, me)
        if advice is None:
            return self.ask("Your advisor", "I see nothing more worth doing this season. End it, and we shall see "
                                            "what the enemy does.")
        order, args = advice
        c = g.cities[args[1]] if len(args) > 1 else None
        show, after = (lambda: self.focus(c.id)), ""
        if order == "move":
            dst, sel = g.cities[args[2]], args[3]
            why = g.forecast(me, dst.id, sel, tuple(self.natural_lead(c.id, sel))) if g.is_hostile(me, dst.id, sel) else []
            text = (f"Send {describe(sel)} from {c.name} {'by sea ' if sel['tri'] else ''}to {dst.name}.\n\n"
                    + ("\n\n".join(why) if why else "They are of more use there than where they stand."))
            after = f", then click {dst.name}"

            def show():
                self.focus(c.id)
                self.pick = dict(sel)
                self.refresh_orders()
        elif order == "recruit":
            text = (f"Raise {UNITS[args[2]]['name'].lower()} at {c.name} ({g.recruit_cost(me, c, args[2])} talents). "
                    f"You can afford them and go on paying them, and they are wanted.")
        elif order == "build":
            name, _, _, what = BUILDINGS[args[2]]
            text = f"Spend {g.build_cost(c, args[2])} talents on the {name.lower()} of {c.name}. ({what})"
        elif order == "envoy":
            text = (f"Send envoys to {c.name} ({ENVOY_COST} talents). It leans our way already, and at goodwill "
                    f"100 it joins us with all its troops.")
        elif order == "embassy":
            text = (f"Send an embassy to Sardis ({EMBASSY_COST} talents). The Great King's silver goes to "
                    f"whichever side holds his goodwill.")
            show = lambda: self.focus("sardis")
        elif order == "fund":
            text = f"Fund the {PARTY[me]} in {c.name} ({FUND_COST} talents): " + (
                "its loyalty is wearing thin." if c.owner == me else
                f"{foe}'s hold on it is weak, and silver may loosen it further.")
        elif order == "assault":
            att, dfn = g.assault_odds(me, c.id)
            text = f"Assault the walls of {c.name} now: our {att:.0f} against their {dfn:.0f}."
        elif order == "sally":
            text = (f"Lead the garrison of {c.name} out against the besiegers: our {g.land_power(me, c):.0f} "
                    f"against their {g.land_power(foe, c):.0f}.")
        elif order == "break_out":
            text = (f"Row out and break the blockade of {c.name}: our {g.sea_power(me, c):.0f} against their "
                    f"{g.sea_power(foe, c):.0f}.")
        else:  # change_party
            peace = g.party[me] == "war"
            text = f"Hand the {events.COUNCIL[me]} to the {'peace' if peace else 'war'} party: " + (
                "the people are losing heart, and it will restore them." if peace else
                "the people's spirit has recovered, and the war party raises units more cheaply.")
            show = self.show_council
        self.ask("Your advisor", text, [(f"Show me{after}", show), ("Thank you", None)])

    def toggle_tribute(self):
        self.g.heavy_tribute[self.g.human] = not self.g.heavy_tribute[self.g.human]

    def show_help(self):
        if not self.dialogs:
            for title, text in HELP:
                self.ask(title, text, wide=True)

    def show_council(self):
        g, me = self.g, self.g.human
        if self.dialogs or g.winner:
            return
        self.did.add("council")
        council, now = events.COUNCIL[me], g.party[me]
        then = "peace" if now == "war" else "war"
        text = (f"The {now} party leads the {council}, and {events.party_leader(g, me)} speaks for it.\n\n"
                f"WAR PARTY  Units cost 15% less, and the people take a lost battle more calmly. But if it makes "
                f"peace it has broken its own promises: 4 morale.\n\n"
                f"PEACE PARTY  Morale recovers by half a point each season, and the enemy believes its offers of "
                f"peace. But units cost 10% more.\n\n"
                f"Handing power to the other party costs 3 morale, and the {council} will not vote again for "
                f"three years. If morale falls below 25, the people turn the war party out themselves.")
        ok, why = g.can_change_party(me)
        options = [(f"Hand the {council} to the {then} party", lambda: self.final(lambda: g.change_party(me)))] if ok else []
        self.ask(f"The {council}", text + ("" if ok else f"\n\n{why}"), options + [("Leave things as they are", None)])

    def show_diplomacy(self):
        g, me, foe = self.g, self.g.human, other(self.g.human)
        if self.dialogs or g.winner:
            return
        self.did.add("diplomacy")
        if not g.at_war:
            return self.ask("Diplomacy", f"You are at peace with {foe} until {turn_date(g.truce_until).lower()}. "
                                         f"Sending a force against her cities or fleets will break it.")
        ok, why = g.can_offer_peace(me)
        if not ok:
            return self.ask("Diplomacy", why)
        appeal = g.peace_appeal(foe, "as_is", me)
        mood = ("will answer at the start of her turn" if foe in g.players else
                "is weary of the war and would welcome peace" if appeal >= 15 else
                "is of two minds about peace" if appeal >= 0 else
                "believes she is winning and will want a price for peace")
        text = (f"{foe} {mood}. You hold {len(g.conquests(me))} of her cities; she holds "
                f"{len(g.conquests(foe))} of yours.\n\nA sworn peace lasts five years. Trade reopens between the "
                f"two leagues, both peoples recover their spirit, and either side may break it by attacking.")
        offers = [(label, lambda t=t: self.propose(t)) for t, label in TERMS.items() if g.can_offer_peace(me, t)[0]]
        self.ask("Diplomacy", text, offers + [("Not now", None)])

    def propose(self, terms):
        g, foe = self.g, other(self.g.human)
        self.undo = []
        answer = g.offer_peace(g.human, terms)
        if answer is None:  # the enemy is the other player
            self.ask("Diplomacy", f"Your heralds are on their way. {foe} will give her answer when her turn begins.")
        elif answer:
            self.select(None)
            self.ask("Peace", f"{foe} swears to it. The armies go home, and the peace will hold until "
                              f"{turn_date(g.truce_until).lower()} unless one side breaks it.")
        else:
            self.ask("Diplomacy", f"{foe} sends your heralds home: she will not have peace on those terms.")

    def act(self, action, cid, title):
        """Run a battle action and show what came of it."""
        marks = len(self.g.log), len(self.g.battles)
        self.final(lambda: action(self.g.human, cid))
        self.select(cid)
        self.report(marks, title)

    def report(self, marks, title, also=(), told=(), screens=True):
        """Show what has happened since `marks`: a battle screen for each fight, then any other news."""
        g = self.g
        fights = g.battles[marks[1]:] if screens else []
        for record in fights:
            self.ask("", "", battle=record)
        news = [text for _, kind, text in g.log[marks[0]:] if kind in ("battle", "city") + tuple(also)
                and text not in told and not (fights and "victorious" in text)]
        if news:
            more = f"\n\n(and {len(news) - 9} earlier reports in the chronicle)" if len(news) > 9 else ""
            self.ask(title, "\n\n".join(news[-9:]) + more)
        trials = [t for t in g.trials if g.commanders[t[0]]["side"] == g.human]
        g.trials = [t for t in g.trials if t not in trials]
        for name, where in trials:  # a beaten general answers to the people
            if g.winner or g.commanders[name]["status"] != "active":
                continue
            council = events.COUNCIL[g.human]
            self.ask(f"{name} on trial",
                     f"After the defeat at {where}, his enemies in the {council} demand that {name} answer for it. "
                     f"Condemned, he goes into exile and the people are satisfied. Defended, he keeps his command, "
                     f"but your government spends its credit on him.",
                     [("Let the court have him  (he is exiled; morale +2)", lambda n=name: g.resolve_trial(n, False)),
                      ("Speak in his defence  (he stays; morale -3)", lambda n=name: g.resolve_trial(n, True))])
        if g.winner:
            self.game_over()

    def order(self, dst):
        g, src, sel = self.g, self.selected, dict(self.pick)
        leaders = [n for n in self.lead if n in g.commanders_at(g.human, src)]
        name = g.cities[dst].name

        def go():
            marks = len(g.log), len(g.battles)
            self.undoable(lambda: g.move(g.human, src, dst, sel, leaders), "sail" if sel["tri"] else "march")
            self.select(dst)
            self.report(marks, f"Report from {name}", also=("event",))
        if self.dests[dst]:
            verb = "Sail against" if sel["tri"] else "March on"
            led = f"\n\nLed by {' and '.join(leaders)}." if leaders else ""
            self.ask(f"{verb} {name}?", "\n\n".join(g.forecast(g.human, dst, sel, leaders)) + led,
                     [("Give the order", go), ("Hold back", None)])
        else:
            go()

    # ---- the flow of the game -----------------------------------------------------------

    def new_game(self, side):
        opts = self.options
        two = opts["players"] == 2
        self.g = g = Game(human=ATH if two else side, difficulty=opts["difficulty"], fog=opts["fog"],
                          players=SIDES if two else None, scenario=opts["start"])
        self.dialogs, self.scroll, self.play, self.shown, self.undo = [], 0, None, None, []
        self.zoom, self.cam = 1.0, (0.0, 0.0)
        self.select(None)
        self.take_seats()
        self.guide = 0 if opts["guide"] and not two and opts["start"] == "431" else None
        self.guide_met, self.did = None, set()
        if opts["start"] in INTRO:
            self.ask(*INTRO[opts["start"]], sound="event")
        self.queue_events()

    def take_seats(self):
        """Set up the hand-over between two players (does nothing much for one)."""
        g = self.g
        g.recording = len(g.players) == 2  # with two players every move is kept, to replay to the other
        self.cover = None
        self.pending = {side: [] for side in SIDES}
        self.last_seen = {side: g._snapshot() for side in SIDES}
        self.seat_marks = {side: (len(g.log), len(g.battles)) for side in SIDES}

    def slot_label(self, slot):
        """What a save slot holds, or None if it is empty or from an older version of the rules."""
        try:
            with open(slot_path(slot), "rb") as f:
                head = pickle.load(f)
            assert head["version"] == Game.VERSION
        except Exception:
            return None
        return f"{head['side']}, {head['date']}, {head['difficulty']}"

    def write_save(self, slot):
        g = self.g
        with open(slot_path(slot), "wb") as f:  # a small header first, so slots can be listed without loading wars
            pickle.dump(dict(version=Game.VERSION, side=g.human, date=g.date, difficulty=g.difficulty), f)
            pickle.dump(g, f)

    def show_save(self):
        if self.dialogs or self.play or self.g.winner:
            return
        slots = [(slot, self.slot_label(slot)) for slot in range(1, SLOTS + 1)]
        self.ask("Save the war", "Choose a slot. The game also saves itself at the start of every season; that "
                                 "autosave is offered too when you load.",
                 [(f"Slot {slot}: " + (f"replace {held}" if held else "empty"), lambda n=slot: self.write_save(n))
                  for slot, held in slots] + [("Cancel", None)])

    def show_load(self):
        if self.dialogs or self.play:
            return
        held = [(slot, self.slot_label(slot)) for slot in range(SLOTS + 1)]
        wars = [(f"{'Autosave' if slot == 0 else f'Slot {slot}'}: {label}", lambda n=slot: self.load(n))
                for slot, label in held if label]
        text = "Choose a war to return to." if wars else "There are no saved wars yet."
        if wars and self.g and not self.g.winner:
            text += " The war you are fighting now will be lost unless you have saved it."
        self.ask("Load a saved war", text, wars + [("Cancel", None)])

    def load(self, slot=0):
        try:
            with open(slot_path(slot), "rb") as f:
                pickle.load(f)
                saved = pickle.load(f)
            assert saved.version == Game.VERSION
        except Exception:  # unreadable, or a save from an older version of the rules
            return
        self.g, self.dialogs, self.play, self.shown, self.guide, self.undo = saved, [], None, None, None, []
        self.zoom, self.cam = 1.0, (0.0, 0.0)
        self.select(None)
        self.take_seats()
        self.queue_events()

    def autosave(self):
        self.write_save(0)

    def queue_events(self):
        """Show this season's history. Events that are not the player's call are settled at once."""
        g = self.g
        two = len(g.players) == 2
        for ev in g.due_events():
            if two and ev.side == other(g.human):
                continue  # the other player's decision: it waits for the start of their turn
            if two and ev.side == "both":
                g.fired.add(ev.id)
                self.ask(ev.title, ev.text(g) + "\n\nEither of you may offer the other peace through Diplomacy.",
                         sound="event")
                continue
            if not g.human_decides(ev) or len(ev.options) == 1:
                body = ev.text(g)
                result = g.resolve_event(ev)
                self.ask(ev.title, f"{body}\n\n{result}" if body else result, sound="event")
            else:
                def choose(i, ev=ev):
                    self.ask(ev.title, g.resolve_event(ev, i), first=True)
                    if g.winner:
                        self.game_over()
                self.ask(ev.title, ev.text(g), [(label, lambda i=i: choose(i)) for i, (label, _) in enumerate(ev.options)],
                         sound="event")

    def end_turn(self, sure=False):
        """End the season: the enemy moves and the next season opens, then the map replays what happened."""
        g = self.g
        if g.winner or self.dialogs or self.play or self.cover:
            return
        idle = g.idle(g.human)
        if idle and not sure:  # forces the player has been moving about, and may have forgotten
            names = ", ".join(g.cities[cid].name for cid in idle[:6]) + (" and others" if len(idle) > 6 else "")
            return self.ask("Forces without orders",
                            f"Your forces at {names} have not moved this season. (Press Hold in a city's panel "
                            f"for units that are meant to stay; Tab steps through those still waiting.)",
                            [("End the season anyway", lambda: self.end_turn(sure=True)),
                             ("Show me", self.next_idle)])
        self.undo = []
        self.sounds.play("gong")
        self.scroll = 0
        if len(g.players) == 2:
            return self.end_seat()
        foe = other(g.human)
        self.marks = len(g.log), len(g.battles)
        before = g._snapshot()
        g.trail, g.recording = [], True
        g.end_turn(g.human)
        if not g.winner:
            ai.take_turn(g, foe)
            g.end_turn(foe)
        if not g.winner:
            g.start_round()
        g.recording = False
        self.select(None)
        self.start_playback(before, g.trail)

    def end_seat(self):
        """Two players: this player's turn is over. Sparta's turn closes the season."""
        g, side = self.g, self.g.human
        self.seat_marks[side] = len(g.log), len(g.battles)
        g.end_turn(side)
        self.share_trail([other(side)])       # the other player will see this turn replayed
        self.last_seen[side] = g._snapshot()
        if side == SIDES[-1] and not g.winner:
            g.start_round()
            self.share_trail(SIDES)           # what the new season brings is news to both
        self.select(None)
        if g.winner:
            return self.game_over()
        self.cover = other(side)

    def share_trail(self, sides):
        steps, self.g.trail = self.g.trail, []
        for side in sides:
            self.pending[side] = self.pending[side] + steps

    def begin_seat(self, side):
        """Two players: the hand-over is done. Replay what the other side was seen to do, then play."""
        g = self.g
        self.cover, g.human, self.undo = None, side, []
        self.zoom, self.cam = 1.0, (0.0, 0.0)
        self.select(None)
        steps, self.pending[side] = self.pending[side], []
        self.marks = self.seat_marks[side]
        self.start_playback(self.last_seen[side], steps)

    def finish_turn(self, told):
        """After the replay: the remaining dispatches, trials, peace offers and this season's events."""
        g, me, foe = self.g, self.g.human, other(self.g.human)
        if len(g.players) == 1:
            g.trail = []
        self.report(self.marks, f"Dispatches, {g.date}" if not g.winner else "The last dispatches",
                    also=("event",), told=told, screens=False)
        if g.winner:
            return
        for proposer, terms in [o for o in g.offers if o[0] == foe]:  # the other player has offered peace
            what = {"as_is": "each side keeping what it holds", "restore": "each side returning its conquests",
                    "pay": f"and {foe} pays you {INDEMNITY} talents",
                    "demand": f"and you pay {foe} {INDEMNITY} talents"}[terms]
            self.ask(f"{foe} offers peace", f"Heralds from {foe} propose five years of peace, {what}.",
                     [("Swear the peace", lambda t=terms: g.answer_offer(foe, t, True)),
                      ("Send the heralds away", lambda t=terms: g.answer_offer(foe, t, False))], sound="event")
        terms = g.ai_sues_for_peace(foe) if foe not in g.players else None
        if terms:
            gift = f", and offer {INDEMNITY} talents" if terms == "pay" else ""
            self.ask(f"{foe} sues for peace",
                     f"Heralds from {foe} propose five years of peace, each side keeping what it holds{gift}.",
                     [("Swear the peace", lambda: g.make_peace(terms, foe if terms == "pay" else None)),
                      ("Send the heralds away", None)], sound="event")
        self.queue_events()
        self.autosave()

    def game_over(self):
        g = self.g
        if any(d.get("summary") for d in self.dialogs):
            return
        if os.path.exists(SAVE):
            os.remove(SAVE)
        won = g.winner == g.human
        title = f"{g.winner} victorious" if len(g.players) == 2 else "Victory" if won else "Defeat"
        summary = dict(title=title, text="", wide=False, battle=None, summary=True,
                       sound="win" if won or len(g.players) == 2 else "lose")
        summary["options"] = [("A new war", self.to_title), ("Replay the war", lambda: self.start_rewind(summary)),
                              ("Look over the map", None)]
        self.dialogs.append(summary)

    def start_rewind(self, summary):
        """From the summary: watch the map change hands season by season, from the first to the last."""
        g = self.g
        maps = [h["owners"] for h in g.history] + [{c.id: c.owner for c in g.cities.values()}]
        frames = [("At the outset", maps[0])] + [(turn_date(h["turn"]), after) for h, after in zip(g.history, maps[1:])]
        self.rewind = dict(frames=frames, i=0, t=0, paused=False, back=summary, view=(self.zoom, self.cam))
        self.zoom, self.cam = 1.0, (0.0, 0.0)
        self.select(None)

    def rewind_changes(self, i):
        """The cities that changed hands in season i of the replay: (city, old owner, new owner)."""
        frames = self.rewind["frames"]
        was, now = frames[max(0, i - 1)][1], frames[i][1]
        return [(self.g.cities[cid], was[cid], now[cid]) for cid in now if was[cid] != now[cid]]

    def step_rewind(self, step):
        rw = self.rewind
        rw["i"], rw["t"] = max(0, min(len(rw["frames"]) - 1, rw["i"] + step)), 0

    def pause_rewind(self):
        """Pause or go on; at the end, start again."""
        rw = self.rewind
        if rw["i"] == len(rw["frames"]) - 1:
            rw.update(i=0, t=0, paused=False)
        else:
            rw["paused"] = not rw["paused"]

    def update_rewind(self):
        rw = self.rewind
        if not rw["paused"] and rw["i"] < len(rw["frames"]) - 1:
            rw["t"] += 1
            if rw["t"] >= (45 if self.rewind_changes(rw["i"]) else 12):  # linger where something happened
                self.step_rewind(1)

    def end_rewind(self):
        rw, self.rewind = self.rewind, None
        self.zoom, self.cam = rw["view"]
        self.dialogs.insert(0, rw["back"])

    def draw_rewind(self):
        """The replay's own top bar and side panel: the season, each side's cities, and what changed hands."""
        s, rw = self.screen, self.rewind
        frames, i = rw["frames"], rw["i"]
        last = len(frames) - 1
        label, owners = frames[i]
        pygame.draw.rect(s, BG, (0, 0, W, TOP))
        pygame.draw.line(s, EDGE, (0, TOP - 1), (W, TOP - 1))
        self.text(label, (14, 8), 22, GOLD, bold=True)
        self.bar(250, 15, MAP_W - 270, 10, i / last, GOLD)
        self.text("THE WAR REPLAYED", (PANEL_X + 14, 12), 14, GOLD, bold=True)
        pygame.draw.rect(s, BG, (PANEL_X, TOP, PANEL_W, MAP_H))
        pygame.draw.line(s, EDGE, (PANEL_X, TOP), (PANEL_X, H))
        x, y, w = PANEL_X + 14, TOP + 16, PANEL_W - 28
        for side in (ATH, SPA, NEU):
            held = sum(owner == side for owner in owners.values())
            self.text(side if side != NEU else "Neutral", (x, y), 14, SIDE_LIGHT[side], bold=True)
            self.bar(x + 66, y + 4, 180, 10, held / len(owners), SIDE_COL[side])
            self.text(str(held), (x + w, y), 14, TEXT, bold=True, anchor="topright")
            y += 22
        y += 12
        self.text("Cities changing hands", (x, y), 13, GOLD, bold=True)
        y += 22
        for k in range(i, 0, -1):  # this season's first, then the seasons before it
            changes = self.rewind_changes(k)
            if changes and y + 17 * (len(changes) + 1) > H - 96:
                break
            if changes:
                self.text(frames[k][0], (x, y), 12, TEXT if k == i else EDGE, bold=True)
                y += 16
            for c, old, new in changes:
                what = (f"{c.name} joins {new}" if old == NEU else f"{c.name} breaks away from {old}" if new == NEU
                        else f"{new} takes {c.name}")
                self.text(what, (x + 10, y), 13, SIDE_LIGHT[new] if k == i else DIM)
                y += 17
            y += 4 if changes else 0
        third = (w - 12) // 3
        self.button((x, H - 84, third, 30), "Earlier", lambda: (rw.update(paused=True), self.step_rewind(-1)), i > 0,
                    tip="One season back (left arrow).")
        self.button((x + third + 6, H - 84, third, 30), "Again" if i == last else "Go on" if rw["paused"] else "Pause",
                    self.pause_rewind, tip="Space")
        self.button((x + 2 * (third + 6), H - 84, third, 30), "Later", lambda: (rw.update(paused=True), self.step_rewind(1)),
                    i < last, tip="One season on (right arrow).")
        self.button((x, H - 46, w, 34), "Back to the summary  (Esc)", self.end_rewind, size=16, fill=(112, 78, 40))

    def to_title(self):
        self.g, self.dialogs = None, []

    # ---- input and the frame ------------------------------------------------------------

    def click(self, pos, button):
        modal = bool(self.dialogs)
        if button == 1 and self.slide(pos):
            return
        if self.play and not modal:  # any click hurries the replay to its end
            return self.end_playback()
        for rect, action, in_dialog in reversed(self.buttons):
            if rect.collidepoint(pos) and in_dialog == modal:
                if button == 1:
                    self.sounds.play("click")
                    action()
                return
        if modal or not self.g or self.cover or self.rewind:
            return
        if button != 1:
            return self.select(None)
        cid = self.city_at(pos)
        if cid and cid in self.dests and any(self.pick.values()) and not self.g.winner:
            self.order(cid)
        elif cid:
            self.sounds.play("click")
            self.select(cid)
        elif MAP_RECT.collidepoint(pos) and math.dist(self.scr(self.sardis), pos) <= 15:
            self.select("sardis")
        elif MAP_RECT.collidepoint(pos):
            self.select(None)

    def handle(self, event):
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_f, pygame.K_F11):
            return self.toggle_fullscreen()
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.click(event.pos, 1)
        elif event.type == pygame.MOUSEMOTION and event.buttons[0] and self.slide(event.pos):
            pass  # a volume bar is being dragged
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            self.drag = [event.pos, self.cam, False]  # a right click, unless the mouse moves: then a drag
        elif event.type == pygame.MOUSEMOTION and self.drag and self.g:
            (sx, sy), (cx, cy), _ = self.drag
            if math.dist(event.pos, (sx, sy)) > 4:
                self.drag[2] = True
                self.pan_to(cx - (event.pos[0] - sx) / self.zoom, cy - (event.pos[1] - sy) / self.zoom)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 3 and self.drag:
            moved, self.drag = self.drag[2], None
            if not moved:
                self.click(event.pos, 3)
        elif event.type == pygame.MOUSEWHEEL and self.g:
            if MAP_RECT.collidepoint(self.mouse) and not self.dialogs and not self.play and not self.rewind:
                self.step_zoom(1 if event.y > 0 else -1, self.mouse)
            else:
                self.scroll += event.y * 3
        elif event.type == pygame.KEYDOWN and self.g:
            if self.dialogs:
                if event.key in (pygame.K_SPACE, pygame.K_RETURN) and len(self.dialogs[0]["options"]) == 1:
                    self.answer(self.dialogs[0]["options"][0][1])
            elif self.cover:
                if event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self.begin_seat(self.cover)
            elif self.play:
                if event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_ESCAPE):
                    self.end_playback()
            elif self.rewind:
                if event.key == pygame.K_SPACE:
                    self.pause_rewind()
                elif event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                    self.end_rewind()
                elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    self.rewind["paused"] = True
                    self.step_rewind(1 if event.key == pygame.K_RIGHT else -1)
            elif event.key == pygame.K_SPACE:
                self.end_turn()
            elif event.key == pygame.K_a:
                self.show_advice()
            elif event.key == pygame.K_ESCAPE:
                self.select(None)
            elif event.key == pygame.K_h:
                self.show_help()
            elif event.key == pygame.K_u or (event.key == pygame.K_z and event.mod & (pygame.KMOD_CTRL | pygame.KMOD_META)):
                self.undo_last()
            elif event.key == pygame.K_m:
                self.show_options()
            elif event.key == pygame.K_TAB:
                self.next_idle()
            elif event.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                self.step_zoom(1, self.mouse)
            elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                self.step_zoom(-1, self.mouse)
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN):
                dx = {pygame.K_LEFT: -1, pygame.K_RIGHT: 1}.get(event.key, 0)
                dy = {pygame.K_UP: -1, pygame.K_DOWN: 1}.get(event.key, 0)
                self.pan_to(self.cam[0] + 80 * dx / self.zoom, self.cam[1] + 80 * dy / self.zoom)

    def toggle_fullscreen(self):
        """Fill the whole screen, or go back to a window (F). The picture is scaled to fit either."""
        try:
            pygame.display.toggle_fullscreen()
        except pygame.error:
            pass  # there is no real window to change (a test running without a display)

    def draw(self):
        self.buttons, self.sliders, self.tip = [], [], None
        self.mouse = pygame.mouse.get_pos()
        self.sounds.levels(self.options["music"], self.options["effects"])
        if not self.g:
            self.draw_title()
        elif self.cover and not self.dialogs:
            self.draw_cover()
        elif self.rewind and not self.dialogs:
            self.draw_map()
            self.draw_rewind()
        else:
            self.draw_map()
            self.draw_top()
            self.draw_panel()
            if self.guide is not None and not self.dialogs and not self.play:
                self.draw_guide()
        if self.dialogs:
            self.tip = None
            self.draw_dialog()
        if self.tip:
            self.draw_tip()

    def frame(self):
        self.tick += 1
        if self.play and not self.dialogs:
            self.update_playback()
        if self.rewind and not self.dialogs:
            self.update_rewind()
        self.draw()
        for event in pygame.event.get():
            self.handle(event)
        pygame.display.flip()
        self.clock.tick(30)


def main():
    # Let the picture grow smoothly with the window, and fill the screen in full-screen mode. Left alone,
    # pygame only enlarges it by whole multiples, which on most screens means not at all.
    os.environ.setdefault("SDL_HINT_RENDER_SCALE_QUALITY", "1")  # read by pygame: scale by fractions too
    os.environ.setdefault("SDL_RENDER_SCALE_QUALITY", "linear")  # read by SDL: smooth, not blocky
    pygame.init()
    pygame.display.set_caption("The Peloponnesian War, 431-404 BC")
    pygame.display.set_icon(app_icon(256))
    try:
        screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
        window = Window.from_display_module()
        if window.size[0] > W and window.size[1] > H:  # pygame opens it as large as the screen allows:
            window.size, window.position = (W, H), WINDOWPOS_CENTERED  # start at its own size, where it is sharpest
    except pygame.error:
        screen = pygame.display.set_mode((W, H))
    app = App(screen, Sounds())
    while True:
        app.frame()


if __name__ == "__main__":
    main()
