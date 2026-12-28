"""Sound effects and a short lyre theme, synthesized when the game starts: it ships no audio files."""
import array
import math
import random
import threading

import pygame

RATE = 22050
LYRE = ((1, 1.0), (2, 0.4), (3, 0.2))                     # a plucked string
BRONZE = ((1, 1.0), (2.76, 0.6), (5.4, 0.35))             # struck metal
GONG = ((1, 1.0), (2.01, 0.5), (2.74, 0.35), (4.1, 0.2))


def _tone(freq, ms, volume=0.4, decay=5.0, partials=((1, 1.0),), attack=0.004, slide=0.0, rate=RATE):
    """A decaying note. `partials` are (multiple of freq, weight); `slide` bends the pitch over its length."""
    n = int(rate * ms / 1000)
    weight = sum(w for _, w in partials)
    phase = [0.0] * len(partials)
    out = array.array("h", bytes(2 * n))
    for i in range(n):
        t = i / rate
        f = freq * (1 + slide * i / n)
        v = 0.0
        for k, (mult, w) in enumerate(partials):
            phase[k] += 2 * math.pi * f * mult / rate
            v += w * math.sin(phase[k])
        out[i] = int(32767 * volume * min(1.0, t / attack) * math.exp(-decay * t) * v / weight)
    return out


def _noise(ms, volume=0.3, decay=6.0, smooth=0.5, swell=0.0, seed=1):
    """Filtered noise: `smooth` near 1 is a dull rumble, near 0 a hiss; `swell` (seconds) fades it in."""
    rng = random.Random(seed)
    n = int(RATE * ms / 1000)
    out = array.array("h", bytes(2 * n))
    last = 0.0
    for i in range(n):
        t = i / RATE
        last = smooth * last + (1 - smooth) * rng.uniform(-1, 1)
        out[i] = int(32767 * volume * math.exp(-decay * t) * (min(1.0, t / swell) if swell else 1.0) * last)
    return out


def _layer(*placed):
    """Mix sounds, each starting at its own offset in milliseconds: (offset, samples), ..."""
    starts = [(int(RATE * ms / 1000), part) for ms, part in placed]
    out = array.array("h", bytes(2 * max(at + len(part) for at, part in starts)))
    for at, part in starts:
        for i, v in enumerate(part):
            out[at + i] = max(-32767, min(32767, out[at + i] + v))
    return out


def _bank():
    drum = _layer((0, _tone(85, 170, 0.7, decay=22, slide=-0.4)), (0, _noise(60, 0.25, decay=40, smooth=0.6)))

    def pluck(freq, ms=520, volume=0.3, decay=6.0):
        return _tone(freq, ms, volume, decay, LYRE)
    return {
        "click": _tone(900, 45, 0.22, decay=60),
        "undo": _tone(700, 70, 0.2, decay=40, slide=-0.3),
        "coin": _layer((0, _tone(1320, 90, 0.22, decay=25)), (70, _tone(1760, 150, 0.22, decay=18))),
        "march": _layer((0, drum), (180, drum)),
        "sail": _layer((0, _noise(700, 0.4, decay=3.2, smooth=0.93, swell=0.18)),
                       (0, _noise(700, 0.07, decay=3.0, smooth=0.3, swell=0.25, seed=2))),
        "battle": _layer((0, _noise(380, 0.4, decay=9, smooth=0.25)),
                         (20, _tone(1180, 320, 0.2, decay=12, partials=BRONZE)),
                         (110, _tone(1560, 300, 0.16, decay=13, partials=BRONZE)),
                         (60, _tone(95, 220, 0.45, decay=16, slide=-0.3))),
        "win": _layer((0, pluck(440)), (110, pluck(554)), (220, pluck(659)), (330, pluck(880, 800, 0.32, 4.5))),
        "lose": _layer((0, pluck(330, 600, 0.3, 5)), (180, pluck(262, 600, 0.3, 5)), (360, pluck(220, 900, 0.32, 3.5))),
        "event": _layer((0, pluck(392, 450, 0.24)), (140, pluck(587, 600, 0.24, 5))),
        "gong": _layer((0, _tone(147, 1300, 0.5, decay=2.6, partials=GONG)), (0, _noise(40, 0.15, decay=60, smooth=0.5))),
    }


