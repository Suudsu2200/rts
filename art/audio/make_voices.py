"""Builds the layered-recording sounds in assets/sfx: every unit's and building's own voice, and
the combat sounds that need wood, stone, flesh or beasts rather than steel.

    ready_<unit>     the unit is trained (one each)
    done_<building>  the building is finished (one each)
    order_<unit>     the unit takes an order other than a plain move (three variants each)

Each sound is a short list of layers, mostly CC0 recordings (samples/cc0, see samples/CREDITS.md),
cut to start on the hit, re-pitched and filtered to sit together. A race keeps a family sound:
Humans steel, leather, bells and a horn; Faedrel wood, breath and glass; the Abyssal Horde growls,
bone, slime and fire. Combat sounds keep the names and jobs they have in sfx.gd.

Run with any Python 3 that has numpy:   python art/audio/make_voices.py [names...]
To add a recording, put its path in the pack folder in a recipe and run once with
--packs <folder holding the unpacked CC0 packs> (needs ffmpeg): it copies in what's missing.
"""
import os
import subprocess
import sys

import numpy as np

import make_sfx as S
from make_sfx import SR, Mix, biquad, env, fm, n_of, noise, reverb, steel, stretch, taxis

HERE = os.path.dirname(os.path.abspath(__file__))
CC0 = os.path.join(HERE, "samples", "cc0")
HART_STEPS = [(1.95, 0.38), (2.6, 0.38), (3.37, 0.28), (3.7, 0.38), (4.1, 0.28), (4.41, 0.38), (4.81, 0.28), (5.07, 0.38)]    # s into his entrance, and how loud
PACKS = {"imp": "kenney_impactsounds/Audio/impact", "foot": "kenney_impactsounds/Audio/footstep_",
         "rpg": "kenney_rpgaudio/Audio/", "beast": "80-CC0-creature-SFX/", "beast2": "80-CC0-creature-sfx-2/",
         "wood": "100-CC0-wood-metal-SFX/", "fall": "75-cc0-breaking-falling-hit-sfx/bfh1_",
         "item": "80-CC0-RPG-SFX/", "slime": "40-cc0-water-splash-slime-sfx/", "mud": "25-CC0-mud-sfx/",
         "air": "Micro Pack - Organic Wooshes/", "bang": "25-CC0-bang-sfx/", "knife": "Micro Pack - Kitchen Knives/"}
pack_root = None
used = set()


def rec(key):
    """A recording as mono floats, starting on its first real sound."""
    used.add(key)
    path = os.path.join(CC0, key.replace(":", "_").replace(" ", "_") + ".wav")
    if not os.path.exists(path):
        pack, name = key.split(":")
        src = os.path.join(pack_root or "", PACKS[pack] + name)
        src += ".wav" if os.path.exists(src + ".wav") else ".ogg"
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                             capture_output=True, check=True).stdout
        x = np.frombuffer(raw, "<i2") / 32768.0
        x = x / np.max(np.abs(x))
        loud = np.nonzero(np.abs(x) > 0.04)[0]
        x = x[max(loud[0] - 40, 0):loud[-1] + 400][:n_of(1.6)].copy()
        k = min(400, len(x))
        x[-k:] *= np.linspace(1, 0, k)
        os.makedirs(CC0, exist_ok=True)
        S.save(path, x * 0.95)
    return S.sample(os.path.join("cc0", os.path.basename(path)[:-4]))


def L(src, at=0.0, gain=1.0, speed=1.0, hi=5500.0, lo=50.0, decay=None):
    """One layer. src: 'pack:name', a list of them (one per variant), or a function(rng, v)."""
    return (src, at, gain, speed, hi, lo, decay)


def render(rng, v, layers, room=0.3, wet=0.08):
    parts = []
    for src, at, gain, speed, hi, lo, decay in layers:
        if isinstance(src, list):
            src = src[v % len(src)]
        x = src(rng, v) if callable(src) else rec(src)
        speed = speed * (1.0 + 0.05 * ((v + 1) % 3 - 1))          # variants differ a little in pitch
        x = stretch(x, speed)
        x = biquad(biquad(biquad(x, "hp", lo), "lp", hi), "lp", hi)
        if decay:
            x = x * env(len(x), decay, 0.0003)
        parts.append((x / max(np.max(np.abs(x)), 1e-9), at, gain))
    m = Mix(max(len(x) / SR + at for x, at, _ in parts) + 0.02)
    for x, at, gain in parts:
        m.add(x, at, gain)
    return reverb(m.buf, rng, room, wet, bright=3500)


# --- Tones used alongside the recordings --------------------------------------------------

def notes(freqs, gap=0.09, ring=0.25, kind="bell"):
    """A little phrase: bell (soft, round), flute (breathy, wooden) or horn."""
    def make(rng, v):
        m = Mix(gap * len(freqs) + ring * 4)
        for k, f in enumerate(freqs):
            n = n_of(ring * 4)
            t = taxis(n)
            if kind == "bell":
                x = fm(f, 2.0, 0.9, n, ring * 0.4) * np.clip(t / 0.003, 0, 1) * np.exp(-t / ring)
            elif kind == "flute":
                x = (np.sin(2 * np.pi * f * t) + 0.2 * np.sin(4 * np.pi * f * t)) \
                    + 0.5 * biquad(noise(rng, n), "bp", f * 2, q=4)
                x = x * np.clip(t / 0.03, 0, 1) * np.exp(-t / ring)
            else:
                p = 2 * np.pi * f * t
                x = sum(np.sin(j * p) / j ** 1.3 for j in range(1, 8)) * np.clip(t / 0.03, 0, 1) * np.exp(-t / ring)
            m.add(x, k * gap, 0.6)
        return m.buf
    return make


def rumble(f0=70.0, f1=38.0, ring=0.25):
    """Low weight under something big."""
    def make(rng, v):
        n = n_of(ring * 4)
        return S.drive(S.osc(S.glide(f0, f1, ring * 0.4, n), n) * env(n, ring, 0.004), 2.0)
    return make


def flame(length=0.4, bright=1400.0):
    """A breath of fire."""
    def make(rng, v):
        n = n_of(length)
        t = taxis(n)
        x = biquad(noise(rng, n), "bp", 350 + bright * np.exp(-t / (length * 0.3)), q=0.8)
        m = Mix(length)
        m.add(x * np.clip(t / 0.03, 0, 1) * np.exp(-t / (length * 0.35)), 0.0, 1.0)
        S.crackle(rng, m, 6, 0.03, length * 0.7, 0.25)
        return m.buf
    return make


def zing(rng, v):
    """A bowstring let go: a bright pluck that starts sharp and settles, its overtones a little stretched as a taut
    string's are, shivering as it dies; and the zip of it off his fingers."""
    n = n_of(0.3)
    t = taxis(n)
    f0 = 415.0 + 13.0 * v + rng.uniform(-3, 3)
    phase = 2 * np.pi * np.cumsum(f0 * (1 + 0.16 * np.exp(-t / 0.018))) / SR
    x = sum(np.sin(k * (1 + 0.0009 * k * k) * phase) * np.exp(-t / (0.12 / k ** 0.3)) / k ** 0.2 for k in range(1, 12))
    x = x * np.clip(t / 0.0012, 0, 1) * (1 + 0.22 * np.sin(2 * np.pi * 31 * t))
    zip_ = biquad(noise(rng, n), "bp", 1700 + 3600 * np.exp(-t / 0.022), q=3) * np.exp(-t / 0.02)
    return x / np.max(np.abs(x)) + 0.35 * zip_ / np.max(np.abs(zip_))


def cut(*keys):
    """Recordings (one per variant) from where they really get going: many of the wet ones begin with 20-40 ms of next
    to nothing, which a short decay leaves you with instead of the squelch."""
    def make(rng, v):
        x = rec(keys[v % len(keys)])
        loud = np.convolve(np.abs(x[:n_of(0.25)]), np.ones(90) / 90, "same")
        x = x[max(int(np.argmax(loud > 0.45 * loud.max())) - n_of(0.004), 0):].copy()
        x[:60] *= np.linspace(0, 1, 60)
        return x
    return make


def stream(length=0.8):
    """Fire pouring under pressure: on at once, wavering while it holds, and out."""
    def make(rng, v):
        n = n_of(length + 0.25)
        t = taxis(n)
        low = biquad(noise(rng, n), "bp", 260 + 40 * v, q=0.7)
        high = biquad(noise(rng, n), "bp", 900 + 500 * np.exp(-t / 0.15), q=0.8)
        flutter = 0.8 + 0.2 * np.sin(2 * np.pi * (11 + v) * t + 2.0 * np.sin(2 * np.pi * 3.1 * t))
        shape = np.clip(t / 0.035, 0, 1) * np.clip((length + 0.2 - t) / 0.3, 0, 1)
        m = Mix(length + 0.25)
        m.add((low / np.max(np.abs(low)) + 0.6 * high / np.max(np.abs(high))) * shape * flutter, 0.0, 1.0)
        S.crackle(rng, m, 9, 0.05, length * 0.9, 0.18)
        return m.buf
    return make


def blade(k, speed=1.0, decay=0.12):
    return lambda rng, v: steel(k + v, speed, 200, 4500, decay)


CLEAN = (0, 5, 1)  # the sword recordings that are one clean strike, with no second contact after it


def point(speed=1.0, decay=0.014):
    """A steel point biting: the first instant of a strike and no ring at all. A blade that rings
    has bounced off; one that stops short has gone in."""
    return lambda rng, v: steel(CLEAN[v % len(CLEAN)], speed * (1.0 + 0.04 * (v // len(CLEAN))), 350, 5500, decay)



def lunge(length=0.2, top=2600.0):
    """The air torn open by a thrust: it swells and climbs all the way to the end and stops dead,
    because the end is where the point goes in. `length` is how long before the hit it starts."""
    def make(rng, v):
        n = n_of(length)
        k = taxis(n) / length
        x = biquad(noise(rng, n), "bp", 450.0 + (top + 120.0 * v - 450.0) * k ** 1.6, q=1.3)
        x = x / np.max(np.abs(x)) * k ** 2.2 * np.clip((1.0 - k) / 0.07, 0, 1)
        m = Mix(length + 0.12)
        m.buf[:n] += x
        swish = stretch(rec("air:Swish %d" % (1 + v % 6)), 0.8)   # a real one, cresting with it
        m.add(swish / np.max(np.abs(swish)), max(length - 0.07, 0.0), 0.6)
        return m.buf
    return make


def rip(length=0.2):
    """Something tough torn along its length: a run of tiny snaps, quick at first and slower as it
    parts, over real cloth and a dragged knife."""
    def make(rng, v):
        m = Mix(length + 0.2)
        at = 0.0
        while at < length:
            k = at / length
            n = n_of(0.012)
            snap = biquad(noise(rng, n), "bp", rng.uniform(900, 2600) * (1.0 - 0.45 * k), q=1.2) * env(n, 0.003, 0.0003)
            m.add(snap / np.max(np.abs(snap)), at, rng.uniform(0.35, 1.0) * (1.0 - 0.6 * k))
            at += rng.uniform(0.003, 0.007) * (1.0 + 1.6 * k)
        cloth = stretch(rec("rpg:cloth%d" % (1 + v % 3)), 1.3)
        m.add(cloth / np.max(np.abs(cloth)), 0.0, 0.6)
        scrape = stretch(rec("knife:Big Knife - Scrape %d" % (4 + v % 5)), 0.6)
        m.add(scrape * env(len(scrape), 0.09, 0.0003) / np.max(np.abs(scrape)), 0.0, 0.5)
        return m.buf
    return make


def indraw(length=0.6):
    """Air pulled into a hole: a breath run backwards, swelling until it's cut off."""
    def make(rng, v):
        n = n_of(length)
        k = taxis(n) / length
        gust = stretch(rec(("beast:breath", "beast2:breath_02")[v % 2]), 0.5)[::-1]
        gust = np.resize(gust[-n:] if len(gust) >= n else np.pad(gust, (n - len(gust), 0)), n)
        air = biquad(noise(rng, n), "bp", 260.0 + 500.0 * k ** 2, q=2.0)
        x = 0.7 * gust / np.max(np.abs(gust)) + air / np.max(np.abs(air))
        return x * k ** 1.8 * np.clip((1.0 - k) / 0.04, 0, 1)
    return make


def synth(fn):
    return lambda rng, v: fn(rng, v)


def gallop(rng, v):
    """One stride at the gallop: two quick beats and a heavy one."""
    m = Mix(0.5)
    for k, (at, g) in enumerate(((0.0, 0.6), (0.095, 0.75), (0.19, 1.0))):
        m.add(stretch(rec("foot:grass_00%d" % ((k + v) % 5)), 0.6), at + rng.uniform(0, 0.008), 0.5 * g)
        m.add(stretch(rec("imp:Soft_heavy_00%d" % ((k + 2 * v) % 5)), 1.15), at, g)
    return m.buf


def snarl(rng, v):
    """A wolf worrying at something: throaty growls run together, rising and tearing off."""
    growls = (("beast2:snore_02", 1.7), ("beast:grunt_05", 1.0), ("beast:monster_03", 1.5), ("beast2:monster_08", 1.0), ("beast:grunt_01", 1.6), ("beast2:roar_06", 2.0))
    m = Mix(0.6)
    for key, speed, gain in ((*growls[v % 6], 1.0), (*growls[(v + 2) % 6], 0.55)):
        x = stretch(rec(key), speed)
        x = biquad(x, "hp", 180)[:n_of(0.46)]
        m.add(x / np.max(np.abs(x)), 0.0, gain)
    n = len(m.buf)
    t = taxis(n)
    shake = 0.7 + 0.3 * np.cos(2 * np.pi * (8.5 + 0.5 * (v % 3)) * t)      # its head going from side to side
    y = S.drive(m.buf / np.max(np.abs(m.buf)) * 1.6, 1.6)
    return y * shake * np.clip(t / 0.012, 0, 1) * np.clip((0.44 - t) / 0.2, 0, 1)


def bound(rng, v):
    """Paws: two together, and two more."""
    m = Mix(0.4)
    for k, (at, g) in enumerate(((0.0, 0.8), (0.028, 0.6), (0.2, 1.0), (0.238, 0.7))):
        m.add(stretch(rec("imp:Soft_medium_00%d" % ((k + 2 * v) % 5)), 1.1), at + rng.uniform(0, 0.006), g)
        m.add(stretch(rec("foot:grass_00%d" % ((k + v) % 5)), 0.8), at, 0.45 * g)
    return m.buf


def clops(key, count, gap, speed=1.0):
    """Hooves."""
    def make(rng, v):
        m = Mix(count * gap + 0.3)
        for k in range(count):
            m.add(stretch(rec("%s_00%d" % (key, (k + v) % 5)), speed * rng.uniform(0.95, 1.05)),
                  k * gap * (1.0 if k % 2 == 0 else 0.86), 0.9 if k % 2 == 0 else 0.65)
        return m.buf
    return make


def flaps(count, gap, speed=1.0):
    """Wingbeats."""
    def make(rng, v):
        m = Mix(count * gap + 0.4)
        for k in range(count):
            m.add(stretch(rec("rpg:cloth%d" % (1 + (k + v) % 3)), speed), k * gap, 1.0 - 0.2 * k)
        return m.buf
    return make


def k5(name, first=0):
    """The five takes of one of Kenney's impacts."""
    return ["imp:%s_00%d" % (name, (first + i) % 5) for i in range(5)]


METAL = ["imp:Metal_heavy_00%d" % i for i in range(4)]


# --- Orders: short, dry, close. Heard hundreds of times a game, so nothing shrill or long --------

ORDER = {
    # Humans
    "worker": [L(k5("Wood_light"), 0, 0.7, 1.1), L(["rpg:handleSmallLeather", "rpg:handleSmallLeather2", "rpg:dropLeather"], 0.05, 0.7, 1.0, 3500)],
    "archer": [L(["rpg:creak3", "rpg:creak1", "rpg:creak2"], 0, 0.7, 1.25, 3000, decay=0.12), L(k5("Wood_light"), 0.16, 0.5, 1.4)],
    "paragon_swordsman": [L(["rpg:drawKnife2", "rpg:drawKnife1", "rpg:drawKnife3"], 0, 0.5, 0.72, 3200), L(k5("Plate_medium"), 0.13, 0.4, 0.75, 2400), L(notes([196.0, 293.7], 0.0, 0.32, "horn"), 0.12, 0.3, 1.0, 1300)],
    "grey_hawk": [L(lambda rng, v: S.soften(S.screech(rng, v), 2300)[:n_of(0.22)], 0, 0.42, 1.18, 2700), L(flaps(2, 0.09, 1.1), 0, 0.6, 1.0, 2300)],
    "descended": [L(k5("Plate_medium"), 0, 0.4, 0.75, 2300), L(flame(0.35, 1300), 0.02, 0.35, 0.9, 1900, 100), L(notes([220.0, 293.7], 0.08, 0.4, "horn"), 0.05, 0.4, 1.0, 1200)],
    "seraphim": [L(flaps(2, 0.14, 0.6), 0, 0.6, 1.0, 1900), L(notes([293.7, 440.0], 0.08, 0.4, "flute"), 0.05, 0.55, 1.0, 2200), L(notes([146.8], 0.0, 0.32, "horn"), 0.03, 0.3, 1.0, 1100)],
    "paragon_archer": [L(["air:Swish 1", "air:Swish 5", "air:Swish 3"], 0, 0.6, 0.55, 2400), L(notes([220.0, 293.7], 0.0, 0.32, "horn"), 0.06, 0.4, 1.0, 1300), L(k5("Soft_medium"), 0.02, 0.4, 0.8, 1800)],
    "paragon_mage": [L(notes([196.0, 293.7, 392.0], 0.06, 0.4, "horn"), 0.04, 0.4, 1.0, 1200), L("air:Gentle Swish", 0.0, 0.6, 0.55, 2000), L(rumble(60, 78, 0.2), 0, 0.4)],
    "paragon_cleric": [L(notes([293.7, 440.0, 587.3], 0.07, 0.4, "flute"), 0.04, 0.6, 1.0, 2300), L(notes([146.8, 220.0], 0.0, 0.32, "horn"), 0.04, 0.35, 1.0, 1200), L("air:Gentle Swish", 0.0, 0.5, 0.6, 2000)],
    "swordsman": [L(["rpg:drawKnife3", "rpg:drawKnife2", "rpg:drawKnife1"], 0, 0.6, 0.9, 4000), L(blade(1, 1.0, 0.09), 0.14, 0.7), L(k5("Plate_light"), 0.14, 0.4)],
    "cleric": [L(["rpg:bookOpen", "rpg:bookPlace1", "rpg:bookPlace2"], 0, 0.5, 1.0, 3000), L(notes([659.3, 880.0], 0.08, 0.14), 0.05, 0.6)],
    "mage": [L(notes([392.0, 587.3, 554.4], 0.055, 0.12), 0, 0.6), L("air:Gentle Swish", 0.0, 0.5, 0.9, 3000)],
    "salamander": [L(["beast:roar_01", "beast:troll_01", "beast2:monster_09"], 0, 1.0, 0.85, 2200), L(flame(0.3, 900), 0.12, 0.45)],
    "baloth": [L(["beast2:roar_06", "beast2:roar_04", "item:creature_roar_03"], 0, 1.0, 0.7, 1800, decay=0.3), L(rumble(60, 34, 0.15), 0, 0.5)],
    # Faedrel
    "mycolid": [L(["slime:bubble_01", "slime:bubble_02", "slime:bubble_03"], 0, 0.8, 1.0, 3000), L(k5("Soft_medium"), 0.02, 0.5, 1.3)],
    "wolf": [L(["beast:barking_01", "beast2:monster_15", "beast2:misc_12"], 0, 1.0, 0.8, 2600)],
    "dryad": [L(["rpg:creak3", "rpg:creak2", "rpg:creak1"], 0, 0.35, 1.1, 2600, decay=0.12), L(notes([587.3, 740.0], 0.07, 0.11, "flute"), 0.03, 0.7)],
    "fae": [L(notes([1174.7, 1480.0, 1318.5], 0.045, 0.07), 0, 0.5, 1.0, 4000), L(flaps(2, 0.05, 2.2), 0, 0.45)],
    "wisp": [L(notes([880.0, 1108.7], 0.06, 0.16, "flute"), 0, 0.6), L(["beast:breath", "beast2:breath_02", "beast:breath"], 0, 0.3, 1.2, 2500)],
    "treant": [L(["wood:wood_misc_07", "wood:wood_misc_06", "wood:wood_misc_03"], 0, 0.8, 0.55, 1800), L(["beast2:grunt_07", "beast2:grunt_08", "beast:grunt_02"], 0.02, 0.6, 0.65, 1400)],
    "centaur": [L(clops("foot:grass", 2, 0.13, 0.7), 0, 0.8, 1.0, 3000), L(["beast2:grunt_08", "beast:hurt_04", "beast:troll_03"], 0.05, 0.6, 0.8, 1900)],
    "tender": [L(k5("Wood_medium"), 0, 0.7, 0.9, 2500), L(notes([440.0, 587.3], 0.09, 0.14, "flute"), 0.06, 0.5)],
    "gryphon": [L(lambda rng, v: S.soften(S.screech(rng, v), 2300)[:n_of(0.32)], 0, 0.55, 1.05, 2600), L(flaps(2, 0.13, 0.9), 0, 0.7, 1.0, 2500)],
    # The Abyssal Horde
    "drudge": [L(["beast:cute_02", "beast:cute_08", "beast:cute_06"], 0, 0.9, 0.85, 2800), L("item:chain_02", 0.05, 0.12, 0.7, 4000)],
    "gnawer": [L(["beast:misc_03", "beast2:misc_19", "beast2:misc_21"], 0, 0.8, 1.05, 2800), L(["beast:eat_02", "beast:eat_01", "beast:eat_02"], 0.08, 0.35, 1.3, 2600)],
    "souldrinker": [L(["beast2:snore_02", "beast2:weird_06", "beast2:misc_11"], 0, 0.8, 0.75, 1900, decay=0.22), L(["beast:breath", "beast2:breath_02", "beast:breath"], 0.05, 0.4, 0.75, 2500)],
    "engine": [L(["wood:tools_01", "wood:tools_05", "wood:tools_09"], 0, 0.5, 0.75, 3000), L(k5("Metal_heavy"), 0.1, 0.8, 0.7, 2500), L(["rpg:creak2", "rpg:creak1", "rpg:creak2"], 0.08, 0.35, 0.6, 2000, decay=0.2)],
    "wildfire": [L(flame(0.35, 1500), 0, 0.9), L(["beast2:weird_07", "beast2:weird_08", "beast2:weird_09"], 0.02, 0.35, 0.8, 1800)],
    "broodmother": [L(["beast:burble_02", "beast:burp_02", "beast:burble_01"], 0, 0.8, 0.7, 2000, decay=0.25), L(["slime:slime_03", "slime:slime_06", "slime:slime_09"], 0.06, 0.4, 0.8, 2500)],
    "hart": [L(["beast:breath", "beast2:breath_02", "beast:breath"], 0, 0.8, 0.62, 2400), L(notes([293.7, 440.0], 0.11, 0.2, "flute"), 0.05, 0.5, 1.0, 2600), L(k5("Soft_medium"), 0.16, 0.4, 0.8, 1800)],
    "bear": [L(["beast2:grunt_07", "beast2:grunt_08", "beast:grunt_05"], 0, 1.0, 0.72, 2000), L(["beast:breath", "beast2:breath_02", "beast:breath"], 0.14, 0.4, 0.6, 1800)],
    "golem": [L(["item:item_stone_01", "item:item_stone_02", "item:item_stone_03"], 0, 0.6, 0.55, 1800), L(rumble(62, 50, 0.12), 0.02, 0.9), L(notes([146.8, 220.0], 0.09, 0.2), 0.05, 0.3, 1.0, 1800)],
    "imp": [L(["beast:cute_04", "beast:cute_02", "beast:cute_06"], 0, 0.8, 1.3, 3200, decay=0.16), L(flaps(2, 0.07, 1.8), 0, 0.4, 1.0, 3000)],
    "gorewheel": [L(rumble(80, 60, 0.12), 0, 0.6), L("item:chain_02", 0, 0.16, 0.75, 3000), L(["beast:cute_08", "beast:cute_02", "beast:cute_08"], 0.08, 0.7, 0.95, 2800)],
    "broodling": [L(["beast:bug_01", "beast:bug_04", "beast2:bug_10"], 0, 0.6, 0.75, 2800)],
    "hellpriest": [L(["beast:troll_02", "beast:troll_03", "beast2:weird_08"], 0, 0.8, 0.85, 2300), L(k5("Bell_heavy"), 0.06, 0.3, 0.6, 1800, decay=0.2)],
}

# --- Units trained: the unit's own sound at more length, over a hint of its race's call ----------

HORN = lambda f: L(notes([f, f * 1.5], 0.13, 0.22, "horn"), 0, 0.42, 1.0, 1800)
FLUTE = lambda f: L(notes([f, f * 1.5], 0.12, 0.25, "flute"), 0, 0.42, 1.0, 3000)
DRUM = lambda f: L(rumble(f, f * 0.55, 0.2), 0, 0.55, 1.0, 900)

READY = {
    "worker": [HORN(220.0), L("wood:wood_hammer_01", 0.02, 0.6), L("wood:wood_hammer_02", 0.2, 0.7), L("rpg:dropLeather", 0.3, 0.5)],
    "archer": [HORN(261.6), L("rpg:creak1", 0, 0.6, 1.0, 3000), L(synth(S.bow), 0.38, 0.6), L("air:Swish 2", 0.38, 0.4, 1.1, 4000)],
    "swordsman": [HORN(196.0), L("rpg:drawKnife3", 0, 0.7, 0.75, 4500), L(blade(0, 0.9, 0.22), 0.26, 0.85), L("imp:Plate_heavy_001", 0.27, 0.5)],
    "cleric": [L("imp:Bell_heavy_000", 0, 0.7, 1.3, 3000), L(notes([523.3, 659.3, 784.0], 0.11, 0.3), 0.12, 0.45), L("rpg:bookClose", 0.05, 0.4)],
    "grey_hawk": [HORN(293.7), L(lambda rng, v: S.soften(S.screech(rng, v), 2300)[:n_of(0.35)], 0.22, 0.42, 1.12, 2600), L(flaps(3, 0.12, 1.0), 0.05, 0.7, 1.0, 2300)],
    "seraphim": [L(notes([293.7, 440.0, 587.3, 740.0], 0.12, 0.6, "flute"), 0.05, 0.7, 1.0, 2400), HORN(146.8), L(flaps(3, 0.2, 0.55), 0.25, 0.8, 1.0, 1700)],
    "mage": [L(notes([293.7, 440.0, 587.3, 830.6], 0.08, 0.28), 0, 0.6), L("air:Twirl 2", 0, 0.45, 0.8, 3000), L(rumble(110, 60, 0.15), 0.3, 0.35)],
    "salamander": [DRUM(80), L("beast2:roar_04", 0, 1.0, 0.75, 2200), L(flame(0.7, 1500), 0.3, 0.6)],
    "baloth": [L("beast2:roar_05", 0, 1.0, 0.65, 1800), L(rumble(60, 28, 0.35), 0, 0.7)],
    "mycolid": [FLUTE(392.0), L("slime:bubble_02", 0.05, 0.7), L("slime:bubble_01", 0.25, 0.6, 1.2), L("imp:Soft_medium_002", 0.02, 0.5)],
    "wolf": [L("beast:howl", 0, 1.0, 0.72, 2600), L("beast:barking_01", 0.62, 0.4, 0.85, 2400)],
    "dryad": [FLUTE(587.3), L("rpg:creak2", 0.05, 0.4, 0.9, 2600), L("foot:grass_002", 0.3, 0.6)],
    "fae": [L(notes([1046.5, 1318.5, 1568.0, 1318.5], 0.07, 0.14), 0, 0.5, 1.0, 4500), L(flaps(5, 0.05, 2.2), 0, 0.5)],
    "wisp": [L(notes([659.3, 880.0, 1108.7], 0.1, 0.3, "flute"), 0, 0.6), L("beast:breath", 0.1, 0.35, 0.8, 2500), L("imp:Glass_light_001", 0.28, 0.25, 0.9, 4000)],
    "treant": [L("wood:wood_misc_09", 0, 0.8, 0.5, 1800), L("beast2:monster_20", 0.1, 0.5, 0.6, 1300), L("fall:wood_falling_01", 0.35, 0.4, 0.8, 3000), L("imp:Wood_heavy_001", 0.6, 0.9, 0.7)],
    "centaur": [FLUTE(293.7), L(clops("foot:grass", 5, 0.14, 0.7), 0, 0.8, 1.0, 3000), L("beast2:grunt_08", 0.35, 0.5, 0.75, 1800), L(blade(3, 0.85, 0.1), 0.7, 0.4)],
    "tender": [FLUTE(440.0), L("imp:Wood_medium_001", 0, 0.7, 0.8), L("imp:Wood_medium_003", 0.3, 0.8, 0.8), L("foot:grass_001", 0.38, 0.5)],
    "gryphon": [L(lambda rng, v: S.soften(S.screech(rng, v), 2600), 0.12, 0.6, 0.95, 2800), L(flaps(4, 0.17, 0.8), 0, 0.85, 1.0, 2500)],
    "drudge": [DRUM(90), L("beast:cute_04", 0.02, 0.8, 0.75, 2600), L("item:chain_03", 0.2, 0.18, 0.7, 4000)],
    "gnawer": [DRUM(110), L("beast2:misc_19", 0, 0.7, 1.0, 2800), L("beast2:misc_21", 0.14, 0.6, 1.15, 2800), L("beast:misc_03", 0.27, 0.7, 1.1, 2800)],
    "souldrinker": [DRUM(65), L("beast:breath", 0, 0.5, 0.5, 2300), L("beast2:snore_02", 0.12, 0.9, 0.6, 1800), L("beast2:weird_06", 0.35, 0.35, 0.7, 2000)],
    "engine": [DRUM(70), L("wood:tools_01", 0, 0.5, 0.8, 3500), L("wood:tools_05", 0.14, 0.5, 0.75, 3500), L("rpg:creak2", 0.2, 0.45, 0.55, 2000), L("imp:Metal_heavy_002", 0.55, 0.9, 0.6), L(flame(0.6, 1200), 0.58, 0.6)],
    "hart": [FLUTE(293.7), L("beast:howl", 0.25, 0.7, 0.5, 1800), L(notes([293.7, 440.0, 587.3], 0.22, 0.4, "flute"), 0.5, 0.5, 1.0, 2600), L(rumble(58, 44, 0.3), 0.2, 0.5)],
    "bear": [DRUM(75), L("beast2:roar_06", 0.05, 1.0, 0.72, 2200), L(k5("Soft_heavy"), 0.75, 0.6, 0.7, 1500)],
    "golem": [L(["fall:rock_falling_01"], 0, 0.6, 0.6, 1800, decay=0.4), L(rumble(45, 75, 0.25), 0.1, 0.9), L(notes([146.8, 220.0, 293.7, 440.0], 0.12, 0.35), 0.35, 0.5, 1.0, 2400), L(k5("Soft_heavy"), 0.75, 0.9, 0.7, 1500)],
    "imp": [DRUM(105), L(flaps(3, 0.09, 1.7), 0, 0.5, 1.0, 3000), L("beast:cute_04", 0.12, 0.8, 1.3, 3200), L("beast:cute_06", 0.36, 0.6, 1.45, 3200), L(flame(0.3, 1700), 0.5, 0.4)],
    "gorewheel": [DRUM(65), L(rumble(60, 90, 0.2), 0, 0.8), L(flame(0.7, 1500), 0.15, 0.6), L("item:chain_03", 0.1, 0.18, 0.7, 3000), L("beast:cute_08", 0.55, 0.8, 0.9, 2800)],
    "wildfire": [DRUM(100), L(flame(0.8, 2000), 0, 0.9), L("beast2:weird_07", 0.15, 0.4, 0.7, 1800)],
    "broodmother": [DRUM(60), L("beast:burble_01", 0, 0.8, 0.6, 2000), L("slime:slime_06", 0.25, 0.5, 0.7, 2600), L("beast:bug_04", 0.5, 0.22, 0.6, 2500)],
    "broodling": [L("beast:bug_01", 0, 0.6, 0.7, 2800), L("slime:slime_03", 0.02, 0.4, 1.1, 2800)],
    "hellpriest": [DRUM(75), L("imp:Bell_heavy_003", 0, 0.6, 0.55, 1800), L("beast:troll_02", 0.15, 0.8, 0.75, 2200), L(flame(0.4, 1000), 0.45, 0.4)],
}

# --- Buildings finished: a last blow of work, then what the place is for --------------------------

DONE = {
    # Humans: the last nail, then the building's trade
    "hq": [L("imp:Plank_medium_000", 0, 0.8, 0.8), L(notes([196.0, 293.7, 392.0], 0.16, 0.4, "horn"), 0.12, 0.7, 1.0, 2000), L("imp:Bell_heavy_001", 0.45, 0.5, 0.8, 2500)],
    "depot": [L("wood:wood_hammer_01", 0, 0.7), L("wood:wood_hammer_02", 0.16, 0.8), L("imp:Wood_heavy_002", 0.36, 1.0, 0.85), L("rpg:handleCoins", 0.42, 0.25, 0.9, 4500)],
    "barracks": [L("wood:wood_hammer_02", 0, 0.7), L("rpg:doorClose_4", 0.15, 0.8, 0.8), L(blade(2, 0.9, 0.15), 0.42, 0.6), L(blade(5, 1.0, 0.2), 0.58, 0.6), HORN(174.6)],
    "armory": [L("imp:Metal_medium_000", 0, 0.8, 0.9, 4000), L("imp:Metal_medium_002", 0.2, 0.7, 0.95, 4000), L(blade(4, 0.7, 0.3), 0.42, 0.9), L(flame(0.5, 1800), 0.5, 0.35)],
    "watchtower": [L("wood:wood_hammer_01", 0, 0.7, 1.1), L("rpg:creak1", 0.12, 0.45, 0.8, 2600), L("imp:Bell_heavy_002", 0.36, 0.6, 1.6, 3000), L("imp:Bell_heavy_004", 0.54, 0.5, 1.6, 3000)],
    "reliquary": [L("fall:rock_hit_01", 0, 0.5, 0.7, 2000), L("rpg:doorClose_4", 0.12, 0.6, 0.6, 1600), L(notes([146.8, 220.0, 293.7, 440.0], 0.15, 0.8, "flute"), 0.2, 0.6, 1.0, 2300), L(notes([146.8, 220.0], 0.0, 0.9, "horn"), 0.3, 0.5, 1.0, 1300)],
    "vigil": [L("fall:rock_hit_01", 0, 0.5, 0.7, 2000), L(notes([146.8, 220.0, 293.7], 0.2, 0.6, "flute"), 0.1, 0.6, 1.0, 2300), HORN(146.8)],
    "tower": [L("fall:rock_hit_01", 0, 0.7, 0.8), L(notes([220.0, 329.6, 466.2, 659.3], 0.1, 0.4), 0.1, 0.6), L("air:Twirl 1", 0.1, 0.4, 0.6, 2600)],
    "bestiary": [L("wood:wood_slam_02", 0, 0.8, 0.8), L("item:chain_03", 0.1, 0.15, 0.7, 4000), L("beast2:grunt_07", 0.25, 0.6, 0.8, 1900), L(clops("foot:concrete", 4, 0.12, 0.8), 0.5, 0.5, 1.0, 3000)],
    # Faedrel: it grows, creaks and settles, then its own note
    "grove": [L("wood:wood_misc_09", 0, 0.7, 0.5, 1800), L("foot:grass_003", 0.15, 0.5, 0.6), L(notes([293.7, 440.0, 587.3, 740.0], 0.14, 0.45, "flute"), 0.2, 0.6)],
    "lantern": [L("slime:bubble_03", 0, 0.6, 0.8), L(notes([784.0, 1174.7], 0.1, 0.35), 0.12, 0.6, 1.0, 3500), L("beast:breath", 0.05, 0.3, 0.7, 2300)],
    "hollow": [L("wood:wood_misc_07", 0, 0.8, 0.6, 2000), L("beast:howl", 0.25, 0.55, 0.6, 1600), L("mud:mud_05", 0.05, 0.4, 0.8, 2500)],
    "enchanted": [L("rpg:creak2", 0, 0.4, 0.7, 2300), L(notes([587.3, 740.0, 880.0, 1174.7, 880.0], 0.09, 0.3), 0.08, 0.55, 1.0, 3800), L(notes([293.7], 0.1, 0.5, "flute"), 0.1, 0.4)],
    "thornspire": [L("fall:wood_breaking_01", 0, 0.6, 0.7, 3200), L("wood:wood_cracking_04", 0.2, 0.5, 0.6, 3500), L("imp:Wood_heavy_003", 0.32, 1.0, 0.8), L(notes([220.0], 0.1, 0.3, "flute"), 0.3, 0.35)],
    "moonwell": [L("slime:splash_03", 0, 0.6, 0.7, 2800), L("slime:bubble_01", 0.25, 0.35, 0.8), L(notes([440.0, 659.3, 987.8], 0.17, 0.5), 0.15, 0.55, 1.0, 3200)],
    "ancient": [L("wood:wood_misc_09", 0, 0.8, 0.4, 1500), L("beast2:monster_20", 0.2, 0.7, 0.5, 1100), L("fall:wood_falling_01", 0.5, 0.35, 0.7, 2600), L(rumble(60, 32, 0.4), 0.75, 0.8)],
    # The Abyssal Horde: it claws up out of the pit
    "hellmaw": [L("beast2:roar_05", 0.05, 1.0, 0.55, 1500), L(rumble(55, 26, 0.5), 0, 0.9), L(flame(1.0, 1500), 0.4, 0.6)],
    "totem": [L("imp:Wood_medium_002", 0, 0.8, 0.6), L("imp:Wood_medium_004", 0.13, 0.8, 0.7), L("imp:Wood_light_001", 0.24, 0.7, 0.7), DRUM(80), L("beast:breath", 0.25, 0.4, 0.55, 2000)],
    "warren": [L("mud:mud_10", 0, 0.7, 0.7, 2600), L("mud:mud_14", 0.18, 0.6, 0.8, 2600), L("beast2:misc_21", 0.35, 0.45, 0.95, 2600), L("beast:cute_08", 0.52, 0.6, 0.8, 2600)],
    "bonespire": [L("fall:wood_breaking_03", 0, 0.7, 0.9, 3200), L("imp:Plank_medium_002", 0.2, 0.9, 1.1), L("air:Slash", 0.3, 0.4, 0.7, 3000), DRUM(85)],
    "altar": [L("imp:Bell_heavy_000", 0, 0.8, 0.45, 1500), L("slime:slime_08", 0.2, 0.4, 0.7, 2300), L("beast2:snore_02", 0.3, 0.45, 0.55, 1500)],
    "works": [L("imp:Metal_heavy_000", 0, 0.9, 0.6), L("imp:Metal_heavy_003", 0.25, 0.9, 0.55), L("item:chain_03", 0.3, 0.2, 0.6, 4000), L("rpg:creak2", 0.35, 0.35, 0.5, 1800), L(flame(0.8, 1700), 0.45, 0.7)],
    "nest": [L("slime:slime_09", 0, 0.7, 0.6, 2400), L("beast:burble_01", 0.15, 0.6, 0.6, 1900), L("beast:bug_04", 0.4, 0.25, 0.6, 2500), L("beast:bug_01", 0.62, 0.2, 0.7, 2600)],
}

# --- Combat: replaces the synthetic versions in make_sfx.py ----------------------------------------

COMBAT = {
    # name: (variants, longest, layers)
    "archer_fall": (3, 1.1, [L(["rpg:cloth1", "rpg:cloth2", "rpg:cloth3"], 0, 0.6, 0.8, 3000), L(k5("Soft_medium"), 0.3, 0.55, 0.85), L(k5("Soft_heavy"), 0.62, 0.9, 0.9, 2200), L(["rpg:cloth3", "rpg:cloth1", "rpg:cloth2"], 0.6, 0.45, 0.65, 2600), L(k5("Wood_light"), 0.38, 0.5, 0.95, 3200)]),
    # Loosed: the arrow's whoosh first of all, a soft knock of wood and only a hint of the string
    # under it. (The draw is silent: any creak there is heard before every shot, and grates.)
    "bow": (6, 0.3, [L(["air:Swish 1", "air:Swish 2", "air:Swish 3", "air:Swish 4", "air:Swish 5", "air:Swish 6"], 0, 1.0, 1.25, 4200, 350, 0.09), L(k5("Wood_light"), 0, 0.4, 1.1, 2600, decay=0.04), L(k5("Soft_medium"), 0, 0.35, 1.2, 1800, decay=0.05), L(synth(S.bow), 0, 0.12, 1.0, 1800), L(zing, 0.004, 0.62, 1.0, 7000, 420)]),
    # An arrow bites: a nick of the blade, a crunch and a wet squelch, over a light punch. The wet has to lead, or the
    # punch and the bowstring still ringing bury it. No steel or knock of wood: that sounded like glancing off armour.
    "arrow_hit": (6, 0.26, [L(k5("Punch_medium"), 0, 0.55, 1.2, 2000, 70, 0.04), L(cut("rpg:knifeSlice2", "rpg:knifeSlice"), 0, 0.4, 0.95, 5000, 700, 0.02),
                            L(cut("beast:eat_01"), 0.004, 0.75, 1.05, 5200, 500, 0.05),
                            L(cut("mud:mud_02", "mud:mud_05", "mud:mud_08", "mud:mud_10", "mud:mud_06"), 0.012, 0.6, 1.35, 4500, 350, 0.06)]),
    "pick": (6, 0.25, [L(synth(S.pick), 0, 0.6), L(["item:item_stone_01", "item:item_stone_02", "item:item_stone_03", "item:item_stone_04"], 0, 0.5, 0.9, 2800, 200, 0.05), L(k5("Mining"), 0, 0.35, 1.7, 2500, 150, 0.05)]),
    "death": (4, 0.7, [L(k5("Soft_heavy"), 0, 0.9, 0.95), L(synth(S.death), 0, 0.7), L(k5("Plate_medium"), 0.14, 0.4, 0.9, 3500)]),
    # The Dire Wolf: teeth meet and flesh gives on the first sample, and a snarl tears on behind them
    # as it shakes. Each growl is a rough, throaty recording (a hum would sound like a dog's toy).
    "wolf_maul": (6, 0.5, [L(k5("Wood_light"), 0, 0.5, 1.15, 5000, 500, 0.018), L(k5("Punch_medium"), 0, 0.8, 1.0, 3200, decay=0.07), L(["mud:mud_05", "mud:mud_02", "mud:mud_08", "mud:mud_03", "mud:mud_10", "mud:mud_06"], 0.004, 0.4, 1.0, 3000, 150, 0.06),
                           L(snarl, 0.012, 0.95, 1.0, 4200, 110)]),
    "wolf_run": (5, 0.34, [L(bound, 0, 1.0, 1.0, 2600)]),
    "wolf_fall": (3, 1.0, [L(["beast:hurt_02", "beast:hurt_04", "beast:hurt_01"], 0, 0.7, 0.85, 2600, decay=0.2), L(k5("Soft_medium"), 0.16, 0.4, 0.8), L(k5("Soft_heavy"), 0.38, 1.0, 0.8, 2200), L(["foot:grass_000", "foot:grass_002", "foot:grass_004"], 0.39, 0.35, 0.5, 2600, 200)]),
    # A castle's portcullis: iron sliding up in stone, muffled, and the weight of it set down again
    # 1.46 s later, when base_life.gd's gate lands. No ratchet and no squeal: it plays all game long.
    "gate_opens": (3, 1.9, [L(["item:chain_02", "item:chain_03", "item:chain_02"], 0, 0.3, 0.6, 1500, 120), L("air:Gentle Swish", 0.0, 0.5, 0.6, 1400), L(k5("Soft_medium"), 0, 0.3, 0.8, 1500),
                            L(k5("Soft_heavy"), 1.46, 1.0, 0.7, 1800), L(k5("Wood_heavy"), 1.46, 0.5, 0.6, 1500, decay=0.09), L(rumble(70, 40, 0.07), 1.46, 0.4)]),
    # The Heartgrove: leaves stirring from the roots up, a breath, three soft notes on a wooden flute.
    "grove_blooms": (3, 1.6, [L(["foot:grass_000", "foot:grass_002", "foot:grass_004"], 0.0, 0.35, 0.45, 2800, 250), L(["foot:grass_001", "foot:grass_003", "foot:grass_000"], 0.3, 0.4, 0.45, 3200, 300), L(["beast:breath", "beast2:breath_02", "beast:breath"], 0.05, 0.4, 0.6, 2200),
                              L(notes([392.0, 493.9, 587.3], 0.17, 0.22, "flute"), 0.12, 0.6, 1.0, 2600)]),
    # A Hellmaw brings something up out of the fire: the lake heaves, a rush of flame, and it dies back.
    "maw_birth": (4, 1.1, [L(k5("Soft_heavy"), 0, 0.8, 0.6, 1800), L(rumble(66, 34, 0.14), 0, 0.5), L(flame(0.95, 1500), 0.0, 1.0, 1.0, 3600, 90), L(["bang:cannon_01", "bang:cannon_03", "bang:cannon_01", "bang:cannon_03"], 0.01, 0.35, 0.55, 1400, 60, 0.2),
                           L(["mud:mud_10", "mud:mud_14", "mud:mud_08", "mud:mud_05"], 0.12, 0.35, 0.5, 1800, 80), L(["beast:breath", "beast2:breath_02", "beast:breath", "beast2:breath_02"], 0.25, 0.35, 0.5, 1800)]),
    # The smaller Human buildings: doors flung wide and boots; a rush of air and a soft landing; a gust of
    # flame; a heavy grate heaved up over a low growl. Wood and weight, no ringing and no squeal.
    "hall_opens": (3, 1.35, [L(k5("Wood_heavy"), 0.12, 0.6, 0.7, 1800, decay=0.09), L(k5("Soft_heavy"), 0.12, 0.6, 0.75, 1600), L("air:Gentle Swish", 0.0, 0.4, 0.7, 1800), L(["foot:concrete_000", "foot:concrete_002", "foot:concrete_004"], 0.42, 0.4, 0.75, 2000), L(["foot:concrete_001", "foot:concrete_003", "foot:concrete_000"], 0.66, 0.32, 0.75, 2000), L(k5("Wood_medium"), 1.18, 0.35, 0.65, 1500, decay=0.07)]),
    "bolt_lands": (3, 1.15, [L("air:Gentle Swish", 0.0, 0.7, 0.6, 2200), L(notes([392.0, 587.3], 0.12, 0.3, "flute"), 0.1, 0.35, 1.0, 1900), L(k5("Soft_heavy"), 0.38, 0.8, 0.7, 1600), L(rumble(84, 40, 0.14), 0.38, 0.5), L(["beast:breath", "beast2:breath_02", "beast:breath"], 0.42, 0.4, 0.8, 2200)]),
    "furnace_roars": (3, 1.0, [L(flame(0.85, 1500), 0, 0.9, 1.0, 2800, 90), L(k5("Soft_heavy"), 0, 0.6, 0.7, 1500), L(rumble(64, 38, 0.12), 0, 0.4)]),
    "grate_lifts": (3, 1.5, [L(["item:chain_02", "item:chain_03", "item:chain_02"], 0.02, 0.22, 0.55, 1300, 120), L(k5("Wood_heavy"), 0.04, 0.35, 0.6, 1300, decay=0.09), L(flame(0.7, 1300), 0.3, 0.6, 1.0, 2400, 90), L(["beast2:roar_04", "beast:troll_01", "beast:roar_01"], 0.28, 0.45, 0.6, 1300, decay=0.35), L(k5("Soft_heavy"), 1.17, 0.8, 0.7, 1600), L(k5("Wood_heavy"), 1.17, 0.4, 0.6, 1300, decay=0.08)]),
    # The smaller Faedrel buildings: a low growl and a rush of leaves; water rising and falling back; three
    # soft notes through a stir of wings; an old breath and a crown of leaves shaken out. No wood creaks.
    "den_calls": (3, 1.1, [L(["beast2:monster_15", "beast:barking_01", "beast2:misc_12"], 0.16, 0.45, 0.6, 1600, decay=0.25), L(["beast:breath", "beast2:breath_02", "beast:breath"], 0, 0.45, 0.6, 1800), L(["foot:grass_000", "foot:grass_002", "foot:grass_004"], 0.24, 0.55, 0.6, 2800, 200), L(["foot:grass_001", "foot:grass_003", "foot:grass_000"], 0.42, 0.35, 0.5, 2600, 250), L(k5("Soft_medium"), 0.22, 0.5, 0.8, 1800)]),
    "well_leaps": (3, 1.15, [L(["slime:splash_01", "slime:splash_02", "slime:splash_03"], 0.04, 0.6, 0.7, 2600), L(["slime:bubble_01", "slime:bubble_02", "slime:bubble_03"], 0, 0.4, 0.6, 2000), L(["slime:splash_04", "slime:splash_05", "slime:splash_06"], 0.6, 0.4, 0.8, 2400), L(notes([440.0, 659.3], 0.2, 0.3, "flute"), 0.12, 0.4, 1.0, 2200)]),
    "gate_flares": (3, 1.15, [L(flaps(5, 0.07, 1.8), 0.05, 0.5, 1.0, 2800), L(notes([523.3, 659.3, 784.0], 0.12, 0.22, "flute"), 0.14, 0.45, 1.0, 2600), L(["beast:breath", "beast2:breath_02", "beast:breath"], 0.1, 0.4, 0.8, 2400), L(["foot:grass_002", "foot:grass_004", "foot:grass_001"], 0.26, 0.3, 0.8, 3000, 300)]),
    "oak_wakes": (2, 1.6, [L(["beast2:grunt_07", "beast2:grunt_08"], 0.12, 0.6, 0.45, 1100, decay=0.4), L(["beast:breath", "beast2:breath_02"], 0, 0.5, 0.45, 1500), L(rumble(58, 40, 0.3), 0.15, 0.4), L(["foot:grass_001", "foot:grass_003"], 0.45, 0.6, 0.4, 2800, 200), L(["foot:grass_002", "foot:grass_004"], 0.7, 0.4, 0.42, 2800, 250), L(["foot:grass_000", "foot:grass_001"], 0.95, 0.22, 0.45, 2800, 250)]),
    # The smaller Abyssal buildings, each letting something out.
    "litter_out": (3, 0.9, [L(["mud:mud_02", "mud:mud_05", "mud:mud_08"], 0, 0.6, 0.9, 2400), L(["foot:grass_000", "foot:grass_002", "foot:grass_004"], 0.05, 0.5, 0.8, 2400), L(["mud:mud_10", "mud:mud_14", "mud:mud_10"], 0.16, 0.5, 0.8, 2200),
                            L(["beast:cute_08", "beast2:misc_21", "beast:cute_08"], 0.2, 0.3, 1.25, 2600, decay=0.12), L(["beast2:misc_21", "beast:cute_08", "beast2:misc_21"], 0.4, 0.25, 1.1, 2600, decay=0.12)]),
    "egg_bursts": (3, 0.8, [L(["slime:slime_09", "slime:slime_06", "slime:slime_03"], 0, 0.8, 0.6, 2400), L(k5("Soft_heavy"), 0, 0.6, 0.7, 1500), L(["beast:burble_01", "beast:burble_02", "beast:burble_01"], 0.1, 0.4, 0.6, 1800, decay=0.3), L(["slime:slime_03", "slime:slime_08", "slime:slime_09"], 0.18, 0.4, 0.8, 2400)]),
    "blood_rises": (3, 1.0, [L(k5("Soft_heavy"), 0, 0.7, 0.6, 1400), L(["slime:slime_06", "slime:slime_03", "slime:slime_09"], 0.02, 0.45, 0.5, 1800), L(flame(0.8, 1100), 0.05, 0.6, 1.0, 2200, 90), L(["beast:breath", "beast2:breath_02", "beast:breath"], 0.12, 0.5, 0.5, 1800)]),
    "forge_roars": (3, 0.95, [L(flame(0.85, 1500), 0, 0.9, 1.0, 3000, 90), L(rumble(62, 36, 0.12), 0, 0.5), L(k5("Soft_heavy"), 0, 0.7, 0.65, 1600), L(k5("Wood_heavy"), 0.05, 0.3, 0.6, 1200, decay=0.08)]),
    # Going down (falls.gd): each lands when its body does. Cloth, earth and wood; nothing that rings.
    "man_fall": (4, 0.95, [L(k5("Soft_medium"), 0, 0.5, 0.9), L(["rpg:cloth1", "rpg:cloth2", "rpg:cloth3", "rpg:cloth1"], 0.04, 0.4, 0.85, 2800), L(k5("Soft_heavy"), 0.5, 1.0, 0.85, 2200), L(["rpg:dropLeather", "rpg:handleSmallLeather", "rpg:dropLeather", "rpg:handleSmallLeather2"], 0.51, 0.35, 0.8, 2600), L(k5("Wood_light"), 0.6, 0.3, 0.85, 2600)]),
    "robe_fall": (3, 1.05, [L(["beast:breath", "beast2:breath_02", "beast:breath"], 0, 0.35, 0.8, 2200), L(["rpg:cloth1", "rpg:cloth2", "rpg:cloth3"], 0.1, 0.5, 0.65, 2600), L(k5("Soft_heavy"), 0.56, 0.85, 0.85, 2000), L(["rpg:cloth3", "rpg:cloth1", "rpg:cloth2"], 0.54, 0.6, 0.55, 2400), L(k5("Wood_light"), 0.66, 0.35, 0.8, 2400)]),
    "goblin_fall": (4, 0.8, [L(["beast:cute_02", "beast:cute_08", "beast:cute_06", "beast:cute_04"], 0, 0.6, 0.72, 2400, decay=0.16), L(k5("Soft_heavy"), 0.47, 0.9, 1.0, 2400), L(k5("Soft_medium"), 0.62, 0.35, 0.95, 2200), L(k5("Wood_light"), 0.5, 0.25, 0.95, 2600)]),
    "rat_fall": (4, 0.5, [L(["beast2:misc_21", "beast2:misc_19", "beast:misc_03", "beast2:misc_21"], 0, 0.5, 1.15, 2600, decay=0.1), L(k5("Soft_medium"), 0.3, 0.8, 1.1, 2200)]),
    "shroom_fall": (3, 0.95, [L(["slime:bubble_01", "slime:bubble_02", "slime:bubble_03"], 0, 0.45, 0.7, 2200), L(k5("Soft_heavy"), 0.5, 0.9, 0.95, 1900), L(["beast:breath", "beast2:breath_02", "beast:breath"], 0.5, 0.45, 1.1, 2600), L(k5("Soft_medium"), 0.62, 0.4, 1.1, 2000)]),
    "leaf_fall": (3, 1.1, [L(["foot:grass_000", "foot:grass_002", "foot:grass_004"], 0, 0.5, 0.7, 3000, 200), L(k5("Wood_light"), 0.21, 0.35, 0.75, 2200), L(k5("Soft_heavy"), 0.56, 0.75, 0.95, 2000), L(k5("Wood_medium"), 0.56, 0.35, 0.75, 2000, decay=0.06), L(["foot:grass_001", "foot:grass_003", "foot:grass_000"], 0.56, 0.6, 0.45, 3000, 200)]),
    "tender_fall": (2, 1.6, [L(["beast:breath", "beast2:breath_02"], 0, 0.45, 0.6, 1800), L(k5("Wood_light"), 0.36, 0.35, 0.7, 2000), L(k5("Soft_medium"), 0.37, 0.4, 0.8, 1800), L(k5("Soft_heavy"), 0.9, 0.75, 0.8, 1800), L(["foot:grass_001", "foot:grass_003"], 0.9, 0.6, 0.4, 2800, 200), L(notes([293.7, 220.0], 0.2, 0.3, "flute"), 0.55, 0.35, 1.0, 2000)]),
    "fae_fall": (3, 1.05, [L(flaps(5, 0.09, 2.0), 0, 0.6, 1.0, 3000), L(["beast:breath", "beast2:breath_02", "beast:breath"], 0.1, 0.25, 1.3, 2600), L(k5("Soft_medium"), 0.76, 0.6, 1.2, 2000), L(["foot:grass_000", "foot:grass_002", "foot:grass_004"], 0.76, 0.35, 0.8, 2800, 250)]),
    "wisp_out": (3, 0.8, [L(flame(0.55, 1800), 0, 0.55, 1.0, 3000, 150), L(["beast:breath", "beast2:breath_02", "beast:breath"], 0.08, 0.6, 0.9, 2400)]),
    "gryphon_fall": (3, 1.25, [L(lambda rng, v: S.soften(S.screech(rng, v), 1700)[:n_of(0.4)], 0, 0.35, 0.8, 1900), L(flaps(4, 0.13, 0.75), 0.02, 0.7, 1.0, 2200), L(k5("Punch_heavy"), 0.56, 0.7, 0.7, 1800), L(k5("Soft_heavy"), 0.56, 1.0, 0.65, 1800), L(rumble(70, 36, 0.12), 0.56, 0.6), L(flaps(2, 0.12, 0.7), 0.7, 0.3, 1.0, 1800)]),
    "beast_fall": (3, 1.35, [L(["beast2:roar_04", "beast:roar_01", "beast:troll_01"], 0, 0.7, 0.65, 1700, decay=0.4), L(flame(0.4, 900), 0.1, 0.4), L(k5("Punch_heavy"), 0.6, 0.8, 0.6, 1800), L(k5("Soft_heavy"), 0.6, 1.0, 0.6, 1700), L(rumble(66, 32, 0.16), 0.6, 0.8), L(["beast:breath", "beast2:breath_02", "beast:breath"], 0.75, 0.35, 0.5, 1500)]),
    "engine_wreck": (3, 1.7, [L(["fall:wood_breaking_03", "fall:wood_breaking_01", "fall:wood_breaking_04"], 0, 0.6, 0.75, 2600, 150), L(k5("Wood_heavy"), 0.23, 0.6, 0.7, 2200, decay=0.08), L(["wood:wood_slam_02", "wood:wood_close_01", "wood:wood_slam_02"], 0.59, 0.8, 0.65, 2600, 70, 0.12), L(k5("Wood_heavy"), 0.59, 0.9, 0.6, 2400, decay=0.12), L(k5("Soft_heavy"), 0.59, 0.9, 0.55), L(rumble(68, 32, 0.2), 0.59, 0.9), L(["fall:wood_falling_01", "fall:wood_falling_02", "fall:wood_falling_01"], 0.75, 0.3, 0.7, 2200), L(flame(0.8, 1100), 0.65, 0.5, 1.0, 2400, 90)]),
    "wildfire_out": (3, 0.8, [L(flame(0.6, 1700), 0, 0.9, 1.0, 3200, 90), L(["beast:breath", "beast2:breath_02", "beast:breath"], 0.3, 0.4, 0.7, 2000)]),
    "pyre_fall": (3, 1.35, [L(flame(0.95, 1300), 0, 0.7, 1.0, 2600, 90), L(k5("Soft_medium"), 0.25, 0.5, 0.75), L(["beast:cute_02", "beast:cute_06", "beast:cute_08"], 0.05, 0.3, 0.55, 1700, decay=0.25), L(k5("Soft_heavy"), 0.76, 0.95, 0.85, 2000), L(["rpg:cloth1", "rpg:cloth2", "rpg:cloth3"], 0.76, 0.35, 0.6, 2200)]),
    "brood_fall": (3, 1.35, [L(["beast:burble_02", "beast:burble_01", "beast:burble_02"], 0, 0.7, 0.55, 1900, decay=0.3), L(["beast:bug_04", "beast:bug_01", "beast2:bug_10"], 0.1, 0.25, 0.6, 2300), L(k5("Soft_heavy"), 0.57, 1.0, 0.65, 1800), L(k5("Wood_medium"), 0.57, 0.35, 0.6, 1800, decay=0.05), L(["slime:slime_09", "slime:slime_06", "slime:slime_03"], 0.6, 0.6, 0.6, 2200), L(["beast:bug_01", "beast2:bug_10", "beast:bug_04"], 0.86, 0.15, 0.6, 2000)]),
    "husk_fall": (4, 0.42, [L(["beast:bug_01", "beast:bug_04", "beast2:bug_10", "beast:bug_01"], 0, 0.4, 0.9, 2600, decay=0.1), L(k5("Soft_medium"), 0.3, 0.6, 1.2, 2200), L(k5("Wood_light"), 0.3, 0.25, 1.1, 2400, decay=0.04)]),
    "wolf_bite": (6, 0.3, [L(["beast:barking_01", "beast2:monster_15", "beast2:misc_12", "beast2:misc_15", "beast2:monster_15", "beast:barking_01"], 0, 0.6, 1.0, 2800, 120, 0.09), L(k5("Punch_medium"), 0.03, 0.8, 1.1, 3500, decay=0.06)]),
    "squelch": (5, 0.22, [L(["mud:mud_02", "mud:mud_05", "mud:mud_08", "mud:mud_10", "mud:mud_14"], 0, 0.6, 1.1, 2800, 100, 0.07), L(k5("Soft_medium"), 0, 0.8, 1.1)]),
    "thorn_hit": (5, 0.22, [L(k5("Wood_light", 2), 0, 0.8, 0.9, 3500), L(k5("Soft_medium"), 0, 0.6), L(["foot:grass_000", "foot:grass_001", "foot:grass_002", "foot:grass_003", "foot:grass_004"], 0.01, 0.3, 1.2, 3500, decay=0.05)]),
    "thorn_throw": (5, 0.26, [L(["air:Swish 6", "air:Swish 5", "air:Swish 4", "air:Swish 3", "air:Swish 2"], 0, 0.8, 1.15, 3800, 200, 0.1)]),
    # The Treefolk. The slam is one event, all of it on the first sample: a trunk hitting the ground,
    # with a crack on top to cut through a battle and a long way down under it. Earth sighs back
    # after, quietly; nothing rattles. The windup creaks, then the air rushes in ahead of the fists:
    # it is as long as the windup itself (unit_types.gd), so it ends exactly on the blow.
    "treant_windup": (4, 0.47, [L(["wood:wood_misc_07", "wood:wood_misc_06", "wood:wood_misc_03", "wood:wood_misc_06"], 0.03, 0.4, 0.5, 1500, decay=0.2), L(lunge(0.2, 1100), 0.25, 1.0, 1.0, 2200, 90)]),
    "treant_smash": (5, 0.9, [L(k5("Soft_heavy"), 0, 1.0, 0.6, 2200), L(k5("Punch_heavy"), 0, 0.9, 0.62, 2200, decay=0.14), L(rumble(84, 30, 0.2), 0, 1.0), L(k5("Wood_heavy"), 0, 0.6, 0.62, 2400, decay=0.1),
                              L(["fall:wood_breaking_01", "fall:wood_breaking_03", "fall:wood_breaking_04", "wood:wood_breaking_01", "fall:wood_breaking_02"], 0.05, 0.3, 0.8, 3200, 250, 0.09),
                              L(["mud:mud_03", "mud:mud_05", "mud:mud_08", "mud:mud_10", "mud:mud_03"], 0.02, 0.5, 0.55, 1900, 80, 0.13), L(["fall:rock_falling_01", "fall:rock_falling_02", "fall:rock_falling_03", "fall:rock_falling_02", "fall:rock_falling_01"], 0.12, 0.14, 0.7, 2200, 150)]),
    "treant_crush": (3, 0.8, [L(["fall:wood_breaking_04", "fall:wood_breaking_02", "fall:wood_breaking_01"], 0, 0.8, 0.7, 3800, 120, 0.14), L(["fall:rock_breaking_01", "fall:rock_breaking_02", "fall:rock_breaking_03"], 0, 0.5, 0.7, 3200, 80, 0.2), L("fall:rock_hit_01", 0, 1.0, 0.75, 3600, 80, 0.1), L(k5("Plank_medium", 2), 0, 0.6, 0.7, decay=0.1)]),
    "treant_step": (5, 0.35, [L(k5("Soft_heavy"), 0, 1.0, 0.8, 2000), L(k5("Wood_medium"), 0, 0.5, 0.7, 2200, decay=0.06), L(["foot:grass_000", "foot:grass_001", "foot:grass_002", "foot:grass_003", "foot:grass_004"], 0.01, 0.3, 0.7, 2500, decay=0.08)]),
    # Felled: one long groan as it leans, a single great crack as it goes, and the crash.
    "treant_fall": (2, 2.0, [L(["rpg:creak2", "rpg:creak1"], 0, 0.45, 0.42, 1800), L(["wood:wood_misc_09", "wood:wood_misc_07"], 0.05, 0.4, 0.5, 1400), L(["fall:wood_breaking_03", "fall:wood_breaking_01"], 0.4, 0.55, 0.75, 3500, 200, 0.08),
                             L(["wood:wood_slam_02", "wood:wood_close_01"], 0.75, 0.9, 0.6, 3800, 80, 0.1), L(["imp:Wood_heavy_001", "imp:Wood_heavy_003"], 0.75, 1.0, 0.6, 3000, decay=0.16), L(["imp:Punch_heavy_001", "imp:Punch_heavy_003"], 0.75, 0.8, 0.6, 2500), L(rumble(76, 28, 0.24), 0.75, 1.0),
                             L(["foot:grass_001", "foot:grass_003"], 0.78, 0.4, 0.4, 3000, 250), L(["foot:grass_002", "foot:grass_004"], 0.98, 0.22, 0.4, 2800, 250)]),
    # The Baloth. The air goes first (baloth_swipe, started so that it ends on the hit), then claws
    # through meat and mail, and behind that the ripping of something that isn't cloth. The rips
    # draw breath while they hang open and shut with a thump (at baloth_fx.gd SHUT).
    "baloth_swipe": (4, 0.4, [L(lunge(0.28, 1500), 0, 1.0, 1.0, 3200, 90), L(["air:Swish 6", "air:Swish 3", "air:Swish 5", "air:Swish 1"], 0.1, 0.45, 0.5, 1800)]),
    "baloth_rend": (5, 0.9, [L(k5("Punch_heavy"), 0, 1.0, 0.72, 2600, decay=0.12), L("rpg:chop", 0, 0.65, 0.62, 3800, 90, 0.06), L(["mud:mud_05", "mud:mud_08", "mud:mud_03", "mud:mud_10", "mud:mud_06"], 0.004, 0.55, 0.7, 2400, 90, 0.09),
                             L(rip(0.22), 0.0, 0.95, 1.0, 4800, 300), L(rumble(84, 36, 0.1), 0, 0.5),
                             L(indraw(0.48), 0.12, 0.5, 1.0, 1900, 90), L(k5("Soft_heavy"), 0.6, 0.42, 0.6, 1500, decay=0.1), L(rumble(62, 36, 0.06), 0.6, 0.4)]),
    "baloth_step": (5, 0.4, [L(k5("Soft_heavy"), 0, 0.8, 0.75, 2000, 70), L(k5("Punch_medium"), 0, 0.4, 0.6, 2000, 90, 0.08), L(["foot:grass_000", "foot:grass_001", "foot:grass_002", "foot:grass_003", "foot:grass_004"], 0.01, 0.5, 0.55, 2600, 200, 0.12)]),
    # Its death: one roar, dragged down and in as the rift takes it, then the clap of air after it.
    "baloth_fall": (2, 2.1, [L(["beast2:roar_05", "beast2:roar_06"], 0, 0.95, 0.55, 2400), L(k5("Punch_heavy"), 0, 0.5, 0.65, 2200), L(["imp:Soft_heavy_001", "imp:Soft_heavy_003"], 0.42, 0.8, 0.55, 1800),
                             L(indraw(0.85), 0.34, 0.75, 1.0, 2300, 60), L(["imp:Punch_heavy_002", "imp:Punch_heavy_004"], 1.19, 1.0, 0.5, 2200), L(["bang:cannon_01", "bang:cannon_03"], 1.19, 0.6, 0.6, 1500), L(rumble(70, 26, 0.26), 1.19, 1.0)]),
    # The Swordsman: weight under the steel, and armour that never stops talking
    "blade_swing": (5, 0.24, [L(["air:Swish 1", "air:Swish 2", "air:Swish 3", "air:Swish 4", "air:Swish 5"], 0, 1.0, 0.95, 3800, 250, 0.12)]),
    "sword_heavy": (5, 0.7, [L(blade(0, 0.62, 0.2), 0, 0.8, 1.0, 3800), L(k5("Plate_heavy"), 0, 0.7, 0.85, 3500), L(k5("Punch_heavy"), 0, 0.9, 0.95, 2500), L(rumble(95, 45, 0.07), 0, 0.6)]),
    "plate_step": (5, 0.2, [L(k5("Soft_medium"), 0, 0.8, 0.9, 2000), L(k5("Plate_light"), 0.01, 0.5, 0.9, 3000, 200, 0.05), L("rpg:handleSmallLeather", 0.02, 0.2, 1.1, 2500)]),
    "shield_block": (5, 0.35, [L(k5("Plate_medium"), 0, 0.9, 0.95, 3500), L(blade(3, 1.1, 0.05), 0, 0.35), L(k5("Wood_medium"), 0, 0.6, 0.9)]),
    "knight_fall": (4, 1.1, [L(k5("Plate_medium"), 0, 0.45, 0.9, 3200), L(k5("Soft_medium"), 0.13, 0.35, 0.8), L(k5("Soft_medium", 2), 0.26, 0.4, 0.75), L(k5("Plate_light"), 0.27, 0.25, 0.8, 3000),
                             L(k5("Plate_heavy"), 0.53, 0.9, 0.7, 3200), L(k5("Punch_heavy"), 0.53, 1.0, 0.75, 2200), L(k5("Soft_heavy"), 0.54, 0.7, 0.8), L(rumble(85, 42, 0.07), 0.53, 0.5),
                             L(point(0.9, 0.05), 0.6, 0.35, 1.0, 3800), L(k5("Plate_light", 3), 0.68, 0.22, 0.8, 2600)]),
    # The Centaur: hooves, then everything at once
    "gallop": (5, 0.45, [L(gallop, 0, 1.0, 1.0, 2800)]),
    # A thrust in two halves: the air before it (lance_whoosh, started so that it ends on the hit),
    # then purchase. The point bites, punches through plate, and grates as it drives in and is
    # held there by the weight behind it. Everything is damped short: nothing may ring.
    "lance_whoosh": (6, 0.34, [L(lunge(0.2, 2600), 0, 1.0, 1.0, 5000, 250)]),
    "spear": (6, 0.36, [L(point(1.0), 0, 0.6, 1.0, 5500), L("rpg:chop", 0, 0.7, 0.8, 4200, 120, 0.05), L(k5("Punch_heavy"), 0, 0.9, 1.0, 2400, decay=0.08), L(k5("Tin_medium"), 0.004, 0.45, 0.75, 3500, 150, 0.04),
                        L(["knife:Big Knife - Scrape 1", "knife:Big Knife - Scrape 4", "knife:Big Knife - Scrape 6", "knife:Big Knife - Scrape 7", "knife:Big Knife - Scrape 8", "knife:Big Knife - Scrape 5"], 0.012, 0.34, 0.5, 3400, 400, 0.06),
                        L(["mud:mud_03", "mud:mud_05", "mud:mud_06", "mud:mud_08"], 0.02, 0.3, 0.9, 2200, 100, 0.05)]),
    "impale": (5, 0.36, [L(point(0.85), 0, 0.35, 1.0, 4500), L("rpg:chop", 0, 0.6, 0.65, 3400, 100, 0.05), L(k5("Punch_medium"), 0, 0.9, 0.85, 2200, decay=0.08),
                         L(["knife:Big Knife - Scrape 7", "knife:Big Knife - Scrape 1", "knife:Big Knife - Scrape 8", "knife:Big Knife - Scrape 4", "knife:Big Knife - Scrape 6"], 0.005, 0.38, 0.42, 2800, 300, 0.07),
                         L(["mud:mud_08", "mud:mud_03", "mud:mud_05", "mud:mud_06"], 0.01, 0.45, 0.8, 2200, 100, 0.06)]),
    "lance_charge": (4, 0.7, [L(point(0.8, 0.02), 0, 1.0, 1.0, 5000), L("rpg:chop", 0, 0.9, 0.7, 4500, 90, 0.07), L(k5("Punch_heavy"), 0, 0.85, 0.75, 2600), L(k5("Plate_heavy"), 0.003, 0.5, 0.7, 3200, 120, 0.05), L(rumble(92, 38, 0.09), 0, 0.5),
                              L(["knife:Big Knife - Scrape 4", "knife:Big Knife - Scrape 7", "knife:Big Knife - Scrape 8", "knife:Big Knife - Scrape 1"], 0.02, 0.65, 0.45, 3600, 350, 0.11),
                              L(["mud:mud_05", "mud:mud_03", "mud:mud_08", "mud:mud_06"], 0.03, 0.35, 0.7, 2000, 80, 0.08)]),
    "centaur_fall": (3, 1.5, [L(["beast2:grunt_07", "beast2:grunt_08", "beast:hurt_04"], 0, 0.6, 0.75, 1900), L(gallop, 0.0, 0.45, 1.15, 2600), L(k5("Soft_heavy"), 0.27, 0.8, 0.75), L(k5("Wood_medium"), 0.28, 0.35, 0.8),
                              L(k5("Punch_heavy"), 0.53, 1.0, 0.62, 2200), L(k5("Soft_heavy", 2), 0.54, 0.9, 0.6), L(rumble(72, 34, 0.14), 0.53, 0.8), L(["fall:rock_falling_01", "fall:rock_falling_02", "fall:rock_falling_03"], 0.58, 0.2, 0.7, 2300),
                              L(k5("Wood_light"), 0.62, 0.4, 0.8), L(blade(3, 1.2, 0.06), 0.63, 0.2, 1.0, 3500), L(k5("Wood_light", 2), 0.74, 0.28, 0.9), L(k5("Wood_light", 3), 0.82, 0.18, 1.0), L(k5("Soft_medium"), 0.86, 0.25, 0.9)]),
    # The Salamander. A long breath in; then a roar of fire that swells, holds and gutters, with the beast's
    # own voice low inside it.
    "beast_inhale": (4, 0.66, [L(indraw(0.55), 0, 1.0, 0.75, 1700, 70), L(["beast2:snore_02", "beast2:monster_08", "beast2:snore_02", "beast2:monster_09"], 0.0, 0.3, 0.6, 1300, decay=0.2)]),
    "fire_breath": (5, 1.15, [L(stream(0.82), 0, 1.0, 1.0, 3000, 90), L(["beast:roar_01", "beast2:roar_04", "beast2:roar_05", "beast2:roar_06", "beast:roar_01"], 0.0, 0.32, 0.55, 1100, 60, 0.32), L(k5("Soft_heavy"), 0, 0.5, 0.7, 1600)]),
    "firewake": (3, 1.5, [L(["beast2:roar_05", "beast2:roar_04", "beast2:roar_06"], 0, 0.7, 0.7, 1700, 70), L(flame(1.2, 1900), 0.08, 1.0, 1.0, 2900, 90), L(rumble(70, 38, 0.2), 0.05, 0.5)]),
    # The Grey Hawk: air, cloth and one hard knock. Its cry is short, and a long way down from a real one.
    "hawk_beat": (4, 0.35, [L(flaps(2, 0.11, 1.0), 0, 0.9, 1.0, 1900)]),
    "hawk_rake": (5, 0.4, [L(k5("Punch_medium"), 0, 0.9, 0.95, 2500, decay=0.07), L(rip(0.09), 0, 0.5, 1.1, 3800, 300), L(["rpg:cloth1", "rpg:cloth2", "rpg:cloth3", "rpg:cloth1", "rpg:cloth2"], 0.02, 0.35, 0.8, 2200)]),
    "hawk_strike": (4, 0.7, [L(["air:Swish 5", "air:Swish 1", "air:Swish 6", "air:Swish 3"], 0, 0.8, 0.75, 2600, 150), L(k5("Punch_heavy"), 0.05, 1.0, 0.85, 2500, decay=0.1), L(k5("Soft_heavy"), 0.05, 0.7, 0.85, 1700), L(rip(0.12), 0.05, 0.5, 0.95, 3600, 280), L(flaps(3, 0.1, 0.85), 0.18, 0.6, 1.0, 1900)]),
    "hawk_fall": (3, 1.3, [L(lambda rng, v: S.soften(S.screech(rng, v), 1900)[:n_of(0.3)], 0, 0.3, 1.0, 2200), L(flaps(4, 0.12, 1.0), 0.05, 0.6, 1.0, 1900), L(k5("Soft_heavy"), 0.65, 0.8, 0.95, 1700), L(["rpg:cloth1", "rpg:cloth2", "rpg:cloth3"], 0.66, 0.4, 0.7, 1900)]),
    # The Mage: air and light drawn in to a point (arcane_bolt lets them go)
    "seed_ripen": (3, 0.6, [L(indraw(0.5), 0, 0.5, 1.15, 2400, 200), L(notes([392.0, 493.9, 587.3], 0.13, 0.16, "flute"), 0.05, 0.5, 1.0, 2600)]),
    "seed_throw": (4, 0.4, [L(["air:Swish 3", "air:Swish 5", "air:Swish 2", "air:Swish 4"], 0, 0.9, 0.7, 2800, 120, 0.14), L(["foot:grass_000", "foot:grass_002", "foot:grass_004", "foot:grass_001"], 0.03, 0.4, 0.9, 3000)]),
    "seed_burst": (4, 0.4, [L(k5("Soft_medium"), 0, 0.7, 1.05), L(["foot:grass_001", "foot:grass_003", "foot:grass_000", "foot:grass_002"], 0, 0.6, 0.85, 3200), L(notes([587.3, 880.0], 0.05, 0.12, "flute"), 0.02, 0.3, 1.0, 2800)]),
    "bear_swipe": (4, 0.45, [L(["air:Swish 3", "air:Swish 2", "air:Swish 5", "air:Swish 4"], 0, 0.7, 0.7, 2600, 100, 0.12), L(k5("Punch_heavy"), 0.02, 0.9, 0.8, 1800), L(k5("Soft_heavy"), 0.02, 0.8, 0.85, 1700), L(["beast2:grunt_07", "beast2:grunt_08", "beast:grunt_01", "beast:grunt_02"], 0, 0.45, 0.75, 1900, decay=0.18)]),
    "bear_roar": (3, 1.6, [L(["beast2:roar_05", "beast2:roar_06", "beast2:roar_05"], 0.12, 1.0, 0.72, 2300), L(["beast:roar_01", "beast2:roar_04", "beast:roar_01"], 0.16, 0.5, 0.65, 1700), L(k5("Soft_heavy"), 0.92, 0.9, 0.7, 1500), L(rumble(60, 34, 0.18), 0.92, 0.8)]),
    "bear_step": (4, 0.3, [L(k5("Soft_heavy"), 0, 0.9, 0.85, 1400), L(["foot:grass_000", "foot:grass_002", "foot:grass_004", "foot:grass_001"], 0, 0.3, 0.7, 2200)]),
    "bear_fall": (3, 1.8, [L(["beast2:breath_02", "beast:breath", "beast2:breath_02"], 0.05, 0.8, 0.5, 1800), L(k5("Soft_heavy"), 0.75, 0.9, 0.7, 1500), L(["beast:breath", "beast2:breath_02", "beast:breath"], 1.05, 0.6, 0.42, 1500)]),
    "golem_step": (4, 0.4, [L(k5("Soft_heavy"), 0, 1.0, 0.7, 1500), L(["item:item_stone_01", "item:item_stone_02", "item:item_stone_03", "item:item_stone_04"], 0.01, 0.3, 0.6, 1800, decay=0.07)]),
    "golem_pull": (3, 0.8, [L(["fall:rock_falling_01", "fall:rock_falling_04", "fall:rock_falling_07"], 0, 0.7, 0.7, 1800, decay=0.35), L(rumble(44, 66, 0.2), 0, 0.8), L(indraw(0.6), 0.05, 0.3, 0.9, 1600, 90)]),
    "golem_throw": (4, 0.5, [L(["air:Swish 3", "air:Swish 2", "air:Swish 5", "air:Swish 1"], 0, 1.0, 0.5, 1900, 80, 0.2), L(rumble(90, 55, 0.1), 0, 0.5)]),
    "boulder_land": (4, 0.9, [L(k5("Soft_heavy"), 0, 1.0, 0.65, 1500), L("fall:rock_hit_01", 0, 0.8, 0.75, 2200), L(["fall:rock_breaking_01", "fall:rock_breaking_02", "fall:rock_breaking_03", "fall:rock_breaking_01"], 0.02, 0.4, 0.8, 2200, decay=0.2), L(rumble(75, 34, 0.2), 0, 0.9)]),
    "boulder_hit": (5, 0.3, [L(k5("Punch_heavy"), 0, 0.8, 0.85, 1900), L(k5("Soft_heavy", 2), 0, 0.7, 0.9, 1800)]),
    "boulder_break": (4, 0.8, [L(["fall:rock_breaking_02", "fall:rock_breaking_03", "fall:rock_breaking_01", "fall:rock_breaking_02"], 0, 0.8, 0.95, 2600, decay=0.22), L(k5("Soft_medium"), 0, 0.6, 0.9, 1800)]),
    # Its light winds down and out; then the stones, one after another.
    "golem_fall": (3, 2.0, [L(rumble(96, 30, 0.16), 0, 0.7), L(indraw(0.4), 0.02, 0.5, 0.7, 1700, 90)]
                   + [L(k5("Soft_heavy" if g > 0.5 else "Soft_medium", q), at, g, sp, 1900, decay=0.09) for q, (at, g, sp) in enumerate(((0.71, 0.42, 1.15), (0.78, 0.42, 1.15), (0.90, 0.55, 0.95), (0.95, 0.55, 0.95), (1.08, 0.60, 1.00), (1.13, 0.60, 1.00), (1.21, 0.30, 1.00), (1.21, 0.55, 0.85), (1.22, 0.85, 0.72), (1.25, 0.30, 1.00), (1.25, 0.55, 0.85), (1.27, 0.85, 0.72), (1.31, 0.60, 0.95), (1.34, 1.00, 0.60), (1.35, 0.70, 0.75), (1.38, 1.00, 0.60), (1.40, 0.80, 0.75)))]
                   + [L(["fall:rock_hit_01"], at, g, sp, 2600, 90, 0.06) for at, g, sp in ((0.87, 0.35, 1.1), (1.13, 0.5, 0.9), (1.36, 0.5, 0.85), (1.45, 0.6, 0.75))]
                   + [L(["fall:rock_falling_02", "fall:rock_falling_05", "fall:rock_falling_08"], 1.2, 0.35, 0.8, 2200, decay=0.3)]),
    # The Argent Vigil. Fire, and voices in a stone place: soft, and no bells.
    "vigil_ready": (1, 4.4, [L("slime:splash_03", 0.1, 0.35, 0.45, 1500, 100), L("slime:splash_01", 0.9, 0.22, 0.5, 1700, 120), L(notes([146.8, 220.0, 293.7, 440.0, 587.3], 0.36, 1.1, "flute"), 0.1, 0.6, 1.0, 2400), L(lambda rng, v: S.soften(indraw(1.4)(rng, v), 1300), 0, 0.3, 0.8, 1400, 80)]),
    "paragon_glide": (4, 1.0, [L(["air:Gentle Swish"] * 4, 0, 0.7, 0.5, 1800, 150), L(notes([440.0], 0.0, 0.3, "flute"), 0.15, 0.07, 1.0, 1800)]),
    # He goes down on his knee; it swells as the crown comes down; and he gets up with it on. (paragon.gd's KNEELS, CROWNS, RISES)
    "crowning": (1, 8.4, [L("rpg:drawKnife2", 0.3, 0.25, 0.6, 2400), L(k5("Plate_medium"), 0.95, 0.4, 0.75, 2000), L(k5("Soft_heavy"), 1.02, 0.5, 0.7, 1400)]
                 + [L(notes([146.8, 220.0], 0.5, 1.2, "flute"), 1.6, 0.35, 1.0, 2000), L(notes([293.7, 370.0, 440.0], 0.45, 1.3, "flute"), 2.6, 0.4, 1.0, 2300), L(lambda rng, v: S.soften(indraw(1.6)(rng, v), 1400), 2.6, 0.4, 0.8, 1500, 80),
                    L(rumble(58, 74, 1.0), 3.6, 0.4), L(notes([146.8, 220.0, 293.7], 0.0, 0.9, "horn"), 4.2, 0.55, 1.0, 1300), L(k5("Plate_medium", 1), 5.3, 0.4, 0.7, 2000),
                    L("rpg:drawKnife1", 6.35, 0.4, 0.65, 3000), L(notes([220.0, 293.7, 440.0], 0.0, 0.8, "horn"), 6.5, 0.6, 1.0, 1500), L(notes([587.3, 740.0], 0.25, 0.9, "flute"), 6.6, 0.22, 1.0, 2600)]),
    "lead_call": (3, 0.9, [L(["rpg:drawKnife1", "rpg:drawKnife2", "rpg:drawKnife3"], 0, 0.7, 0.7, 3200), L(k5("Plate_medium"), 0.12, 0.35, 0.8, 2200)]),
    "lead_charge": (2, 2.4, [L(notes([196.0, 293.7, 392.0], 0.16, 0.5, "horn"), 0, 0.9, 1.0, 1600), L(rumble(70, 48, 0.4), 0.1, 0.6), L(["air:Swish 6", "air:Swish 3"], 0, 0.5, 0.55, 2000), L(k5("Plate_heavy"), 0.3, 0.25, 0.7, 1900)]),
    "paragon_fall": (2, 3.6, [L(k5("Plate_medium"), 0.05, 0.4, 0.75, 2400), L(k5("Soft_heavy"), 0.34, 0.5, 0.75, 1500), L(k5("Plate_heavy"), 1.02, 0.6, 0.62, 2200), L(k5("Soft_heavy", 1), 1.05, 0.9, 0.62, 1400), L(["beast:breath", "beast2:breath_02"], 1.25, 0.5, 0.5, 1600),
                              L(notes([440.0, 370.0, 293.7, 146.8], 0.28, 0.8, "flute"), 1.4, 0.45, 1.0, 1900), L(flame(0.6, 700), 1.75, 0.35, 0.7, 1500, 100)]),
    # The Seraphim: wings first, then weight, and a burning edge.
    "seraph_beat": (4, 0.6, [L(["air:Gentle Swish"] * 4, 0, 0.9, 0.55, 1900, 120), L(["rpg:cloth1", "rpg:cloth2", "rpg:cloth3", "rpg:cloth1"], 0.02, 0.25, 0.55, 1600)]),
    "seraph_swing": (4, 0.6, [L(["air:Swish 5", "air:Swish 1", "air:Swish 6", "air:Swish 3"], 0, 0.9, 0.55, 2300), L(flaps(2, 0.12, 0.6), 0, 0.5, 1.0, 1500), L(flame(0.3, 1000), 0.05, 0.3, 0.8, 1700, 120)]),
    "seraph_cut": (5, 0.9, [L(k5("Punch_heavy"), 0, 1.0, 0.72, 2400, decay=0.13), L(k5("Soft_heavy"), 0, 0.8, 0.65, 1600), L(rumble(92, 40, 0.12), 0, 0.6), L(["rpg:knifeSlice", "rpg:knifeSlice2", "rpg:knifeSlice", "rpg:knifeSlice2", "rpg:knifeSlice"], 0, 0.45, 0.7, 3000, 220, 0.09), L(flame(0.4, 1200), 0.02, 0.45, 0.8, 1900, 100)]),
    "seraph_rise": (2, 1.0, [L(flaps(3, 0.15, 0.6), 0, 0.9, 1.0, 1700), L(lambda rng, v: S.soften(indraw(0.6)(rng, v), 1500), 0.05, 0.5, 0.9, 1700, 90), L(notes([293.7, 440.0], 0.12, 0.4, "flute"), 0.05, 0.25, 1.0, 2000)]),
    "seraph_dives": (2, 0.9, [L(["air:Swish 1", "air:Swish 5"], 0, 0.9, 0.45, 2600, 120), L(rumble(150, 70, 0.4), 0, 0.7), L(flame(0.5, 1500), 0, 0.5, 0.9, 2100, 90), L(lambda rng, v: S.soften(indraw(0.4)(rng, v), 1700), 0, 0.5, 0.9, 1900, 90)]),
    "holy_fire": (5, 0.8, [L(["air:Swish 5", "air:Swish 1", "air:Swish 6", "air:Swish 3", "air:Swish 5"], 0, 0.8, 0.6, 2400), L(flame(0.55, 1600), 0, 0.9, 0.9, 2400, 90), L(k5("Soft_heavy"), 0, 0.6, 0.75, 1600), L(rumble(96, 54, 0.12), 0, 0.5)]),
    "holy_fire_hit": (5, 0.7, [L(flame(0.45, 1700), 0, 1.0, 0.95, 2500, 90), L(k5("Punch_medium"), 0, 0.7, 0.8, 2000, decay=0.09), L(k5("Soft_heavy"), 0, 0.6, 0.8, 1600), L(rumble(84, 44, 0.12), 0, 0.5)]),
    "descended_fall": (2, 3.6, [L(k5("Plate_medium"), 0.25, 0.35, 0.72, 2100), L(k5("Soft_heavy"), 0.42, 0.6, 0.65, 1400), L(notes([146.8, 220.0, 293.7, 440.0, 587.3], 0.2, 1.1, "flute"), 0.7, 0.55, 1.0, 2300), L(flaps(3, 0.28, 0.5), 0.85, 0.6, 1.0, 1500),
                                L(k5("Plate_heavy"), 1.45, 0.5, 0.62, 2000), L(k5("Soft_heavy", 1), 1.45, 0.6, 0.65, 1400), L(k5("Plate_light"), 1.65, 0.22, 0.75, 2000), L(["air:Gentle Swish"] * 2, 1.5, 0.6, 0.4, 1600, 120)]),
    "seraph_lands": (3, 1.9, [L(rumble(84, 28, 0.4), 0, 1.0), L(k5("Soft_heavy"), 0, 1.0, 0.45, 1600), L(k5("Punch_heavy"), 0, 0.8, 0.5, 2000, decay=0.16), L(["air:Swish 6", "air:Swish 3", "air:Swish 5"], 0, 0.6, 0.4, 2000), L(["fall:rock_breaking_01", "fall:rock_breaking_02", "fall:rock_breaking_03"], 0.01, 0.35, 0.65, 2000, decay=0.35), L(k5("Plate_medium"), 0.03, 0.3, 0.7, 1900, decay=0.15), L(flaps(2, 0.2, 0.55), 0.2, 0.5, 1.0, 1400)]),
    "seraph_fall": (2, 3.0, [L(["beast:breath", "beast2:breath_02"], 0, 0.5, 0.5, 1700), L(lambda rng, v: S.soften(indraw(0.8)(rng, v), 1500), 0, 0.4, 0.8, 1500, 90), L(notes([587.3, 440.0, 293.7], 0.24, 0.5, "flute"), 0.05, 0.36, 1.0, 1900), L(flame(0.7, 900), 0.1, 0.35, 0.8, 1600, 100),
                            L(k5("Plate_heavy"), 0.93, 0.6, 0.62, 2100), L(k5("Soft_heavy"), 0.93, 0.8, 0.65, 1500), L(k5("Plate_medium"), 1.12, 0.35, 0.72, 2000), L(k5("Plate_light"), 1.3, 0.22, 0.75, 2000)]),
    "reliquary_opens": (2, 2.6, [L(["rpg:doorClose_4"] * 2, 0, 0.4, 0.5, 1300), L(rumble(58, 74, 0.6), 0, 0.4), L(notes([146.8, 220.0, 293.7, 440.0], 0.16, 1.2, "flute"), 0.12, 0.6, 1.0, 2200), L(notes([146.8, 293.7], 0.0, 1.0, "horn"), 0.15, 0.3, 1.0, 1100), L(["air:Gentle Swish"] * 2, 0.2, 0.4, 0.45, 1600, 120)]),
    # What the crowned do with it. Weight and air, and no ringing: the lower the bigger. (paragon_feats.gd)
    "paragon_swing": (4, 0.75, [L(["air:Swish 6", "air:Swish 3", "air:Swish 5", "air:Swish 1"], 0, 1.0, 0.4, 1700), L(["air:Gentle Swish"] * 4, 0.05, 0.6, 0.45, 1400), L(rumble(44, 66, 0.2), 0.05, 0.4)]),
    "paragon_blow": (4, 1.3, [L(k5("Punch_heavy"), 0, 1.0, 0.5, 2100), L(k5("Soft_heavy"), 0, 1.0, 0.45, 1500), L(rumble(82, 30, 0.26), 0, 1.0), L(["rpg:knifeSlice", "rpg:knifeSlice2", "rpg:knifeSlice", "rpg:knifeSlice2"], 0.0, 0.5, 0.55, 2900, 200, 0.12),
                              L(k5("Plate_heavy"), 0.03, 0.3, 0.55, 1700, decay=0.12), L(["air:Gentle Swish"] * 4, 0.1, 0.5, 0.4, 1500, 120), L(["fall:rock_falling_03", "fall:rock_falling_06", "fall:rock_falling_09", "fall:rock_falling_03"], 0.12, 0.22, 0.7, 1700, decay=0.3)]),
    "paragon_draw": (3, 0.75, [L(lambda rng, v: S.soften(indraw(0.5)(rng, v), 1500), 0, 0.6, 0.9, 1600, 100), L(notes([146.8, 220.0], 0.12, 0.35, "flute"), 0.05, 0.25, 1.0, 1700)]),
    "paragon_shot": (4, 1.1, [L(k5("Soft_heavy"), 0, 0.9, 0.6, 1700), L(k5("Punch_heavy"), 0, 0.7, 0.65, 2300, decay=0.1), L(rumble(105, 42, 0.16), 0, 0.9), L(["air:Swish 1", "air:Swish 5", "air:Swish 3", "air:Swish 6"], 0.0, 0.9, 0.6, 3000, 120), L(["air:Gentle Swish"] * 4, 0.12, 0.5, 0.6, 1900, 150)]),
    "paragon_shot_hit": (4, 0.8, [L(k5("Punch_heavy"), 0, 0.9, 0.62, 2100, decay=0.12), L(k5("Soft_heavy"), 0, 0.7, 0.7, 1600), L(rumble(90, 40, 0.12), 0, 0.6), L(["air:Swish 3", "air:Swish 6", "air:Swish 1", "air:Swish 5"], 0.05, 0.4, 0.7, 2600, 200)]),
    "star_gather": (3, 1.0, [L(lambda rng, v: S.soften(indraw(0.72)(rng, v), 1500), 0, 0.7, 0.85, 1700, 80), L(rumble(48, 82, 0.55), 0, 0.5), L(notes([293.7, 440.0, 587.3], 0.16, 0.4, "flute"), 0.1, 0.16, 1.0, 2200)]),
    "star_thrown": (4, 0.9, [L(k5("Soft_heavy"), 0, 0.8, 0.6, 1600), L(["air:Swish 6", "air:Swish 5", "air:Swish 3", "air:Swish 1"], 0, 0.8, 0.45, 2100), L(rumble(90, 50, 0.16), 0, 0.7)]),
    "star_bursts": (4, 1.5, [L(rumble(78, 28, 0.36), 0, 1.0), L(k5("Soft_heavy"), 0, 1.0, 0.45, 1600), L(k5("Punch_heavy"), 0, 0.7, 0.45, 1800, decay=0.16), L(["fall:rock_breaking_01", "fall:rock_breaking_02", "fall:rock_breaking_03", "fall:rock_breaking_01"], 0.01, 0.4, 0.75, 2300, decay=0.3),
                             L(["air:Gentle Swish"] * 4, 0.08, 0.6, 0.4, 1500, 100), L(notes([880.0, 659.3, 440.0], 0.09, 0.35, "flute"), 0.06, 0.12, 1.0, 2400)]),
    "dawnshot_draw": (1, 1.9, [L(lambda rng, v: S.soften(indraw(1.5)(rng, v), 1500), 0, 0.8, 0.95, 1700, 70), L(rumble(42, 88, 1.3), 0.05, 0.8), L(notes([146.8, 220.0, 293.7], 0.4, 1.0, "flute"), 0.15, 0.4, 1.0, 2000)]),
    "dawnshot": (2, 2.8, [L(rumble(110, 26, 0.6), 0, 1.0), L(k5("Soft_heavy"), 0, 1.0, 0.4, 1600), L(k5("Punch_heavy"), 0, 0.9, 0.5, 2300, decay=0.2), L(["air:Swish 1", "air:Swish 5"], 0, 1.0, 0.45, 3000, 100), L(["air:Swish 6", "air:Swish 3"], 0.12, 0.7, 0.32, 2000, 100),
                          L(["air:Gentle Swish"] * 2, 0.4, 0.6, 0.35, 1500, 120), L(notes([293.7, 440.0, 587.3], 0.0, 1.0, "horn"), 0.05, 0.3, 1.0, 1500), L(["fall:rock_falling_03", "fall:rock_falling_06"], 0.35, 0.25, 0.6, 1500, decay=0.6)]),
    "star_called": (1, 2.4, [L(rumble(40, 66, 1.4), 0, 0.8), L(notes([146.8, 220.0, 293.7], 0.22, 0.9, "horn"), 0.1, 0.45, 1.0, 1300), L(lambda rng, v: S.soften(indraw(1.3)(rng, v), 1300), 0, 0.5, 0.8, 1500, 80), L(notes([587.3, 880.0, 1174.7], 0.3, 0.8, "flute"), 0.5, 0.12, 1.0, 2600)]),
    "star_falls": (2, 1.0, [L(lambda rng, v: S.soften(indraw(0.6)(rng, v), 1700), 0, 1.0, 0.75, 1900, 60), L(rumble(150, 58, 0.5), 0, 0.8), L(["air:Swish 6", "air:Swish 3"], 0.2, 0.7, 0.3, 1800)]),
    "star_lands": (2, 3.6, [L(rumble(72, 22, 0.9), 0, 1.0), L(k5("Soft_heavy"), 0, 1.0, 0.32, 1500), L(k5("Punch_heavy"), 0, 1.0, 0.36, 1900, decay=0.3), L(["fall:rock_breaking_01", "fall:rock_breaking_03"], 0.01, 0.6, 0.5, 2300, decay=0.6), L(["fall:rock_falling_03", "fall:rock_falling_09"], 0.3, 0.45, 0.55, 1600, decay=0.8),
                            L(["fall:rock_falling_06", "fall:rock_falling_03"], 0.7, 0.3, 0.5, 1400, decay=0.8), L(["air:Gentle Swish"] * 2, 0.08, 0.9, 0.28, 1400, 80), L(notes([146.8, 220.0], 0.0, 1.2, "horn"), 0.05, 0.25, 1.0, 1000)]),
    "smite": (4, 1.2, [L(rumble(88, 34, 0.24), 0, 0.9), L(k5("Soft_heavy"), 0, 0.8, 0.55, 1600), L(k5("Punch_heavy"), 0, 0.5, 0.6, 2000, decay=0.12), L(["air:Swish 5", "air:Swish 1", "air:Swish 6", "air:Swish 3"], 0, 0.5, 0.5, 2200), L(notes([440.0, 587.3], 0.0, 0.5, "flute"), 0.0, 0.2, 1.0, 2200)]),
    "hold_vigil": (1, 4.2, [L(rumble(52, 78, 0.6), 0, 0.7), L(["air:Swish 6"], 0, 0.7, 0.32, 1700), L(k5("Soft_heavy"), 0.02, 0.6, 0.5, 1400), L(notes([146.8, 220.0, 293.7, 440.0], 0.0, 1.6, "horn"), 0.05, 0.6, 1.0, 1300), L(notes([293.7, 440.0, 587.3, 740.0], 0.28, 1.2, "flute"), 0.2, 0.4, 1.0, 2300)]),
    "paragon_gone": (2, 3.0, [L(["beast:breath", "beast2:breath_02"], 0, 0.5, 0.6, 1800), L(lambda rng, v: S.soften(indraw(0.9)(rng, v), 1500), 0.3, 0.4, 0.8, 1600, 90), L(notes([587.3, 440.0, 293.7, 220.0], 0.3, 0.8, "flute"), 0.6, 0.42, 1.0, 2000), L(["air:Gentle Swish"] * 2, 1.4, 0.6, 0.45, 1700, 120), L(k5("Soft_medium"), 1.95, 0.5, 0.6, 1300)]),
    "stars_out": (2, 3.6, [L(rumble(70, 36, 0.8), 0, 0.5), L(lambda rng, v: S.soften(indraw(1.0)(rng, v), 1400), 0, 0.5, 0.8, 1500, 80), L(notes([880.0, 740.0, 587.3, 440.0, 293.7, 220.0], 0.36, 0.7, "flute"), 0.8, 0.36, 1.0, 2200)]),
    "wings_close": (2, 3.6, [L(["air:Gentle Swish"] * 2, 0.1, 0.8, 0.4, 1700, 120), L(["air:Swish 6", "air:Swish 3"], 0.55, 0.45, 0.3, 1300), L(notes([293.7, 440.0, 587.3], 0.4, 1.0, "flute"), 0.5, 0.36, 1.0, 2100), L(["air:Gentle Swish"] * 2, 1.85, 0.8, 0.35, 1500, 120), L(notes([587.3, 440.0, 293.7, 146.8], 0.3, 0.8, "flute"), 1.9, 0.34, 1.0, 1900)]),
    # The White Hart: breath, hooves on turf, wood and leaves. He's quiet until he isn't.
    "hart_comes": (1, 7.4, [L(notes([146.8, 220.0, 293.7, 440.0], 0.5, 1.5, "flute"), 0.1, 0.5, 1.0, 2400), L(rumble(46, 70, 1.4), 0, 0.5), L(lambda rng, v: S.soften(indraw(1.5)(rng, v), 1500), 0, 0.4, 0.8, 1500, 80),
                            L("beast:breath", 2.75, 0.4, 0.45, 1500), L(notes([293.7, 440.0, 587.3], 0.6, 1.4, "flute"), 3.3, 0.34, 1.0, 2500), L(notes([587.3, 880.0], 0.5, 1.1, "flute"), 5.2, 0.28, 1.0, 2600)]
                   # (his hooves: hart.gd STEPS)
                   + [L("foot:grass_00%d" % (q % 5), t, 0.9 * v, 0.55, 1900) for q, (t, v) in enumerate(HART_STEPS)] + [L("imp:Soft_heavy_00%d" % (q % 5), t, v, 0.7, 1500) for q, (t, v) in enumerate(HART_STEPS)]),
    "hart_call": (3, 1.9, [L(["beast:howl", "beast:howl", "beast:howl"], 0, 0.9, 0.52, 2000), L(["beast2:roar_05", "beast2:roar_04", "beast2:roar_06"], 0.04, 0.5, 0.5, 1300, decay=0.5), L(notes([220.0, 293.7], 0.3, 0.7, "flute"), 0.05, 0.4, 1.0, 2000)]),
    "hart_step": (4, 0.35, [L(k5("Soft_medium"), 0, 0.8, 0.85, 1700), L(["foot:grass_000", "foot:grass_001", "foot:grass_002", "foot:grass_003"], 0.01, 0.6, 0.7, 2600)]),
    "hart_float": (4, 0.9, [L(["air:Gentle Swish"] * 4, 0, 0.7, 0.5, 2300, 200), L(["beast:breath", "beast2:breath_02", "beast:breath", "beast2:breath_02"], 0.05, 0.35, 0.8, 2600, 300)]),
    "hart_rake": (4, 0.7, [L(["air:Swish 6", "air:Swish 3", "air:Swish 5", "air:Swish 1"], 0, 0.8, 0.5, 2200), L(k5("Punch_heavy"), 0.06, 1.0, 0.75, 2300, decay=0.1), L(k5("Wood_medium"), 0.06, 0.5, 0.75, 2400, decay=0.06), L(["foot:grass_003", "foot:grass_001", "foot:grass_004", "foot:grass_002"], 0.1, 0.45, 0.6, 3000, 250)]),
    "hart_leap": (3, 0.8, [L(k5("Soft_heavy"), 0, 0.9, 0.75, 1800), L(["beast:breath", "beast2:breath_02", "beast:breath"], 0, 0.6, 0.7, 2200), L(["air:Swish 2", "air:Swish 4", "air:Swish 6"], 0.08, 0.7, 0.42, 1900), L(["foot:grass_000", "foot:grass_002", "foot:grass_004"], 0.02, 0.5, 0.5, 2600)]),
    "hart_land": (3, 0.95, [L(k5("Soft_heavy"), 0, 1.0, 0.55, 2000), L(k5("Punch_heavy"), 0, 0.7, 0.55, 1900, decay=0.14), L(rumble(78, 32, 0.2), 0, 0.9), L(["mud:mud_05", "mud:mud_08", "mud:mud_03"], 0.02, 0.4, 0.6, 1900, 80, 0.12), L(["foot:grass_001", "foot:grass_003", "foot:grass_000"], 0.05, 0.5, 0.5, 2600)]),
    "wildwood": (3, 1.2, [L(rumble(60, 84, 0.3), 0, 0.7), L(["mud:mud_08", "mud:mud_10", "mud:mud_05"], 0, 0.6, 0.55, 2000, 80, 0.2)]
                  + [L(k5("Wood_medium", q), 0.05 + 0.055 * q, 0.55 - 0.05 * q, 0.62 + 0.04 * q, 2200, decay=0.05) for q in range(6)] + [L("foot:grass_00%d" % (q % 5), 0.06 + 0.07 * q, 0.55, 0.55 + 0.05 * q, 3000, 250) for q in range(6)]),
    "hart_fall": (2, 3.4, [L(["beast:breath", "beast2:breath_02"], 0, 0.9, 0.42, 1700), L(lambda rng, v: S.soften(indraw(0.8)(rng, v), 1600), 0.1, 0.4, 0.9, 1700, 100), L(["air:Gentle Swish"] * 2, 0.75, 0.8, 0.35, 2000, 150),
                           L(notes([293.7, 440.0, 587.3, 880.0], 0.3, 0.9, "flute"), 0.7, 0.42, 1.0, 2400), L(["beast2:breath_02", "beast:breath"], 1.5, 0.5, 0.36, 1500), L(["foot:grass_002", "foot:grass_004"], 0.95, 0.35, 0.4, 2600), L(["foot:grass_001", "foot:grass_003"], 1.35, 0.3, 0.38, 2600)]),
    "imp_throw": (5, 0.32, [L(["air:Swish 6", "air:Swish 5", "air:Swish 4", "air:Swish 3", "air:Swish 2"], 0, 0.6, 1.2, 3400, 200, 0.1), L(flame(0.28, 1800), 0.02, 0.6)]),
    "imp_fall": (3, 0.95, [L(["beast:cute_02", "beast:cute_06", "beast:cute_04"], 0, 0.7, 0.95, 2800, decay=0.25), L(flaps(4, 0.08, 2.0), 0.05, 0.45, 1.0, 2800), L(k5("Soft_medium"), 0.62, 0.8, 1.0, 2000), L(flame(0.3, 1200), 0.64, 0.35)]),
    "wheel_roll": (4, 0.4, [L(rumble(64, 52, 0.1), 0, 0.8), L(["item:chain_02", "item:chain_03", "item:chain_02", "item:chain_03"], 0, 0.12, 0.8, 2600, decay=0.08), L(["foot:grass_000", "foot:grass_002", "foot:grass_004", "foot:grass_001"], 0, 0.4, 0.6, 2200)]),
    "wheel_rev": (3, 0.5, [L(rumble(50, 95, 0.12), 0, 0.8), L(flame(0.42, 1700), 0.05, 0.7, 1.0, 2600, 90)]),
    "wheel_hit": (5, 0.34, [L(METAL, 0, 0.5, 0.75, 2300, decay=0.06), L(k5("Soft_heavy"), 0, 0.9, 1.0, 2200), L(["rpg:knifeSlice", "rpg:knifeSlice2"], 0.02, 0.3, 0.7, 2800, 200, 0.08)]),
    "wheel_charge": (3, 0.8, [L(k5("Soft_heavy"), 0, 1.0, 0.75, 1900), L(METAL[1:], 0, 0.5, 0.6, 2000, decay=0.09), L(rumble(85, 40, 0.16), 0, 1.0), L(flame(0.5, 1500), 0.05, 0.55), L(["rpg:knifeSlice2", "rpg:knifeSlice"], 0.05, 0.3, 0.6, 2500, decay=0.12)]),
    "wheel_fall": (3, 1.6, [L(METAL, 0, 0.5, 0.6, 1900, decay=0.1), L(["beast:cute_08", "beast:cute_02", "beast:cute_06"], 0.05, 0.6, 0.85, 2600)]
                   + [L(METAL[q % 4:q % 4 + 1], at, 0.42 * 0.86 ** q, 0.7 + 0.03 * q, 1700, decay=0.05) for q, at in enumerate((0.62, 0.8, 0.93, 1.02, 1.09, 1.14, 1.18))]
                   + [L(k5("Soft_heavy"), 0.62, 0.8, 0.9, 1800), L(rumble(60, 36, 0.14), 0.62, 0.7)]),
    "irons_burst": (3, 0.7, [L(METAL[:3], 0, 0.6, 0.8, 2600, decay=0.08), L(["item:chain_02", "item:chain_03", "item:chain_02"], 0.02, 0.35, 0.9, 3000, decay=0.2), L(k5("Soft_heavy"), 0, 0.7, 0.9, 1800), L(flame(0.5, 1900), 0.03, 0.6)]),
    "petrify": (3, 1.6, [L(["beast:breath", "beast2:breath_02", "beast:breath"], 0, 0.7, 0.45, 2300), L(indraw(0.7), 0.05, 0.5, 0.9, 1900, 120), L(["fall:rock_falling_03", "fall:rock_falling_06", "fall:rock_falling_09"], 0.3, 0.35, 0.8, 1900, decay=0.3),
                    L(["fall:rock_breaking_01", "fall:rock_breaking_02", "fall:rock_breaking_03"], 0.84, 0.9, 1.0, 2800, decay=0.35), L(k5("Soft_heavy"), 0.84, 0.7, 0.9, 1700), L(notes([659.3, 880.0, 1108.7], 0.07, 0.25), 0.86, 0.18, 1.0, 3000)]),
    "cleric_rise": (3, 2.1, [L(["beast:breath", "beast2:breath_02", "beast:breath"], 0, 0.35, 1.15, 2400), L(indraw(0.7), 0.05, 0.35, 0.9, 2200, 150), L(notes([392.0, 493.9, 587.3, 740.0, 880.0], 0.17, 0.45, "flute"), 0.25, 0.6, 1.0, 2400),
                       L(flaps(3, 0.2, 0.75), 0.5, 0.35, 0.8, 1900), L(k5("Wood_light"), 1.5, 0.45, 0.85, 2400), L(["foot:grass_000", "foot:grass_002", "foot:grass_004"], 1.51, 0.4, 0.8, 2600)]),
    "mage_gone": (3, 1.6, [L(indraw(0.52), 0, 0.95, 0.95, 2600, 110), L(["rpg:cloth1", "rpg:cloth2", "rpg:cloth3"], 0.1, 0.45, 0.9, 2600), L(k5("Soft_heavy"), 0.55, 0.8, 1.1, 2000, decay=0.1), L(rumble(120, 48, 0.16), 0.55, 0.5),
                     L(notes([622.3, 466.2, 311.1], 0.07, 0.2, "flute"), 0.56, 0.35, 1.0, 2200), L(k5("Wood_light"), 0.92, 0.4, 0.85, 2400), L(["rpg:bookClose", "rpg:bookPlace1", "rpg:bookPlace2"], 0.84, 0.4, 0.85, 2600), L(["rpg:cloth3", "rpg:cloth1", "rpg:cloth2"], 1.03, 0.45, 0.7, 2200)]),
    "fae_scatter": (3, 1.3, [L(["beast:breath", "beast2:breath_02", "beast:breath"], 0, 0.2, 1.4, 2800), L(notes([784.0, 987.8, 1174.7, 880.0], 0.08, 0.2, "flute"), 0.16, 0.45, 1.0, 2800), L(flaps(9, 0.07, 2.6), 0.2, 0.55, 1.2, 3400)]),
    "bloom_fall": (3, 1.8, [L(k5("Wood_light"), 0.06, 0.4, 0.8, 2200), L(["foot:grass_000", "foot:grass_002", "foot:grass_004"], 0.15, 0.5, 0.6, 2800), L(["foot:grass_001", "foot:grass_003", "foot:grass_000"], 0.4, 0.55, 0.55, 2800), L(["foot:grass_002", "foot:grass_004", "foot:grass_001"], 0.68, 0.5, 0.6, 2800),
                       L(notes([392.0, 493.9, 587.3, 784.0], 0.16, 0.35, "flute"), 0.45, 0.45, 1.0, 2400)]),
    "wildfire_gather": (3, 0.5, [L(indraw(0.44), 0, 0.9, 0.85, 2000, 90), L(flame(0.4, 1300), 0, 0.5, 1.0, 2000, 90)]),
    "mage_gather": (4, 0.6, [L(indraw(0.54), 0, 0.8, 1.0, 2600, 150), L(lambda rng, v: notes([311.1, 392.0, 466.2, 622.3], 0.12, 0.16, "flute")(rng, v), 0.04, 0.3, 1.0, 2600)]),
    # The Gryphon: the air parting round it, then talons, and one great beat of its wings
    "gryphon_stoop": (4, 0.4, [L(lunge(0.26, 1700), 0, 1.0, 1.0, 3400, 120), L(["rpg:cloth1", "rpg:cloth2", "rpg:cloth3"], 0.0, 0.35, 0.6, 2000)]),
    "gryphon_rake": (5, 0.65, [L(k5("Punch_heavy"), 0, 0.9, 1.0, 2800, decay=0.09), L("rpg:chop", 0, 0.5, 0.9, 4000, 120, 0.05), L(rip(0.13), 0, 0.6, 1.05, 4600, 300),
                              L(["rpg:cloth1", "rpg:cloth2", "rpg:cloth3"], 0.2, 0.9, 0.45, 1700, 60), L(["air:Swish 6", "air:Swish 3", "air:Swish 5", "air:Swish 1"], 0.2, 0.45, 0.42, 1300, 60)]),
    # The Infernal Engine. Its fire draws breath; then one blow, all of it at once: the arm into the bar and
    # a gun's thump under it, and the shot roaring off. No winch, no groan of timber.
    "engine_strain": (3, 0.72, [L(indraw(0.6), 0, 0.9, 0.8, 1700, 60), L(rumble(44, 60, 0.3), 0.05, 0.5)]),
    "engine_launch": (3, 1.3, [L(["bang:cannon_01", "bang:cannon_03"], 0, 0.8, 0.7, 2200), L(k5("Wood_heavy"), 0, 0.9, 0.6, 2800, decay=0.12), L(k5("Punch_heavy"), 0, 1.0, 0.6, 2400, decay=0.16), L(rumble(82, 30, 0.2), 0, 0.9),
                              L(flame(0.95, 1500), 0.03, 0.6, 1.0, 2600, 90), L(k5("Soft_heavy"), 0.22, 0.6, 0.6, 1800), L(["fall:rock_falling_01", "fall:rock_falling_02", "fall:rock_falling_03"], 0.24, 0.12, 0.6, 1900)]),
    # Setting itself up: the cover dragged off, four claws into the ground, the weight coming up on them, and it catches.
    "engine_setup": (3, 1.9, [L(["rpg:cloth1", "rpg:cloth2", "rpg:cloth3"], 0, 0.55, 0.6, 2600, 120), L(k5("Soft_medium"), 0.12, 0.3, 0.7, 1800)]
                     + [L(k5("Punch_heavy", q), at, g, 0.75, 2300, decay=0.09) for q, (at, g) in enumerate(((0.58, 0.6), (0.62, 0.7), (0.66, 0.9), (0.69, 0.7)))]
                     + [L(["mud:mud_05", "mud:mud_08", "mud:mud_10"], 0.64, 0.5, 0.6, 1900, 80, 0.12), L(rumble(76, 36, 0.18), 0.64, 0.9), L(rumble(40, 66, 0.32), 0.85, 0.5), L(k5("Wood_heavy", 2), 1.16, 0.45, 0.6, 2000, decay=0.08), L(flame(0.75, 1600), 1.24, 0.9, 1.0, 2700, 100)]),
    "engine_pack": (3, 1.5, [L(["beast:breath", "beast2:breath_02", "beast:breath"], 0, 0.5, 0.55, 1700), L(k5("Wood_heavy", 1), 0.3, 0.45, 0.6, 2000, decay=0.08), L(k5("Soft_heavy"), 0.66, 0.9, 0.6, 1900), L(["mud:mud_08", "mud:mud_03", "mud:mud_05"], 0.62, 0.5, 0.65, 1900, 80, 0.12),
                             L(rumble(64, 40, 0.14), 0.68, 0.7), L(["rpg:cloth3", "rpg:cloth1", "rpg:cloth2"], 0.9, 0.55, 0.6, 2600, 120), L(k5("Soft_medium", 2), 1.2, 0.35, 0.7, 1700)]),
    "engine_kindle": (3, 0.7, [L(flame(0.6, 1500), 0, 1.0, 1.0, 2600, 120), L(k5("Soft_medium"), 0, 0.3, 0.7)]),
    "engine_roll": (4, 0.5, [L(k5("Soft_heavy"), 0, 0.9, 0.6, 1300), L(rumble(52, 40, 0.12), 0, 0.6), L(["foot:concrete_000", "foot:concrete_001", "foot:concrete_002", "foot:concrete_003"], 0.03, 0.3, 0.45, 1500, 80)]),
    # The Souldrinker: breath, claws and something swallowed
    "soul_claw": (6, 0.3, [L(synth(S.soul_claw), 0, 0.6), L(["rpg:knifeSlice", "rpg:knifeSlice2"], 0, 0.35, 0.8, 3000, 300, 0.07), L(["mud:mud_02", "mud:mud_05", "mud:mud_08", "mud:mud_10", "mud:mud_14"], 0.015, 0.45, 1.1, 2500, 100, 0.06), L(k5("Punch_medium"), 0, 0.8, 1.0, 3000, decay=0.07)]),
    "claw_leap": (4, 0.4, [L(["air:Swish 6", "air:Swish 3", "air:Swish 5", "air:Swish 1"], 0.02, 0.7, 0.6, 2600), L(["beast:breath", "beast2:breath_02", "beast:breath", "beast2:breath_02"], 0, 0.7, 0.7, 2300)]),
    "soul_feed": (3, 0.9, [L(["beast2:snore_02", "beast2:weird_06", "beast2:misc_11"], 0, 0.55, 0.6, 1600), L(rumble(82, 50, 0.07), 0, 0.9), L(rumble(76, 46, 0.09), 0.2, 0.7), L(notes([220.0, 261.6, 329.6], 0.07, 0.2, "flute"), 0.02, 0.4, 1.0, 2500)]),
    "soul_fall": (3, 1.5, [L(["beast:breath", "beast2:breath_02", "beast:breath"], 0, 0.8, 0.45, 2300), L(["beast2:weird_06", "beast2:snore_02", "beast2:misc_11"], 0.03, 0.45, 0.65, 1700), L(k5("Soft_heavy"), 0.02, 0.6, 0.8),
                           L(notes([329.6, 392.0, 493.9, 659.3], 0.13, 0.28, "flute"), 0.18, 0.55, 1.0, 3000), L(k5("Glass_light"), 0.3, 0.12, 0.8, 3500)]),
    "entangle": (3, 0.8, [L(["mud:mud_10", "mud:mud_14", "mud:mud_05"], 0, 0.7, 0.6, 2500), L(["wood:wood_misc_07", "wood:wood_misc_06", "wood:wood_misc_03"], 0.06, 0.8, 0.7, 2300), L(["wood:wood_misc_03", "wood:wood_misc_07", "wood:wood_misc_06"], 0.2, 0.6, 0.85, 2500), L(k5("Wood_heavy"), 0.32, 0.8, 0.8)]),
    "root": (2, 0.7, [L(["wood:wood_misc_06", "wood:wood_misc_07"], 0, 0.8, 0.5, 1700), L(["mud:mud_14", "mud:mud_10"], 0.12, 0.6, 0.6, 2300), L(rumble(70, 40, 0.12), 0.05, 0.4)]),
    "brood_spit": (4, 0.32, [L(["beast:spit_02", "beast:spit_01", "beast:spit_03", "beast:spit_02"], 0, 0.7, 0.75, 2600, decay=0.14), L(k5("Soft_medium"), 0, 0.5)]),
    "brood_hit": (4, 0.28, [L(["slime:slime_03", "slime:slime_06", "slime:slime_09", "slime:slime_08"], 0, 0.8, 0.9, 3000, decay=0.09), L(k5("Soft_medium"), 0, 0.6, 1.1)]),
    "victory_human": (1, 3.6, [DRUM(75), L(rumble(75, 42, 0.25), 0.36, 0.55, 1.0, 900), L(notes([261.6, 392.0], 0.18, 0.4, "horn"), 0.0, 0.5, 1.0, 1900), L(notes([392.0, 523.3, 659.3], 0.2, 0.7, "horn"), 0.55, 0.6, 1.0, 2100), L(rumble(82, 42, 0.3), 1.15, 0.7, 1.0, 900), L(notes([523.3, 659.3, 784.0], 0.03, 1.2, "horn"), 1.2, 0.5, 1.0, 2100)]),
    "victory_faedrel": (1, 3.8, [L(["foot:grass_000"], 0, 0.5, 0.5, 2600), L(notes([392.0, 493.9, 587.3, 784.0], 0.2, 0.5, "flute"), 0.0, 0.7, 1.0, 2600), L(notes([659.3, 784.0, 987.8], 0.2, 0.7, "flute"), 0.95, 0.65, 1.0, 2600), L(notes([392.0, 587.3, 784.0], 0.04, 1.3, "flute"), 1.65, 0.7, 1.0, 2400), L(rumble(70, 45, 0.3), 1.65, 0.45)]),
    "victory_abyssal": (1, 3.6, [L(rumble(62, 34, 0.4), 0, 0.9), L(rumble(62, 34, 0.4), 0.45, 0.9), L(rumble(62, 34, 0.4), 0.9, 1.0), L(notes([110.0, 164.8, 220.0], 0.45, 0.6, "horn"), 0, 0.6, 1.0, 1500), L("beast2:roar_04", 1.35, 1.0, 0.7, 2200), L(flame(1.4, 1600), 1.35, 0.6), L(notes([220.0, 261.6, 329.6], 0.03, 1.2, "horn"), 1.4, 0.5, 1.0, 1700)]),
    "defeat": (1, 3.6, [L(rumble(60, 34, 0.5), 0, 0.8), L(notes([392.0, 349.2, 311.1, 261.6], 0.42, 0.7, "horn"), 0.1, 0.55, 1.0, 1500), L(rumble(54, 30, 0.6), 1.75, 0.8), L(notes([196.0, 233.1], 0.03, 1.2, "horn"), 1.8, 0.45, 1.0, 1300)]),
    "collapse_grove": (3, 2.4, [L(["foot:grass_000", "foot:grass_002", "foot:grass_004"], 0, 0.8, 0.5, 3000), L(["foot:grass_001", "foot:grass_003", "foot:grass_000"], 0.25, 0.8, 0.45, 2800), L(k5("Soft_heavy"), 0.3, 0.6, 0.6, 1500), L(rumble(62, 34, 0.5), 0.3, 0.7),
                          L(k5("Wood_heavy"), 0.75, 0.7, 0.5, 1900), L(k5("Soft_heavy"), 0.95, 0.9, 0.55, 1500), L(["foot:grass_002", "foot:grass_004", "foot:grass_001"], 0.95, 0.8, 0.45, 2600), L(k5("Wood_heavy"), 1.25, 0.5, 0.6, 1700), L(["foot:grass_003", "foot:grass_000", "foot:grass_002"], 1.5, 0.5, 0.5, 2400),
                          L(notes([392.0, 493.9, 587.3], 0.2, 0.4, "flute"), 1.6, 0.18, 1.0, 2200)]),
    "collapse_pit": (3, 2.4, [L(rumble(70, 28, 1.0), 0, 0.9), L(["fall:rock_falling_06", "fall:rock_falling_08", "fall:rock_falling_03"], 0.05, 0.6, 0.55, 2200), L(flame(1.3, 1500), 0.25, 0.8, 0.9, 2200), L(["bang:cannon_01", "bang:cannon_03"], 0.3, 0.45, 0.5, 1200),
                        L(["fall:rock_falling_07", "fall:rock_falling_09", "fall:rock_falling_06"], 0.7, 0.5, 0.5, 2000), L(indraw(0.8), 0.95, 0.55, 0.6, 1600, 60), L(k5("Soft_heavy"), 1.75, 1.0, 0.5, 1300), L(rumble(58, 30, 0.35), 1.75, 0.9)]),
    "building_burns": (3, 1.3, [L(flame(1.0, 1900), 0, 0.9, 1.0, 2800), L(k5("Soft_heavy"), 0, 0.5, 0.7, 1500), L(["fall:rock_breaking_01", "fall:rock_breaking_02", "fall:rock_breaking_03"], 0.02, 0.25, 0.7, 2000, decay=0.25)]),
    "collapse": (2, 2.2, [L(synth(S.collapse), 0, 0.7, 1.0, 2500), L(["bang:cannon_01", "bang:cannon_03"], 0, 0.5, 0.6, 1500), L(["fall:rock_falling_06", "fall:rock_falling_08"], 0.1, 0.6, 0.6, 3000), L(["fall:wood_breaking_02", "fall:wood_breaking_04"], 0.05, 0.6, 0.6, 3200), L(["fall:rock_falling_07", "fall:rock_falling_09"], 0.6, 0.45, 0.65, 3000), L(["fall:wood_falling_01", "fall:wood_falling_02"], 0.8, 0.35, 0.7, 3000)]),
}


def table():
    t = {}
    for name, (count, longest, layers) in COMBAT.items():
        t[name] = (count, longest, layers, None)
    for prefix, rows, count, longest, loud in (("order_", ORDER, 3, 0.55, 0.2), ("ready_", READY, 1, 1.3, 0.24), ("done_", DONE, 1, 1.6, 0.26)):
        for name, layers in rows.items():
            t[prefix + name] = (count, longest, layers, loud)
    return t


def level(x, loud):
    """Sets the loudest 50 ms to the same level for every voice, so none jumps out; peaks that
    would clip are rounded off."""
    x = x / max(np.sqrt(np.convolve(np.pad(x, 2205) ** 2, np.ones(2205) / 2205, "valid").max()), 1e-9) * loud
    return np.where(np.abs(x) > 0.6, np.sign(x) * (0.6 + 0.3 * np.tanh((np.abs(x) - 0.6) / 0.3)), x)


def main():
    global pack_root
    args = sys.argv[1:]
    if "--packs" in args:
        i = args.index("--packs")
        pack_root = args[i + 1]
        del args[i:i + 2]
    for name, (count, longest, layers, loud) in table().items():
        if args and name not in args:
            continue
        for v in range(count):
            rng = np.random.default_rng(1000 * v + sum(map(ord, name)))
            x = S.finish(render(rng, v, layers), longest)
            S.save(os.path.join(S.OUT, "%s_%d.wav" % (name, v + 1)), level(x, loud) if loud else x)
        print(name)


if __name__ == "__main__":
    main()