# The theme: a slow tune in the old Dorian mode (E F G A B C D) over a drone, sixteen bars long.
E3, B3, E4, F4, G4, A4, B4, C5, D5, E5 = 164.81, 246.94, 329.63, 349.23, 392.0, 440.0, 493.88, 523.25, 587.33, 659.25
MELODY = [  # (beat, pitch)
    (0, E4), (1, G4), (2, A4), (3, B4), (4, A4), (5, G4), (6, F4), (7, E4),
    (8, G4), (9, A4), (10, B4), (11, C5), (12, B4), (13, A4), (14, B4),
    (16, E5), (17, D5), (18, C5), (19, B4), (20, A4), (21, B4), (22, G4), (23, A4),
    (24, F4), (25, G4), (26, A4), (27, F4), (28, E4), (30.5, G4), (31, A4),
    (32, B4), (33, C5), (34, B4), (35, A4), (36, G4), (37, A4), (38, B4),
    (40, D5), (41, C5), (42, B4), (43, A4), (44, G4), (45, F4), (46, E4),
    (48, A4), (49, B4), (50, C5), (51, D5), (52, E5), (53, C5), (54, B4), (55, A4),
    (56, G4), (57, F4), (58, G4), (59, F4), (60, E4), (62.5, F4), (63, G4),
]
BEATS, BEAT_SECONDS = 64, 0.66


def _theme():
    """Compose the theme at half the sample rate (plucked strings have no high harmonics to lose),
    wrapping notes that ring past the end round to the start so that it loops without a seam."""
    rate = RATE // 2
    n = int(BEATS * BEAT_SECONDS * rate)
    out = [0] * n
    plucks = {}

    def add(beat, freq, volume):
        if (freq, volume) not in plucks:
            plucks[freq, volume] = _tone(freq, 1700, volume, decay=2.4, partials=LYRE, rate=rate)
        at = int(beat * BEAT_SECONDS * rate)
        for i, v in enumerate(plucks[freq, volume]):
            out[(at + i) % n] += v
    for beat, freq in MELODY:
        add(beat, freq, 0.2)
    for bar in range(BEATS // 4):  # the drone: the keynote on the bar, its fifth half way through
        add(4 * bar, E3, 0.17)
        add(4 * bar + 2, B3, 0.1)
    half = array.array("h", (max(-32767, min(32767, v)) for v in out))
    full = array.array("h", bytes(4 * n))
    full[0::2] = half
    full[1::2] = half
    return full.tobytes()


class Silent:
    """Stands in for Sounds when there is no audio (and in tests)."""

    def play(self, name):
        pass

    def levels(self, music, effects):
        pass


class Sounds:
    def __init__(self):
        self.effects, self.bank = 1.0, {}
        try:  # allowedchanges=0: the mixer converts for the device, so the samples above are always valid
            pygame.mixer.init(RATE, -16, 1, 512, allowedchanges=0)
        except pygame.error:
            return  # no audio device: the game simply stays silent
        self.bank = {name: pygame.mixer.Sound(buffer=wave.tobytes()) for name, wave in _bank().items()}
        self.theme, self.playing, self._composed = None, False, None
        threading.Thread(target=self._compose, daemon=True).start()  # a second or two of work: do it off-stage

    def _compose(self):
        self._composed = _theme()

    def play(self, name):
        if self.effects and name in self.bank:
            self.bank[name].set_volume(self.effects)
            self.bank[name].play()

    def levels(self, music, effects):
        """Set how loud the music and the effects are, each from 0 (silent) to 1. The theme is composed in
        the background, so it begins a moment after launch; turned down to nothing, it stops."""
        self.effects = effects
        if not self.bank:
            return
        if self.theme is None and self._composed is not None:
            self.theme = pygame.mixer.Sound(buffer=self._composed)
        if not self.theme:
            return
        self.theme.set_volume(0.55 * music)
        if music and not self.playing:
            self.theme.play(loops=-1, fade_ms=2000)
            self.playing = True
        elif not music and self.playing:
            self.theme.fadeout(700)
            self.playing = False
