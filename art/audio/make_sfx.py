"""Synthesizes the game's sound effects into assets/sfx/<name>_<variant>.wav (44.1 kHz mono).

Most sounds are built from oscillators, filtered noise, saturation and a convolution reverb, so
they are original and can be re-tuned by editing the numbers here. The sword clash starts from real
blade-on-blade recordings (CC0, see samples/CREDITS.md) and is layered and dirtied up here. Each sound has a few variants
that the game picks between at random so repeats don't sound mechanical.

Run with any Python 3 that has numpy (Blender's bundled one works):
    "C:/Program Files/Blender Foundation/Blender 3.0/3.0/python/bin/python.exe" art/audio/make_sfx.py
"""
import math
import os
import sys
import wave

import numpy as np

SR = 44100
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "sfx")
SAMPLES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples")


# --- Building blocks -----------------------------------------------------------------------

def n_of(seconds):
    return int(seconds * SR)


def taxis(n):
    return np.arange(n) / SR


class Mix:
    """A buffer that layers are added into at given start times."""

    def __init__(self, seconds):
        self.buf = np.zeros(n_of(seconds))

    def add(self, x, at=0.0, gain=1.0):
        """Layers x in at `at` seconds. The last 30% of every layer is tapered to silence, so a
        layer that is cut off while still ringing fades out instead of clicking."""
        i = n_of(at)
        n = min(len(x), len(self.buf) - i)
        if n > 0:
            k = max(int(n * 0.3), 1)
            taper = np.ones(n)
            taper[-k:] = 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, k))
            self.buf[i:i + n] += x[:n] * taper * gain


def env(n, decay, attack=0.001):
    """Linear attack then exponential decay (decay = time constant in seconds)."""
    t = taxis(n)
    a = np.clip(t / attack, 0.0, 1.0) if attack > 0 else 1.0
    return a * np.exp(-t / decay)


def glide(f0, f1, tau, n):
    """A frequency that falls (or rises) from f0 toward f1 with time constant tau."""
    return f1 + (f0 - f1) * np.exp(-taxis(n) / tau)


def osc(freq, n, phase=0.0):
    f = np.broadcast_to(np.asarray(freq, dtype=float), (n,))
    return np.sin(2.0 * np.pi * np.cumsum(f) / SR + phase)


def noise(rng, n):
    return rng.uniform(-1.0, 1.0, n)


def drive(x, amount):
    """Soft saturation: thickens and adds punch without hard clipping."""
    return np.tanh(x * amount) / np.tanh(amount)


def biquad(x, kind, freq, q=0.707):
    """RBJ biquad filter (lp, hp or bp). freq may be an array; coefficients update every 32
    samples, which is plenty for sweeps."""
    n = len(x)
    f = np.broadcast_to(np.asarray(freq, dtype=float), (n,))
    xs = x.tolist()
    y = [0.0] * n
    x1 = x2 = y1 = y2 = 0.0
    for s in range(0, n, 32):
        w = 2.0 * math.pi * min(max(float(f[s]), 10.0), SR * 0.45) / SR
        cw, al = math.cos(w), math.sin(w) / (2.0 * q)
        if kind == "lp":
            b0, b1, b2 = (1 - cw) / 2, 1 - cw, (1 - cw) / 2
        elif kind == "hp":
            b0, b1, b2 = (1 + cw) / 2, -(1 + cw), (1 + cw) / 2
        else:  # bp, constant 0 dB peak
            b0, b1, b2 = al, 0.0, -al
        a0, a1, a2 = 1 + al, -2 * cw, 1 - al
        b0, b1, b2, a1, a2 = b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0
        for i in range(s, min(s + 32, n)):
            xi = xs[i]
            yi = b0 * xi + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
            x2, x1, y2, y1 = x1, xi, y1, yi
            y[i] = yi
    return np.array(y)


def metal(rng, n, f0, ratios, amps, decays, detune=0.0035):
    """Struck metal: inharmonic partials, each doubled slightly out of tune so it shimmers."""
    t = taxis(n)
    out = np.zeros(n)
    for r, a, d in zip(ratios, amps, decays):
        for dt in (0.0, detune):
            out += 0.5 * a * np.sin(2 * np.pi * f0 * r * (1 + dt) * t + rng.uniform(0, 2 * np.pi)) * np.exp(-t / d)
    return out * np.clip(t / 0.0004, 0, 1)


def _fftconv(a, b):
    size = 1 << (len(a) + len(b) - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(a, size) * np.fft.rfft(b, size), size)[:len(a) + len(b) - 1]


def reverb(x, rng, length, wet, bright=3000.0, predelay=0.015):
    """Convolution with a synthetic room: decaying noise that darkens as it fades."""
    n = n_of(length)
    t = taxis(n)
    ir = rng.standard_normal(n) * np.exp(-6.9 * t / length)  # -60 dB at `length`
    dark = biquad(ir, "lp", bright * np.exp(-t / (length * 0.35)) + 250.0)
    ir = dark
    ir[:n_of(predelay)] = 0.0
    ir /= math.sqrt(np.sum(ir ** 2))
    tail = _fftconv(x, ir)
    out = tail * wet
    out[:len(x)] += x
    return out


def finish(x, max_len=None, tail_fade=0.05):
    """Removes DC rumble, trims silence at both ends (a sound must start on its first sample:
    even a few ms of dead air makes an action feel laggy), caps the length with a fade, and
    normalizes."""
    x = biquad(x, "hp", 28.0)
    peak = np.max(np.abs(x))
    loud = np.nonzero(np.abs(x) > peak * 0.001)[0]
    if len(loud):
        x = x[max(loud[0] - n_of(0.0005), 0):loud[-1] + 1]
    if max_len is not None and len(x) > n_of(max_len):
        x = x[:n_of(max_len)]
        tail_fade = max(tail_fade, max_len * 0.3)
    k = min(n_of(tail_fade), len(x))
    x[-k:] *= np.linspace(1, 0, k) ** 2
    return x / np.max(np.abs(x)) * 0.89


# --- The sounds ----------------------------------------------------------------------------

# Satisfying hits (see the sound notes in sfx.gd): a sharp transient for snap, a body, a low thump
# for weight, short tails and as little noise bed as possible; many variants so repeats differ.

def bow(rng, v):
    """Archer looses: the bowstring's twang and slap, the limbs' thock, a quick arrow whoosh."""
    m = Mix(0.32)
    n = n_of(0.28)
    t = taxis(n)
    f0 = 104.0 + 5.0 * v + rng.uniform(-2, 2)
    phase = 2 * np.pi * np.cumsum(f0 * (1 + 0.2 * np.exp(-t / 0.012))) / SR  # pitch drops as it settles
    twang = sum(np.sin(k * phase) * np.exp(-t / (0.12 / k ** 0.6)) / k for k in range(1, 10))
    m.add(twang * np.clip(t / 0.0015, 0, 1), 0.0, 0.8)
    nc = n_of(0.008)
    m.add(biquad(noise(rng, nc) * env(nc, 0.0012, 0.0), "hp", 2500), 0.0, 0.9)  # string slap
    nt = n_of(0.07)
    m.add(drive(osc(glide(300, 160, 0.008, nt), nt) * env(nt, 0.018, 0.0), 2.0), 0.0, 0.55)  # limb thock
    nw = n_of(0.14)
    tw = taxis(nw)
    whoosh = biquad(noise(rng, nw), "bp", 2600 * np.exp(-tw / 0.06) + 700, q=2.5)
    m.add(whoosh * np.clip(tw / 0.01, 0, 1) * np.exp(-tw / 0.035), 0.003, 0.6)
    return reverb(m.buf, rng, 0.25, 0.05)


def arrow_hit(rng, v):
    """The arrow lands: a meaty thunk with a woody knock; now and then the shaft quivers."""
    m = Mix(0.28)
    n = n_of(0.16)
    m.add(drive(osc(glide(165, 70, 0.014, n), n) * env(n, 0.04, 0.0), 2.2), 0.0, 1.0)
    nc = n_of(0.006)
    m.add(biquad(noise(rng, nc) * env(nc, 0.001, 0.0), "hp", 1800), 0.0, 0.7)       # tip bites
    m.add(biquad(noise(rng, n), "bp", 600 + 70 * v, q=8) * env(n, 0.022, 0.0), 0.0, 1.3)  # wood knock
    if v % 2 == 0:
        nq = n_of(0.2)
        tq = taxis(nq)
        quiver = osc(250 + 15 * v, nq) * (0.5 + 0.5 * np.sin(2 * np.pi * 38 * tq)) * env(nq, 0.06, 0.008)
        m.add(quiver, 0.005, 0.14)
    return reverb(m.buf, rng, 0.2, 0.04)


BEAM = (1.0, 2.756, 5.404, 8.933, 13.34, 18.64, 24.81)  # bending modes of a free bar


def modal_ir(rng, n, freqs, amps, decays):
    """Impulse response of a bank of resonant modes: what a struck object rings with."""
    t = taxis(n)
    out = np.zeros(n)
    for f, a, d in zip(freqs, amps, decays):
        if f < SR * 0.45:
            out += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 2 * np.pi)) * np.exp(-t / d)
    return out


def blade(rng, n, f1, ring):
    """A steel blade's modes: low bending modes, a few strong high 'singing' modes doubled
    slightly out of tune so they beat, and a dense cluster of short bright plate modes."""
    f, a, d = [], [], []
    for k, r in enumerate(BEAM):
        f.append(f1 * r * rng.uniform(0.985, 1.015))
        a.append((0.25, 0.35, 0.5, 0.6, 0.6, 0.55, 0.5)[k])
        d.append(ring * 0.9 / (1 + 0.35 * k))
    for _ in range(4):
        fs = rng.uniform(2100, 5200)
        for detune in (1.0, 1.0 + rng.uniform(0.0015, 0.004)):
            f.append(fs * detune)
            a.append(rng.uniform(0.6, 1.0))
            d.append(ring * rng.uniform(0.5, 0.9))
    for fc in np.exp(rng.uniform(np.log(1200), np.log(15000), 46)):
        f.append(fc)
        a.append(rng.uniform(0.25, 0.9) * (fc / 2000) ** -0.25)
        d.append(ring * 0.18 * (1000 / fc) ** 0.7 * rng.uniform(0.6, 1.4))
    return modal_ir(rng, n, f, a, d)


def crush(x, levels, hold):
    """Lo-fi grit: coarse quantizing plus sample-and-hold (deliberate aliasing)."""
    y = np.round(x * levels) / levels
    return np.repeat(y[::hold], hold)[:len(x)]


def sample(name):
    with wave.open(os.path.join(SAMPLES, name + ".wav")) as w:
        return np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768.0


def stretch(x, speed):
    """Plays x back at another speed (pitch and length change together, like a tape)."""
    n = int(len(x) / speed)
    return np.fft.irfft(np.fft.rfft(x), n) * n / len(x)


def sword(rng, v):
    """Swordsman's blow: a real blade-on-blade hit (one of eight recordings), made bigger and
    dirtier, starting on the first sample so it lands with the swing's hit frame. Layers: the
    recording; a slowed copy for weight; an overdriven, bit-crushed copy for grit (only for the
    first few ms, so it crunches without hissing); the hit ringing a synthetic blade for a short
    shimmer; a tight thud; a slap off a nearby wall and a small room."""
    m = Mix(0.6)
    rec = biquad(sample(f"sword_clash_{v + 1}"), "hp", 120.0)
    rec /= np.max(np.abs(rec))
    m.add(rec, 0.0, 1.0)
    heavy = biquad(stretch(rec, 0.56 + 0.015 * v), "lp", 4500)
    m.add(heavy * env(len(heavy), 0.12, 0.0), 0.0, 0.5)
    grit = biquad(crush(np.tanh(rec * 10.0), 8, 3), "hp", 1200)
    m.add(grit * env(len(grit), 0.025, 0.0), 0.0, 0.28)

    n = n_of(0.5)
    strike = rec[:n_of(0.004)] * np.hanning(n_of(0.004))
    ring = _fftconv(strike, blade(rng, n, 190.0 + 12.0 * v, 0.35))[:n]
    m.add(ring / np.max(np.abs(ring)), 0.0, 0.12)

    nt = n_of(0.12)
    m.add(drive(osc(glide(175, 65, 0.01, nt), nt) * env(nt, 0.035, 0.0), 3.0), 0.0, 0.3)
    m.add(biquad(noise(rng, nt), "lp", 600) * env(nt, 0.012, 0.0), 0.0, 0.12)

    x = drive(m.buf / np.max(np.abs(m.buf)) * 2.0, 1.0)   # glue: pulls the shimmer up under the hit
    out = Mix(len(x) / SR + 0.08)
    out.add(x)
    out.add(biquad(x, "lp", 3000), 0.055 + 0.006 * v, 0.1)  # slap off a nearby wall
    return reverb(out.buf, rng, 0.35, 0.07, bright=5000)


def pick(rng, v):
    """A worker's pick bites into a mineral crystal: a bright crystalline tink that rings for a
    moment, a small crunch of chips and a tap of weight. Short, so a mineral line of workers
    ticks along like a busy mine instead of droning."""
    m = Mix(0.3)
    n = n_of(0.25)
    f0 = rng.uniform(1900, 2600)
    tink = metal(rng, n, f0, (1, 1.52, 2.31, 3.17, 4.4), (1, 0.7, 0.5, 0.35, 0.2),
                 (0.09, 0.06, 0.045, 0.03, 0.02), detune=0.004)
    m.add(tink, 0.0, 0.55)
    nc = n_of(0.004)
    m.add(biquad(noise(rng, nc) * env(nc, 0.0007, 0.0), "hp", 3000), 0.0, 0.9)        # strike
    for _ in range(3 + v % 3):                                                         # chips
        nk = n_of(0.02)
        chip = metal(rng, nk, rng.uniform(4000, 7500), (1, 1.7), (1, 0.4), (0.008, 0.005))
        m.add(chip, rng.uniform(0.006, 0.05), 0.18 * rng.uniform(0.5, 1.0))
    nt = n_of(0.06)
    m.add(drive(osc(glide(240, 120, 0.006, nt), nt) * env(nt, 0.014, 0.0), 2.5), 0.0, 0.5)
    return reverb(m.buf, rng, 0.22, 0.06, bright=7000)


def clank(rng, v):
    """A worker's tool striking a foe: short, bright and boxy."""
    m = Mix(0.25)
    n = n_of(0.2)
    m.add(metal(rng, n, rng.uniform(850, 1100), (1, 2.6, 4.1, 6.3), (1, 0.6, 0.4, 0.25),
                (0.08, 0.05, 0.035, 0.02)), 0.0, 0.5)
    m.add(drive(osc(glide(170, 80, 0.012, n), n) * env(n, 0.03, 0.0), 2.5), 0.0, 0.8)
    nc = n_of(0.006)
    m.add(biquad(noise(rng, nc) * env(nc, 0.0012, 0.0), "hp", 2000), 0.0, 0.6)
    return reverb(m.buf, rng, 0.2, 0.05)


def heal(rng, v):
    """Cleric's blessing: a soft rising arpeggio of bells with a few sparkles."""
    m = Mix(1.2)
    chord = ((880.0, 1108.7, 1318.5, 1760.0), (659.3, 880.0, 1108.7, 1318.5), (783.99, 987.77, 1174.66, 1567.98))[v]
    n = n_of(0.9)
    t = taxis(n)
    for i, f in enumerate(chord):
        bell = (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.45)
                + 0.3 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.2)
                + 0.1 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t / 0.1))
        bell += 0.3 * np.sin(2 * np.pi * f * 1.003 * t) * np.exp(-t / 0.45)   # chorus
        m.add(bell * np.clip(t / 0.003, 0, 1), 0.045 * i, 0.45 * 0.85 ** i)
    for _ in range(6):
        ns = n_of(0.1)
        ping = osc(rng.uniform(3000, 6000), ns) * env(ns, 0.035, 0.0015)
        m.add(ping, rng.uniform(0.04, 0.4), 0.06 * rng.uniform(0.4, 1.0))
    return reverb(m.buf, rng, 0.9, 0.25, bright=6000)


def death(rng, v):
    """An armored soldier falls: knees, then body thudding down, a few plates clinking."""
    m = Mix(0.75)
    n = n_of(0.3)
    m.add(drive(osc(glide(100, 45, 0.03, n), n) * env(n, 0.09, 0.0), 2.5), 0.0, 1.0)
    m.add(biquad(noise(rng, n), "lp", 300) * env(n, 0.04, 0.0), 0.0, 0.6)
    second = 0.13 + 0.03 * v
    m.add(drive(osc(glide(88, 42, 0.03, n), n) * env(n, 0.08, 0.0), 2.5), second, 0.65)
    m.add(biquad(noise(rng, n), "lp", 280) * env(n, 0.035, 0.0), second, 0.4)
    at = 0.01
    for k in range(4 + v % 2):  # armor plates clinking as they settle
        at += rng.exponential(0.04)
        nk = n_of(0.08)
        clink = metal(rng, nk, rng.uniform(1800, 4200), (1, 2.7, 5.2), (1, 0.5, 0.25), (0.045, 0.03, 0.015))
        m.add(clink, at, 0.26 * 0.8 ** k)
    for _ in range(10):  # a little mail rattle
        ng = n_of(0.006)
        m.add(biquad(noise(rng, ng), "hp", 4000) * env(ng, 0.002, 0.0), rng.uniform(0.0, 0.2), 0.08)
    return reverb(m.buf, rng, 0.35, 0.07)


def collapse(rng, v):
    """A building comes down: a crack, a deep boom, rumbling timbers and stone, debris raining
    down, and an echo back off the hills."""
    m = Mix(2.4)
    nc = n_of(0.03)
    m.add(drive(biquad(noise(rng, nc), "hp", 900) * env(nc, 0.005, 0.0), 3.0), 0.0, 0.9)    # crack
    nb = n_of(1.2)
    boom = osc(glide(72, 29, 0.15, nb), nb) * env(nb, 0.5, 0.002)
    m.add(drive(boom, 2.5), 0.0, 1.0)
    m.add(biquad(noise(rng, nb), "lp", 160) * env(nb, 0.35, 0.002), 0.0, 0.9)
    nr = n_of(1.6)
    tr = taxis(nr)
    wobble = np.abs(biquad(rng.standard_normal(nr), "lp", 7)) * 25 + 0.4
    rumble = biquad(noise(rng, nr), "lp", 280) * wobble * np.clip(tr / 0.05, 0, 1) * np.exp(-tr / 0.5)
    m.add(rumble, 0.03, 0.7)
    for _ in range(8):  # timbers snapping
        nk = n_of(0.06)
        crk = biquad(noise(rng, nk), "bp", rng.uniform(700, 2600), q=3) * env(nk, rng.uniform(0.01, 0.025), 0.0)
        m.add(crk, rng.uniform(0.05, 0.9), 0.5 * rng.uniform(0.5, 1.0))
    for _ in range(6):  # stone chunks landing
        nk = n_of(0.15)
        m.add(drive(osc(glide(170, 80, 0.015, nk), nk) * env(nk, 0.04, 0.0), 2.0), rng.uniform(0.15, 1.1), 0.35)
    for _ in range(30):  # debris patter, thinning out
        u = rng.uniform() ** 1.6
        nk = n_of(0.02)
        tick = biquad(noise(rng, nk), "bp", rng.uniform(1200, 5000), q=4) * env(nk, 0.006, 0.0)
        m.add(tick, 0.3 + 1.2 * u, 0.25 * (1 - u * 0.85))
    echo = biquad(m.buf.copy(), "lp", 1100)                                     # off the hills
    m.add(echo, 0.26 + 0.05 * v, 0.22)
    return reverb(m.buf, rng, 1.6, 0.22, bright=1800)


# --- The Mage: glassy, humming, otherworldly (no wood, steel or bells like the others) -------

def fm(carrier, ratio, index, n, index_decay=None):
    """Two-operator FM: a carrier frequency (array or number) bent by a modulator at carrier *
    ratio. index_decay makes the modulation fade, so the tone starts buzzy and settles glassy."""
    c = np.broadcast_to(np.asarray(carrier, dtype=float), (n,))
    idx = index * (np.exp(-taxis(n) / index_decay) if index_decay else 1.0)
    mod = np.sin(2 * np.pi * np.cumsum(c * ratio) / SR) * idx
    return np.sin(2 * np.pi * np.cumsum(c) / SR + mod)


def sparkle(rng, m, count, start, spread, gain, lo=2500.0, hi=7000.0):
    """Scattered glassy pings, like dust of light."""
    for _ in range(count):
        ns = n_of(0.07)
        ping = fm(rng.uniform(lo, hi), 1.41, 0.8, ns, 0.01) * env(ns, 0.02, 0.0008)
        m.add(ping, start + rng.uniform(0, spread), gain * rng.uniform(0.4, 1.0))


def arcane_bolt(rng, v):
    """The Mage looses an orb: a rising glassy 'fwum' with a purr of FM under it, a soft
    swirl of air and a few sparkles shed as it goes."""
    m = Mix(0.4)
    n = n_of(0.32)
    t = taxis(n)
    base = 200.0 * 2 ** (v / 12.0) * rng.uniform(0.98, 1.02)
    rise = base * (1.0 + 2.2 * (1 - np.exp(-t / 0.08)))
    shape = np.clip(t / 0.006, 0, 1) * np.exp(-t / 0.09)
    m.add(fm(rise, 0.5, 2.2, n, 0.06) * shape, 0.0, 0.6)          # the purr, turning glassy
    m.add(osc(rise * 2.01, n) * shape * np.exp(-t / 0.05), 0.0, 0.3)
    m.add(drive(osc(glide(150, 75, 0.02, n), n) * env(n, 0.04, 0.0), 2.0), 0.0, 0.45)  # push
    nw = n_of(0.2)
    tw = taxis(nw)
    swirl = biquad(noise(rng, nw), "bp", 900 + 2500 * (tw / 0.2), q=4.0)
    m.add(swirl * np.sin(np.pi * tw / 0.2) ** 2, 0.0, 0.25)
    sparkle(rng, m, 4, 0.03, 0.15, 0.12)
    return reverb(m.buf, rng, 0.3, 0.1, bright=6000)


def arcane_hit(rng, v):
    """The orb bursts: a round bubbly pop with a falling zap and a spray of glassy sparkles."""
    m = Mix(0.35)
    n = n_of(0.2)
    m.add(drive(osc(glide(220 + 15 * v, 70, 0.025, n), n) * env(n, 0.045, 0.0), 2.5), 0.0, 1.0)  # pop
    nz = n_of(0.12)
    zap = fm(glide(1800 + 120 * v, 300, 0.03, nz), 1.5, 3.0, nz, 0.03) * env(nz, 0.03, 0.0)
    m.add(zap, 0.0, 0.35)
    nc = n_of(0.005)
    m.add(biquad(noise(rng, nc) * env(nc, 0.001, 0.0), "hp", 2500), 0.0, 0.5)
    sparkle(rng, m, 6, 0.005, 0.09, 0.22)
    return reverb(m.buf, rng, 0.3, 0.08, bright=7000)


def starfall_charge(rng, v):
    """The Mage gathers Starfall: a shimmering chord swelling and rising, beating faster as the
    power builds, glittering more and more toward the release."""
    m = Mix(0.85)
    n = n_of(0.8)
    t = taxis(n)
    root = (110.0, 98.0)[v % 2]
    rise = 1.0 + 0.5 * (t / 0.8) ** 2
    swell = np.clip(t / 0.5, 0, 1) ** 1.5 * np.clip((0.8 - t) / 0.06, 0, 1)
    wobble = 1.0 + 0.4 * np.sin(2 * np.pi * np.cumsum(4.0 + 14.0 * t / 0.8) / SR)  # beats speed up
    for ratio, g in ((1.0, 0.5), (1.5, 0.3), (2.0, 0.35), (3.0, 0.15)):
        for det in (0.997, 1.004):
            m.add(fm(root * ratio * det * rise, 2.0, 0.6, n) * swell * wobble, 0.0, g * 0.5)
    for k in range(14):  # glitter, thicker toward the end
        at = 0.8 * (1 - (1 - k / 14) ** 0.5) * rng.uniform(0.85, 1.0)
        ns = n_of(0.06)
        m.add(fm(rng.uniform(3000, 7000), 1.41, 0.8, ns, 0.01) * env(ns, 0.018, 0.0008), at, 0.08 + 0.1 * k / 14)
    return reverb(m.buf, rng, 0.5, 0.15, bright=6000)


def starfall(rng, v):
    """The stars strike: a quick volley of glassy impacts landing on top of one another, a deep
    whump under them, a crack, and a shower of shattering light that rings out briefly."""
    m = Mix(1.5)
    nb = n_of(0.6)
    m.add(drive(osc(glide(90, 32, 0.07, nb), nb) * env(nb, 0.22, 0.001), 2.5), 0.03, 1.0)  # whump
    m.add(biquad(noise(rng, nb), "lp", 220) * env(nb, 0.12, 0.001), 0.03, 0.6)
    nc = n_of(0.02)
    m.add(drive(biquad(noise(rng, nc), "hp", 1500) * env(nc, 0.004, 0.0), 3.0), 0.03, 0.6)  # crack
    at = 0.0
    for k in range(7):  # the stars landing, a rapid stutter
        nk = n_of(0.15)
        thud = drive(osc(glide(260, 90, 0.012, nk), nk) * env(nk, 0.03, 0.0), 2.0)
        tink = fm(rng.uniform(1500, 3200), 1.41, 1.5, nk, 0.02) * env(nk, 0.05, 0.0005)
        m.add(thud * 0.5 + tink * 0.35, at, 0.8 * (0.75 + 0.25 * rng.uniform()))
        at += rng.uniform(0.012, 0.035)
    ns = n_of(0.9)  # the shimmer of shattering light
    shards = metal(rng, ns, rng.uniform(1400, 1800), (1, 1.37, 1.93, 2.61, 3.4, 4.47),
                   (1, 0.8, 0.6, 0.45, 0.35, 0.25), (0.35, 0.28, 0.22, 0.17, 0.12, 0.09), detune=0.006)
    m.add(shards, 0.05, 0.22)
    sparkle(rng, m, 16, 0.05, 0.45, 0.14, lo=3000, hi=9000)
    return reverb(m.buf, rng, 0.9, 0.18, bright=5000)


def crackle(rng, m, count, start, spread, gain):
    """Pops and snaps of burning: tiny bright clicks scattered over a stretch of time."""
    for _ in range(count):
        n = n_of(0.006)
        c = biquad(noise(rng, n) * env(n, 0.0012, 0.0), "bp", rng.uniform(2500, 6000), q=2.0)
        m.add(c, start + rng.uniform(0, spread), gain * rng.uniform(0.4, 1.0))


def fire_spit(rng, v):
    """A Salamander spits fire: a throaty 'hwoff' (a low gulp of air that swells and is shoved
    out), a roaring breath of filtered noise sweeping up and a few crackles flying off with it."""
    m = Mix(0.4)
    n = n_of(0.3)
    t = taxis(n)
    base = 70.0 * 2 ** (v / 12.0) * rng.uniform(0.97, 1.03)
    gulp = drive(osc(glide(base * 1.8, base, 0.05, n), n) * np.clip(t / 0.02, 0, 1) * np.exp(-t / 0.07), 2.5)
    m.add(gulp, 0.0, 0.8)
    roar = noise(rng, n)
    roar = biquad(roar, "bp", 400 + 2200 * (1 - np.exp(-t / 0.06)), q=0.9)
    shape = np.clip(t / 0.015, 0, 1) * np.exp(-t / 0.09)
    m.add(drive(roar * shape * 3.0, 1.8), 0.0, 0.55)
    m.add(biquad(noise(rng, n), "lp", 900) * shape, 0.0, 0.35)      # rumble of the breath
    crackle(rng, m, 6, 0.02, 0.2, 0.35)
    return reverb(m.buf, rng, 0.25, 0.08, bright=4000)


def fire_hit(rng, v):
    """The fire gob lands: a wet splat-thump, a whoomph as it catches, then a short sizzle and
    crackle (cut short: burning is shown, not heard for its whole length)."""
    m = Mix(0.45)
    n = n_of(0.12)
    m.add(drive(osc(glide(150 + 10 * v, 55, 0.02, n), n) * env(n, 0.04, 0.0), 3.0), 0.0, 0.9)   # thump
    ns = n_of(0.02)
    m.add(biquad(noise(rng, ns) * env(ns, 0.006, 0.0), "bp", 1400, q=1.2), 0.0, 0.7)            # splat
    nw = n_of(0.3)
    tw = taxis(nw)
    whoomph = biquad(noise(rng, nw), "lp", 500 + 1500 * np.exp(-tw / 0.05)) * np.clip(tw / 0.03, 0, 1) * np.exp(-tw / 0.1)
    m.add(whoomph * 2.0, 0.01, 0.6)
    sizzle = biquad(noise(rng, nw), "hp", 5000) * np.clip(tw / 0.04, 0, 1) * np.exp(-tw / 0.12)
    m.add(sizzle, 0.03, 0.18)
    crackle(rng, m, 8, 0.03, 0.28, 0.4)
    return reverb(m.buf, rng, 0.25, 0.06, bright=5000)


def baloth_smash(rng, v):
    """The Baloth's fists hit the ground: a huge low thud with a cracking snap on top, stone
    grinding apart, and an arcane crackle running out through the cracks. Short tail."""
    m = Mix(0.6)
    n = n_of(0.35)
    m.add(drive(osc(glide(95 - 6 * v, 32, 0.05, n), n) * env(n, 0.12, 0.0), 4.0), 0.0, 1.0)   # thud
    m.add(drive(osc(glide(210, 80, 0.015, n), n) * env(n, 0.03, 0.0), 2.5), 0.0, 0.5)         # punch
    nc = n_of(0.012)
    m.add(biquad(noise(rng, nc) * env(nc, 0.003, 0.0), "bp", 2200, q=1.0), 0.0, 0.9)        # snap
    ng = n_of(0.3)
    tg = taxis(ng)
    grind = biquad(noise(rng, ng), "bp", 300 + 500 * np.exp(-tg / 0.1), q=1.5) * np.clip(tg / 0.01, 0, 1) * np.exp(-tg / 0.1)
    m.add(drive(grind * 3.0, 2.0), 0.01, 0.45)
    nz = n_of(0.2)
    zap = fm(glide(900 + 60 * v, 200, 0.05, nz), 1.41, 4.0, nz, 0.05) * env(nz, 0.06, 0.005)
    m.add(zap, 0.03, 0.18)
    crackle(rng, m, 6, 0.03, 0.25, 0.3)
    return reverb(m.buf, rng, 0.45, 0.12, bright=2500)


def rite_summon(rng, v):
    """The Rite completes and the Baloth rises: a deep boom under a dissonant swell of voices
    (a tritone, beating), falling into a growl, with glassy shards scattering."""
    m = Mix(2.0)
    n = n_of(1.0)
    t = taxis(n)
    m.add(drive(osc(glide(70, 28, 0.15, n), n) * env(n, 0.35, 0.0), 3.0), 0.0, 1.0)            # boom
    for f, g in ((110.0, 0.35), (155.6, 0.3), (220.0, 0.2), (311.1, 0.15)):                   # tritones
        shape = np.clip(t / 0.05, 0, 1) * np.exp(-t / 0.45)
        m.add(fm(f * (1 - 0.15 * t), 1.0, 1.5, n, 0.3) * shape, 0.0, g)
    ng = n_of(0.8)
    growl = biquad(noise(rng, ng), "lp", 260) * np.sin(2 * np.pi * 28 * taxis(ng)) ** 2
    m.add(growl * np.clip(taxis(ng) / 0.1, 0, 1) * np.exp(-taxis(ng) / 0.35) * 3.0, 0.08, 0.5)
    sparkle(rng, m, 10, 0.0, 0.5, 0.2, lo=1500.0, hi=5000.0)
    return reverb(m.buf, rng, 1.2, 0.3, bright=3000)


def blink(rng, v):
    """Dimensional Blink: space folds. A quick hollow suck down into nothing, then a bright,
    glassy pop and a scatter of glitter where they land. Short."""
    m = Mix(0.55)
    n = n_of(0.16)
    t = taxis(n)
    f = 900.0 * (1 - t / 0.16) ** 2 + 120 + 20 * v
    m.add(fm(f, 1.5, 1.2, n) * np.clip(t / 0.03, 0, 1) * np.clip((0.16 - t) / 0.02, 0, 1), 0.0, 0.35)
    np_ = n_of(0.3)
    tp = taxis(np_)
    root = (520.0, 587.0, 466.0)[v % 3]
    for ratio, g in ((1.0, 0.4), (2.01, 0.25), (3.0, 0.15)):
        m.add(fm(root * ratio, 1.41, 0.5, np_) * np.exp(-tp / 0.09), 0.16, g)
    m.add(biquad(noise(rng, np_), "hp", 3000.0) * np.exp(-tp / 0.04), 0.16, 0.25)
    sparkle(rng, m, 9, 0.18, 0.25, 0.1)
    return reverb(m.buf, rng, 0.45, 0.2, bright=7000)


def screech(rng, v):
    """A gryphon's battle screech: a raw raptor cry. A harsh, rasping FM tone sweeping up then
    tearing down, a scratch of noise through a sweeping band, short and loud."""
    m = Mix(0.75)
    n = n_of(0.6)
    t = taxis(n)
    f = 1400 + 900 * np.sin(np.clip(t / 0.5, 0, 1) * np.pi) ** 0.6 - 500 * t + 30 * v
    shape = np.clip(t / 0.02, 0, 1) * np.exp(-np.maximum(t - 0.25, 0) / 0.12)
    rasp = fm(f, 1.5, 3.5, n, 0.4) * shape
    m.add(drive(rasp * 2.0, 3.0), 0.0, 0.55)
    m.add(fm(f * 0.5, 2.01, 2.0, n, 0.3) * shape, 0.0, 0.3)
    nb = n_of(0.5)
    tb = taxis(nb)
    scratch = biquad(noise(rng, nb), "bp", 2500 + 1500 * np.sin(np.clip(tb / 0.45, 0, 1) * np.pi), q=2.0)
    m.add(scratch * np.clip(tb / 0.01, 0, 1) * np.exp(-tb / 0.2) * 1.5, 0.0, 0.35)
    return reverb(m.buf, rng, 0.5, 0.15, bright=4000)


def horn(rng, v):
    """A unit reports for duty: a short two-note war horn call."""
    m = Mix(1.4)
    notes = (((0.0, 0.17, 293.66), (0.15, 0.55, 440.0)),
             ((0.0, 0.17, 220.0), (0.15, 0.55, 293.66)))[v]
    for start, dur, f in notes:
        n = n_of(dur + 0.1)
        t = taxis(n)
        vib = 1 + 0.006 * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - 0.12) / 0.1, 0, 1)
        phase = 2 * np.pi * np.cumsum(f * vib) / SR
        bright = np.clip(t / 0.04, 0, 1) * (0.7 + 0.3 * np.exp(-t / 0.1))   # brassy blat at onset
        tone = sum(np.sin(k * phase) * np.exp(-k / (1.5 + 9 * bright)) / k ** 0.9 for k in range(1, 15))
        shape = np.clip(t / 0.025, 0, 1) * np.clip((dur + 0.08 - t) / 0.08, 0, 1)
        m.add(tone * shape, start, 0.5)
        m.add(biquad(noise(rng, n), "bp", 1300, q=1) * shape * 0.03, start, 1.0)  # breath
    return reverb(m.buf, rng, 1.6, 0.3, bright=4000)


# --- The Faedrel: wet, woody, breathy and glassy (fungus, bark, wings and ghostlight) ----------

def squelch(rng, v):
    """A Mycolid's cap-butt into a crystal (or a foe): a short wet squish with a soft thump."""
    m = Mix(0.25)
    n = n_of(0.12)
    t = taxis(n)
    m.add(drive(osc(glide(140 + 12 * v, 60, 0.02, n), n) * env(n, 0.035, 0.0), 2.0), 0.0, 0.8)
    wet = biquad(noise(rng, n), "bp", 900 + 1600 * np.exp(-t / 0.03) + 60 * v, q=5.0)
    m.add(wet * np.clip(t / 0.004, 0, 1) * np.exp(-t / 0.04), 0.0, 1.1)
    nc = n_of(0.006)
    m.add(biquad(noise(rng, nc) * env(nc, 0.0015, 0.0), "hp", 2000), 0.0, 0.35)  # crystal tick
    return reverb(m.buf, rng, 0.15, 0.04)


def wolf_bite(rng, v):
    """A Dire Wolf bites: a snarl's rasp, jaws snapping shut and a wet tearing thump."""
    m = Mix(0.3)
    nr = n_of(0.09)
    tr = taxis(nr)
    rasp = biquad(noise(rng, nr), "bp", 500 + 40 * v, q=2.0) * (0.5 + 0.5 * np.sin(2 * np.pi * 60 * tr) ** 2)
    m.add(drive(rasp * np.clip(tr / 0.01, 0, 1) * np.exp(-tr / 0.05) * 3.0, 2.0), 0.0, 0.5)  # snarl
    nc = n_of(0.01)
    m.add(drive(biquad(noise(rng, nc) * env(nc, 0.002, 0.0), "bp", 2600, q=1.5), 2.0), 0.045, 1.0)  # snap
    n = n_of(0.12)
    m.add(drive(osc(glide(180, 70, 0.015, n), n) * env(n, 0.03, 0.0), 2.5), 0.045, 0.8)
    nt = n_of(0.07)
    m.add(biquad(noise(rng, nt), "bp", 1100, q=3) * env(nt, 0.02, 0.0), 0.05, 0.5)  # tear
    return reverb(m.buf, rng, 0.15, 0.04)


def spear(rng, v):
    """A Centaur's spear thrust: a short hard whoosh of the shaft, and the leaf blade punching in
    with a tight, meaty thunk and a little wooden knock of the haft."""
    m = Mix(0.25)
    n = n_of(0.08)
    t = taxis(n)
    whoosh = biquad(noise(rng, n), "bp", glide(700, 1900 + 120 * v, 0.03, n), q=2.0)
    m.add(whoosh * np.clip(t / 0.03, 0, 1) * np.exp(-np.maximum(t - 0.05, 0) / 0.01) * 1.6, 0.0, 0.4)
    ns = n_of(0.012)
    m.add(drive(biquad(noise(rng, ns) * env(ns, 0.003, 0.0), "bp", 3000 - 150 * v, q=1.5), 2.0), 0.06, 0.7)  # the blade bites
    nk = n_of(0.1)
    m.add(drive(osc(glide(160 + 8 * v, 65, 0.015, nk), nk) * env(nk, 0.03, 0.0), 2.5), 0.06, 0.8)       # thunk
    nh = n_of(0.05)
    m.add(osc(620 + 30 * v, nh) * env(nh, 0.012, 0.0), 0.065, 0.15)                                    # the haft knocks
    return reverb(m.buf, rng, 0.15, 0.05)


def trample(rng, v):
    """A Centaur charges: a quick drumroll of hooves building to a gallop, the ground thudding
    under them, and a rush of wind past."""
    m = Mix(0.6)
    at = 0.0
    for k in range(9):
        nh = n_of(0.07)
        g = 0.5 + 0.5 * min(k / 4, 1.0)
        m.add(drive(osc(glide(120 + rng.uniform(-10, 10), 50, 0.02, nh), nh) * env(nh, 0.025, 0.0), 3.0), at, 0.6 * g)
        nc = n_of(0.02)
        m.add(biquad(noise(rng, nc) * env(nc, 0.005, 0.0), "bp", 1300 + rng.uniform(-200, 200), q=1.2), at, 0.35 * g)
        at += [0.075, 0.045, 0.06][k % 3] * rng.uniform(0.9, 1.1)
    n = n_of(0.55)
    t = taxis(n)
    wind = biquad(noise(rng, n), "bp", 500 + 1400 * np.clip(t / 0.5, 0, 1) + 40 * v, q=0.9)
    m.add(wind * np.clip(t / 0.2, 0, 1) * np.exp(-np.maximum(t - 0.4, 0) / 0.06) * 0.8, 0.0, 0.35)
    return reverb(m.buf, rng, 0.25, 0.08)


def trample_hit(rng, v):
    """Run down: a heavy body thud, a grunt of air knocked out, and dirt sprayed."""
    m = Mix(0.25)
    n = n_of(0.14)
    m.add(drive(osc(glide(110 + 8 * v, 40, 0.03, n), n) * env(n, 0.05, 0.0), 4.0), 0.0, 0.9)
    ns = n_of(0.03)
    m.add(drive(biquad(noise(rng, ns) * env(ns, 0.008, 0.0), "bp", 900 + 100 * v, q=1.0), 2.5), 0.0, 0.7)
    nd = n_of(0.12)
    td = taxis(nd)
    m.add(biquad(noise(rng, nd), "hp", 2500) * np.clip(td / 0.01, 0, 1) * np.exp(-td / 0.04), 0.015, 0.25)  # dirt
    return reverb(m.buf, rng, 0.15, 0.05)


def thorn_throw(rng, v):
    """A Dryad flings a thorn spear: a creak of green wood bending and a sharp hiss of air."""
    m = Mix(0.28)
    nk = n_of(0.05)
    creak = biquad(noise(rng, nk), "bp", 320 + 30 * v, q=12) * (0.5 + 0.5 * np.sin(2 * np.pi * 90 * taxis(nk)))
    m.add(creak * env(nk, 0.02, 0.003) * 3.0, 0.0, 0.5)
    nw = n_of(0.16)
    tw = taxis(nw)
    hiss = biquad(noise(rng, nw), "bp", 1500 + 4000 * (tw / 0.16), q=3.0)
    m.add(hiss * np.sin(np.pi * np.clip(tw / 0.12, 0, 1)) ** 2, 0.02, 0.6)
    nt = n_of(0.06)
    m.add(drive(osc(glide(260, 140, 0.01, nt), nt) * env(nt, 0.015, 0.0), 2.0), 0.02, 0.35)
    return reverb(m.buf, rng, 0.2, 0.05)


def thorn_hit(rng, v):
    """The thorn lands: a woody thunk and a quick rustle of leaves."""
    m = Mix(0.22)
    n = n_of(0.1)
    m.add(drive(osc(glide(200 + 10 * v, 85, 0.012, n), n) * env(n, 0.03, 0.0), 2.0), 0.0, 0.9)
    m.add(biquad(noise(rng, n), "bp", 750 + 50 * v, q=7) * env(n, 0.02, 0.0), 0.0, 1.0)   # wood
    nr = n_of(0.12)
    rustle = biquad(noise(rng, nr), "hp", 3500) * (0.4 + 0.6 * (rng.random(nr) > 0.8))
    m.add(rustle * env(nr, 0.04, 0.003), 0.01, 0.25)
    return reverb(m.buf, rng, 0.18, 0.04)


def fae_bolt(rng, v):
    """A Fae looses a bolt: a quick high chirp of light over a flutter of wings."""
    m = Mix(0.25)
    n = n_of(0.14)
    t = taxis(n)
    f = 1500.0 * 2 ** (v / 12.0) * (1.0 + 0.8 * (1 - np.exp(-t / 0.03)))
    m.add(fm(f, 2.0, 1.2, n, 0.03) * np.clip(t / 0.003, 0, 1) * np.exp(-t / 0.05), 0.0, 0.5)
    nf = n_of(0.1)
    flutter = biquad(noise(rng, nf), "bp", 1800, q=1.5) * (np.sin(2 * np.pi * 85 * taxis(nf)) > 0.3)
    m.add(flutter * env(nf, 0.04, 0.005), 0.0, 0.25)
    sparkle(rng, m, 3, 0.01, 0.08, 0.12, lo=5000, hi=9000)
    return reverb(m.buf, rng, 0.25, 0.08, bright=8000)


def fae_hit(rng, v):
    """The bolt strikes: a bright glassy pop with a crackle of static."""
    m = Mix(0.22)
    n = n_of(0.1)
    m.add(drive(osc(glide(500 + 30 * v, 160, 0.012, n), n) * env(n, 0.025, 0.0), 2.0), 0.0, 0.6)
    nz = n_of(0.08)
    m.add(fm(glide(3200 + 150 * v, 900, 0.02, nz), 1.5, 2.5, nz, 0.02) * env(nz, 0.025, 0.0), 0.0, 0.35)
    crackle(rng, m, 5, 0.0, 0.06, 0.4)
    return reverb(m.buf, rng, 0.2, 0.06, bright=8000)


def wisp_burst(rng, v):
    """A Wisp bursts: a hollow ghostly whump on the first sample, a glassy crack and a spray of
    sparks. Kept short: a swarm of them going off mustn't smear."""
    m = Mix(0.3)
    n = n_of(0.25)
    t = taxis(n)
    m.add(drive(osc(glide(240 + 15 * v, 45, 0.035, n), n) * env(n, 0.06, 0.0), 3.0), 0.0, 1.0)  # whump
    hollow = fm(glide(700 + 40 * v, 250, 0.04, n), 0.5, 2.0, n, 0.04) * np.exp(-t / 0.05)
    m.add(hollow, 0.0, 0.3)
    nc = n_of(0.01)
    m.add(drive(biquad(noise(rng, nc) * env(nc, 0.002, 0.0), "hp", 2000), 2.0), 0.0, 0.5)  # crack
    sparkle(rng, m, 7, 0.0, 0.1, 0.2, lo=2500, hi=7000)
    return reverb(m.buf, rng, 0.25, 0.08, bright=5000)


def treant_smash(rng, v):
    """A Treefolk's branch-fist comes down: a deep wooden boom, a crack of splitting bark and
    a creak of the great limbs."""
    m = Mix(0.5)
    n = n_of(0.3)
    m.add(drive(osc(glide(110 - 6 * v, 38, 0.04, n), n) * env(n, 0.09, 0.0), 3.5), 0.0, 1.0)  # boom
    m.add(biquad(noise(rng, n), "bp", 420 + 30 * v, q=6) * env(n, 0.04, 0.0), 0.0, 1.2)       # wood body
    nc = n_of(0.015)
    m.add(drive(biquad(noise(rng, nc) * env(nc, 0.003, 0.0), "bp", 1900, q=1.0), 2.5), 0.0, 0.8)  # crack
    nk = n_of(0.18)
    creak = biquad(noise(rng, nk), "bp", 220, q=14) * (0.5 + 0.5 * np.sin(2 * np.pi * 45 * taxis(nk)))
    m.add(creak * env(nk, 0.08, 0.02) * 2.5, 0.05, 0.35)
    return reverb(m.buf, rng, 0.35, 0.1, bright=2500)


def entangle(rng, v):
    """Entangle's roots burst up: earth tearing, a rush of creaking, snaking roots and a dull
    thump as they clamp tight."""
    m = Mix(0.8)
    n = n_of(0.35)
    t = taxis(n)
    m.add(drive(osc(glide(80, 35, 0.06, n), n) * env(n, 0.1, 0.0), 3.0), 0.0, 0.9)          # heave
    tear = biquad(noise(rng, n), "lp", 900 + 1500 * np.exp(-t / 0.05))
    m.add(drive(tear * np.clip(t / 0.01, 0, 1) * np.exp(-t / 0.08) * 2.5, 2.0), 0.0, 0.6)   # earth
    for k in range(5):  # roots creaking as they snake up
        nk = n_of(0.12)
        creak = biquad(noise(rng, nk), "bp", rng.uniform(180, 420), q=14) * (0.5 + 0.5 * np.sin(2 * np.pi * rng.uniform(40, 90) * taxis(nk)))
        m.add(creak * env(nk, 0.05, 0.01) * 2.5, 0.03 + k * rng.uniform(0.025, 0.05), 0.4)
    nb = n_of(0.12)
    m.add(drive(osc(glide(150, 70, 0.02, nb), nb) * env(nb, 0.03, 0.0), 2.0), 0.22, 0.6)      # clamp
    return reverb(m.buf, rng, 0.35, 0.1, bright=2500)


def root(rng, v):
    """A Treefolk sinks its roots in: a low groan of wood and soil crumbling."""
    m = Mix(0.5)
    n = n_of(0.4)
    t = taxis(n)
    groan = biquad(noise(rng, n), "bp", 160 + 20 * v + 60 * np.exp(-t / 0.15), q=10) * (0.5 + 0.5 * np.sin(2 * np.pi * 32 * t))
    m.add(groan * np.clip(t / 0.03, 0, 1) * np.exp(-t / 0.15) * 3.0, 0.0, 0.7)
    m.add(drive(osc(glide(90, 45, 0.05, n), n) * env(n, 0.1, 0.0), 2.0), 0.0, 0.6)
    crumble = biquad(noise(rng, n), "bp", 1200, q=1.0) * (rng.random(n) > 0.93)
    m.add(crumble * np.exp(-t / 0.12), 0.02, 0.35)
    return reverb(m.buf, rng, 0.3, 0.08, bright=2500)


def call(rng, v):
    """A Faedrel unit or building is ready: a breathy two-note wooden flute call over a soft
    chime (where the Humans blow a horn)."""
    m = Mix(1.2)
    notes = (((0.0, 0.16, 587.33), (0.14, 0.5, 880.0)),
             ((0.0, 0.16, 440.0), (0.14, 0.5, 659.25)))[v]
    for start, dur, f in notes:
        n = n_of(dur + 0.1)
        t = taxis(n)
        vib = 1 + 0.008 * np.sin(2 * np.pi * 5.0 * t) * np.clip((t - 0.1) / 0.1, 0, 1)
        phase = 2 * np.pi * np.cumsum(f * vib) / SR
        tone = np.sin(phase) + 0.25 * np.sin(2 * phase) + 0.08 * np.sin(3 * phase)   # hollow flute
        shape = np.clip(t / 0.04, 0, 1) * np.clip((dur + 0.08 - t) / 0.08, 0, 1)
        m.add(tone * shape, start, 0.45)
        m.add(biquad(noise(rng, n), "bp", f * 2, q=3) * shape * 0.25, start, 1.0)  # breath
    sparkle(rng, m, 5, 0.15, 0.4, 0.08, lo=3000, hi=6000)
    return reverb(m.buf, rng, 1.2, 0.3, bright=5000)


def seed(rng, v):
    """A seed is planted (or a Dryad gathers Entangle): a soft earthy pat and a rising shimmer
    of green life."""
    m = Mix(0.5)
    n = n_of(0.1)
    m.add(drive(osc(glide(130, 60, 0.02, n), n) * env(n, 0.03, 0.0), 2.0), 0.0, 0.7)
    m.add(biquad(noise(rng, n), "lp", 700) * env(n, 0.025, 0.0), 0.0, 0.5)
    ns = n_of(0.4)
    ts = taxis(ns)
    rise = fm(500 * 2 ** (v / 12.0) * (1 + 1.0 * ts / 0.4), 2.0, 0.5, ns) * np.sin(np.pi * ts / 0.4) ** 2
    m.add(rise, 0.04, 0.25)
    sparkle(rng, m, 5, 0.1, 0.3, 0.1, lo=2500, hi=6000)
    return reverb(m.buf, rng, 0.4, 0.15, bright=5000)


# ---------------------------------------------------------------- the Abyssal Horde

def cackle(rng, v):
    """An Abyssal unit or building is ready: a goblin's wheezing cackle, three or four nasal
    'heh' pulses stepping down, over a low hellfire rumble (where Humans blow a horn)."""
    m = Mix(0.9)
    base = (520.0, 470.0)[v % 2]
    for k in range(4 - v % 2):
        n = n_of(0.09)
        t = taxis(n)
        f = base * (1.0 - 0.06 * k) * (1 + 0.15 * np.exp(-t / 0.02))
        voice = fm(f, 1.0, 2.5, n, 0.05) + 0.6 * fm(f * 2.02, 1.0, 1.5, n, 0.05)
        nasal = biquad(voice, "bp", 1400, q=2.5) + 0.4 * biquad(voice, "bp", 2800, q=4)
        breath = biquad(noise(rng, n), "bp", 3000, q=1.5) * 0.4
        shape = np.clip(t / 0.008, 0, 1) * np.exp(-t / 0.035)
        m.add(drive((nasal + breath) * shape * 2.0, 1.5), 0.08 + 0.12 * k, 0.5)
    nr = n_of(0.7)
    tr = taxis(nr)
    m.add(biquad(noise(rng, nr), "lp", 160) * np.clip(tr / 0.1, 0, 1) * np.exp(-tr / 0.3) * 2.5, 0.0, 0.5)
    return reverb(m.buf, rng, 0.5, 0.18, bright=3500)


def gnaw(rng, v):
    """A Gnawer (or Broodling) bites: a shrill rat squeal and a quick crunch of teeth."""
    m = Mix(0.18)
    n = n_of(0.07)
    t = taxis(n)
    squeal = fm(glide(3200 + 200 * v, 2400, 0.03, n), 1.5, 1.2, n, 0.03)
    m.add(squeal * np.clip(t / 0.004, 0, 1) * np.exp(-t / 0.025), 0.0, 0.3)
    nc = n_of(0.03)
    crunch = drive(biquad(noise(rng, nc), "bp", 1800 + 150 * v, q=1.2) * env(nc, 0.006, 0.0) * 3.0, 2.0)
    m.add(crunch, 0.03, 0.8)
    m.add(crunch, 0.05, 0.4)
    return m.buf








def brood_spit(rng, v):
    """A Broodmother spits: a gurgling hawk of ichor, wet and thick."""
    m = Mix(0.3)
    n = n_of(0.22)
    t = taxis(n)
    gurgle = biquad(noise(rng, n), "bp", 400 + 40 * v, q=3) * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 28 * t)))
    m.add(drive(gurgle * np.clip(t / 0.02, 0, 1) * np.exp(-t / 0.08) * 3.0, 2.0), 0.0, 0.7)
    np_ = n_of(0.04)
    m.add(biquad(noise(rng, np_), "bp", 1200, q=2) * env(np_, 0.01, 0.0) * 2.0, 0.12, 0.6)
    return m.buf


def brood_hit(rng, v):
    """The ichor splats and hisses."""
    m = Mix(0.25)
    n = n_of(0.08)
    m.add(drive(biquad(noise(rng, n), "lp", 900) * env(n, 0.02, 0.0) * 3.0, 2.0), 0.0, 0.7)
    nh = n_of(0.2)
    th = taxis(nh)
    m.add(biquad(noise(rng, nh), "hp", 4000) * np.clip(th / 0.02, 0, 1) * np.exp(-th / 0.07) * 0.6, 0.02, 0.5)
    return m.buf


def soul_claw(rng, v):
    """A Souldrinker rakes with its claws: a quick tearing swish, three nails scraping in a row,
    and a dull wet hit. Short and dry."""
    m = Mix(0.22)
    n = n_of(0.08)
    t = taxis(n)
    swish = biquad(noise(rng, n), "bp", glide(1400, 3800 + 200 * v, 0.03, n), q=2.0)
    m.add(swish * np.clip(t / 0.02, 0, 1) * np.exp(-t / 0.03), 0.0, 0.35)
    for k in range(3):  # the three nails
        ns = n_of(0.025)
        scr = biquad(noise(rng, ns), "bp", 3000 + 400 * k + 120 * v, q=4.0) * env(ns, 0.008, 0.0)
        m.add(drive(scr * 3.0, 2.0), 0.035 + 0.012 * k, 0.45)
    nh = n_of(0.09)
    m.add(drive(osc(glide(160 + 10 * v, 60, 0.03, nh), nh) * env(nh, 0.04, 0.0), 2.5), 0.04, 0.6)
    m.add(biquad(noise(rng, nh), "lp", 900) * env(nh, 0.03, 0.0), 0.04, 0.5)
    return m.buf


def soul_sip(rng, v):
    """A Souldrinker swallows a soul: a ghostly breath drawn in, rising, with a pale glassy
    shimmer, closing in a low satisfied gulp."""
    m = Mix(0.5)
    n = n_of(0.35)
    t = taxis(n)
    breath = biquad(noise(rng, n), "bp", 500 + 2200 * (t / 0.35) ** 1.5 + 60 * v, q=3.0)
    m.add(breath * np.clip(t / 0.15, 0, 1) * np.exp(-np.maximum(t - 0.25, 0) / 0.04), 0.0, 0.5)
    shim = fm(glide(700 + 50 * v, 1500, 0.2, n), 2.01, 0.8, n, 0.1)
    m.add(shim * np.clip(t / 0.2, 0, 1) * np.exp(-np.maximum(t - 0.25, 0) / 0.05), 0.0, 0.12)
    ng = n_of(0.1)
    m.add(drive(osc(glide(120, 70, 0.04, ng), ng) * env(ng, 0.04, 0.005), 2.0), 0.28, 0.5)
    return reverb(m.buf, rng, 0.3, 0.2, bright=4000)


def engine_launch(rng, v):
    """An Infernal Engine lets fly: the creak of the winch letting go, a massive wooden THWACK as
    the arm slams the crossbar, the whole frame groaning, and the roar of the fireball tearing
    off into the sky."""
    m = Mix(1.0)
    nc = n_of(0.12)
    tc = taxis(nc)
    creak = biquad(noise(rng, nc), "bp", 600 + 300 * np.sin(tc * 90), q=6.0) * np.clip(tc / 0.03, 0, 1)
    m.add(drive(creak * 2.0, 2.0), 0.0, 0.25)
    nt = n_of(0.3)
    m.add(drive(osc(glide(140 + 6 * v, 45, 0.05, nt), nt) * env(nt, 0.09, 0.0), 4.0), 0.1, 1.0)    # thwack
    ns = n_of(0.02)
    m.add(biquad(noise(rng, ns) * env(ns, 0.004, 0.0), "bp", 1500, q=0.8), 0.1, 1.0)
    ng = n_of(0.35)
    tg = taxis(ng)
    groan = biquad(noise(rng, ng), "bp", 220 + 40 * np.sin(tg * 25), q=5.0) * np.clip(tg / 0.02, 0, 1) * np.exp(-tg / 0.12)
    m.add(drive(groan * 3.0, 2.0), 0.13, 0.4)
    nr = n_of(0.7)
    tr = taxis(nr)
    roar = biquad(noise(rng, nr), "bp", 900 - 500 * (tr / 0.7) + 40 * v, q=1.2)
    m.add(roar * np.clip(tr / 0.05, 0, 1) * np.exp(-tr / 0.25) * 1.6, 0.12, 0.5)
    crackle(rng, m, 8, 0.12, 0.4, 0.25)
    return reverb(m.buf, rng, 0.5, 0.15, bright=2500)


def engine_fall(rng, v):
    """The fireball comes down: a rising, howling shriek of fire falling out of the sky."""
    m = Mix(0.8)
    n = n_of(0.75)
    t = taxis(n)
    k = t / 0.75
    howl = biquad(noise(rng, n), "bp", 400 + 1800 * k ** 1.8 + 50 * v, q=4.0)
    m.add(howl * (0.15 + 0.85 * k ** 1.5) * 1.6, 0.0, 0.6)
    tone = osc(260 + 700 * k ** 2 + 20 * v, n) * (k ** 2) * 0.4
    m.add(tone, 0.0, 0.25)
    m.add(biquad(noise(rng, n), "lp", 500) * k ** 2, 0.0, 0.35)
    return m.buf


def engine_impact(rng, v):
    """It crashes down: a huge, deep boom that hits in the chest, the snap of the blast, earth
    torn up and thrown, then fire roaring up out of the crater and crackling."""
    m = Mix(1.4)
    n = n_of(0.8)
    t = taxis(n)
    m.add(drive(osc(glide(80 - 4 * v, 24, 0.12, n), n) * env(n, 0.3, 0.0), 5.0), 0.0, 1.0)        # boom
    m.add(drive(osc(glide(240, 70, 0.02, n), n) * env(n, 0.05, 0.0), 3.0), 0.0, 0.6)             # punch
    ns = n_of(0.02)
    m.add(biquad(noise(rng, ns) * env(ns, 0.005, 0.0), "bp", 2400, q=0.7), 0.0, 1.0)              # snap
    blast = biquad(noise(rng, n), "lp", 250 + 4000 * np.exp(-t / 0.05))
    m.add(drive(blast * np.clip(t / 0.003, 0, 1) * np.exp(-t / 0.22) * 2.5, 2.5), 0.0, 0.8)
    for k in range(6):  # clods of earth thudding down
        nd = n_of(0.05)
        m.add(biquad(noise(rng, nd), "lp", 600) * env(nd, 0.015, 0.0) * 1.5, 0.15 + 0.08 * k + rng.uniform(0, 0.05), 0.3)
    nf = n_of(0.8)
    tf = taxis(nf)
    fire = biquad(noise(rng, nf), "bp", 700 + 500 * np.exp(-tf / 0.3), q=0.9)
    m.add(fire * np.clip(tf / 0.08, 0, 1) * np.exp(-tf / 0.3) * 1.4, 0.05, 0.45)
    crackle(rng, m, 16, 0.08, 0.9, 0.35)
    return reverb(m.buf, rng, 0.8, 0.2, bright=2200, predelay=0.03)


def ratchet(rng, m, at, clicks, rate, pitch=1.0, gain=1.0):
    """A winch ratchet: a run of hard pawl clicks, each a bright tick on a dull knock."""
    t = at
    for k in range(clicks):
        nc = n_of(0.012)
        m.add(biquad(noise(rng, nc) * env(nc, 0.003, 0.0), "bp", 3200 * pitch + rng.uniform(-300, 300), q=3.0) * 2.0, t, 0.5 * gain)
        nk = n_of(0.04)
        m.add(osc(glide(420 * pitch, 260 * pitch, 0.01, nk), nk) * env(nk, 0.008, 0.0), t, 0.3 * gain)
        t += 1.0 / rate * rng.uniform(0.85, 1.15)
    return t


def chain(rng, m, at, links, spacing, gain=1.0):
    """Chain links knocking together."""
    for k in range(links):
        nl = n_of(0.02)
        m.add(biquad(noise(rng, nl), "bp", 4200 + rng.uniform(-700, 700), q=8.0) * env(nl, 0.005, 0.0) * 2.0,
              at + spacing * k * rng.uniform(0.7, 1.3), 0.25 * gain)


def creak(rng, m, at, dur, f0, f1, gain=1.0):
    """Timber and iron under strain: a stick-slip groan sliding from f0 to f1."""
    n = n_of(dur)
    t = taxis(n)
    f = f0 + (f1 - f0) * (t / dur) + 25 * np.sin(t * math.tau * 9)
    rasp = biquad(noise(rng, n), "bp", f, q=9.0) * (1.0 + 0.8 * np.sign(np.sin(np.cumsum(f / 6.0) * math.tau / SR)))
    m.add(drive(rasp * np.clip(t / 0.03, 0, 1) * np.clip((dur - t) / 0.06, 0, 1) * 3.0, 2.0), at, 0.35 * gain)


def stake(rng, m, at, pitch, gain=1.0):
    """An iron stake hammered into the earth: a heavy clunk with a ring and a thud of soil."""
    nh = n_of(0.14)
    m.add(drive(osc(glide(170 * pitch, 60, 0.025, nh), nh) * env(nh, 0.05, 0.0), 3.5), at, 0.8 * gain)
    nc = n_of(0.03)
    m.add(biquad(noise(rng, nc) * env(nc, 0.008, 0.0), "bp", 1900 * pitch, q=2.0), at, 0.7 * gain)
    nr = n_of(0.3)
    m.add(osc(1350 * pitch, nr) * env(nr, 0.08, 0.0) * 0.12, at, gain)  # the iron rings
    nd = n_of(0.08)
    m.add(biquad(noise(rng, nd), "lp", 500) * env(nd, 0.025, 0.0) * 1.5, at + 0.01, 0.4 * gain)


def engine_setup(rng, v):
    """An Infernal Engine sets up: the winch cranks the frame down, two stakes are hammered into
    the ground, the chains pull taut and the whole frame settles with a groan."""
    m = Mix(1.2)
    p = 1.0 + 0.04 * v
    t = ratchet(rng, m, 0.0, 6, 18.0, p)
    stake(rng, m, t + 0.04, p)
    stake(rng, m, t + 0.24, 0.92 * p)
    chain(rng, m, t + 0.38, 7, 0.03)
    creak(rng, m, t + 0.42, 0.32, 210 * p, 150 * p, 0.8)
    return reverb(m.buf, rng, 0.35, 0.12, bright=3200)


def engine_pack(rng, v):
    """It packs up: the stakes wrenched out of the earth with a squeal and a pop, chains rattling
    loose, and a quick spin of the winch hauling the frame back up."""
    m = Mix(1.0)
    p = 1.0 + 0.05 * v
    creak(rng, m, 0.0, 0.22, 320 * p, 520 * p)
    for k, at in enumerate((0.2, 0.34)):  # the stakes come free
        ns = n_of(0.05)
        m.add(biquad(noise(rng, ns), "lp", 900) * env(ns, 0.015, 0.0) * 1.6, at, 0.45)
        nk = n_of(0.08)
        m.add(drive(osc(glide(260 * p - 20 * k, 140, 0.02, nk), nk) * env(nk, 0.03, 0.0), 2.5), at, 0.45)
    chain(rng, m, 0.38, 10, 0.028, 1.1)
    ratchet(rng, m, 0.55, 7, 26.0, 1.12 * p, 0.8)
    return reverb(m.buf, rng, 0.3, 0.1, bright=3500)


def wildfire_throw(rng, v):
    """A Wildfire hurls a gout of flame: a quick bright 'fwip' of fire, a flutter of flame
    tearing through the air and a spit of sparks."""
    m = Mix(0.3)
    n = n_of(0.22)
    t = taxis(n)
    fwip = biquad(noise(rng, n), "bp", glide(900, 3200 + 150 * v, 0.06, n), q=1.6)
    flutter = 1.0 + 0.6 * np.sin(t * math.tau * 38)
    m.add(fwip * flutter * np.clip(t / 0.01, 0, 1) * np.exp(-t / 0.06) * 1.8, 0.0, 0.6)
    m.add(biquad(noise(rng, n), "lp", 600) * np.clip(t / 0.01, 0, 1) * np.exp(-t / 0.05), 0.0, 0.4)
    crackle(rng, m, 5, 0.01, 0.15, 0.3)
    return m.buf


def wildfire_hit(rng, v):
    """The flame splashes: a soft whump and a hiss."""
    m = Mix(0.25)
    n = n_of(0.18)
    t = taxis(n)
    m.add(biquad(noise(rng, n), "lp", 400 + 1200 * np.exp(-t / 0.03)) * np.clip(t / 0.005, 0, 1) * np.exp(-t / 0.06) * 1.6, 0.0, 0.6)
    m.add(biquad(noise(rng, n), "hp", 4500 + 200 * v) * np.clip(t / 0.01, 0, 1) * np.exp(-t / 0.07), 0.0, 0.2)
    crackle(rng, m, 4, 0.01, 0.12, 0.25)
    return m.buf


def wildfire_flare(rng, v):
    """A Wildfire flares for its last charge: a rising roar, like a gas fire catching all at once."""
    m = Mix(0.6)
    n = n_of(0.5)
    t = taxis(n)
    roar = biquad(noise(rng, n), "bp", 300 + 2500 * np.clip(t / 0.4, 0, 1) ** 0.7 + 60 * v, q=0.8)
    m.add(drive(roar * np.clip(t / 0.08, 0, 1) * np.exp(-np.maximum(t - 0.3, 0) / 0.08) * 2.5, 2.0), 0.0, 0.6)
    m.add(drive(osc(glide(55, 110, 0.35, n), n) * np.clip(t / 0.1, 0, 1) * np.exp(-np.maximum(t - 0.3, 0) / 0.08), 2.0), 0.0, 0.4)
    crackle(rng, m, 10, 0.05, 0.45, 0.35)
    return m.buf


def wildfire_burst(rng, v):
    """It reaches its foe and bursts: a hard boom, a blast of fire roaring out, crackles falling."""
    m = Mix(0.7)
    n = n_of(0.3)
    t = taxis(n)
    m.add(drive(osc(glide(120 + 8 * v, 38, 0.12, n), n) * np.exp(-t / 0.12), 3.0), 0.0, 0.9)    # boom
    nb = n_of(0.5)
    tb = taxis(nb)
    blast = biquad(noise(rng, nb), "lp", 300 + 3500 * np.exp(-tb / 0.06))
    m.add(drive(blast * np.clip(tb / 0.004, 0, 1) * np.exp(-tb / 0.14) * 2.5, 2.0), 0.0, 0.7)
    crackle(rng, m, 14, 0.04, 0.6, 0.4)
    return reverb(m.buf, rng, 0.4, 0.12, bright=3500)


def hellbolt(rng, v):
    """A Hellpriest hurls hellfire: a roaring whoosh of flame with a low growl under it."""
    m = Mix(0.35)
    n = n_of(0.3)
    t = taxis(n)
    roar = biquad(noise(rng, n), "bp", glide(600, 1800 + 100 * v, 0.1, n), q=1.2)
    m.add(roar * np.clip(t / 0.03, 0, 1) * np.exp(-t / 0.1) * 1.6, 0.0, 0.7)
    growl = drive(fm(glide(90 + 6 * v, 60, 0.1, n), 0.5, 3.0, n, 0.1), 2.0)
    m.add(growl * np.clip(t / 0.02, 0, 1) * np.exp(-t / 0.09), 0.0, 0.4)
    crackle(rng, m, 6, 0.02, 0.2, 0.25)
    return m.buf


def hellbolt_hit(rng, v):
    """The hellfire bursts: a thump and a hiss of flame."""
    m = Mix(0.3)
    n = n_of(0.14)
    m.add(drive(osc(glide(150 + 10 * v, 55, 0.03, n), n) * env(n, 0.05, 0.0), 2.5), 0.0, 0.8)
    nf = n_of(0.22)
    tf = taxis(nf)
    m.add(biquad(noise(rng, nf), "bp", 1400, q=0.8) * np.clip(tf / 0.005, 0, 1) * np.exp(-tf / 0.07), 0.0, 0.6)
    crackle(rng, m, 5, 0.03, 0.15, 0.2)
    return m.buf


def offering_charge(rng, v):
    """A Hellpriest raises the knife: a low chanting drone swelling, a heartbeat under it."""
    m = Mix(0.8)
    n = n_of(0.75)
    t = taxis(n)
    drone = sum(fm(f, 2.0, 1.0, n, 0.5) for f in (110.0, 110.0 * 1.5 * (1.0 + 0.003 * v), 220.0 * 1.19))
    m.add(biquad(drone, "lp", 900) * np.clip(t / 0.5, 0, 1) * 0.4, 0.0, 0.6)
    for k in range(2):
        nb = n_of(0.12)
        m.add(drive(osc(glide(70, 45, 0.03, nb), nb) * env(nb, 0.05, 0.0), 2.0), 0.15 + 0.3 * k, 0.8)
    return reverb(m.buf, rng, 0.6, 0.25, bright=2500)


def offering(rng, v):
    """The Blood Offering: a wet, meaty slash, then a roaring surge of red power: a swell of
    distorted low noise rising in pitch, and a war-cry of a growl."""
    m = Mix(0.8)
    ns = n_of(0.08)
    m.add(drive(biquad(noise(rng, ns), "bp", 1100, q=1.5) * env(ns, 0.03, 0.0) * 3.0, 2.5), 0.0, 0.7)
    n = n_of(0.65)
    t = taxis(n)
    surge = biquad(noise(rng, n), "bp", glide(200, 900 + 50 * v, 0.25, n), q=1.0)
    m.add(drive(surge * np.clip(t / 0.15, 0, 1) * np.exp(-np.maximum(t - 0.2, 0) / 0.15) * 2.0, 3.0), 0.05, 0.6)
    growl = drive(fm(glide(70, 110, 0.2, n), 0.5, 4.0, n, 0.3), 2.5)
    m.add(growl * np.clip(t / 0.08, 0, 1) * np.exp(-np.maximum(t - 0.25, 0) / 0.15), 0.05, 0.45)
    return reverb(m.buf, rng, 0.7, 0.25, bright=3000)


def pit_summon(rng, v):
    """A building is summoned: a Drudge's yelp cut short, a deep boom from the pit and the
    rumble and crackle of the rift opening."""
    m = Mix(1.2)
    ny = n_of(0.12)
    ty = taxis(ny)
    m.add(fm(glide(900, 1300, 0.03, ny), 1.0, 2.0, ny, 0.05) * np.clip(ty / 0.005, 0, 1) * np.exp(-ty / 0.05), 0.0, 0.25)
    nb = n_of(0.6)
    m.add(drive(osc(glide(80, 35, 0.15, nb), nb) * env(nb, 0.25, 0.0), 3.0), 0.1, 0.9)
    nr = n_of(1.0)
    tr = taxis(nr)
    m.add(biquad(noise(rng, nr), "lp", 220 + 30 * v) * np.clip(tr / 0.1, 0, 1) * np.exp(-tr / 0.35) * 2.5, 0.1, 0.6)
    crackle(rng, m, 14, 0.15, 0.8, 0.25)
    return reverb(m.buf, rng, 0.8, 0.2, bright=2500)


SOUNDS = {
    # name: (generator, variants, max length in seconds)
    "bow": (bow, 6, 0.3),
    "arrow_hit": (arrow_hit, 6, 0.25),
    "sword": (sword, 8, 0.5),
    "pick": (pick, 6, 0.28),
    "clank": (clank, 4, 0.25),
    "heal": (heal, 3, 1.1),
    "death": (death, 4, 0.7),
    "collapse": (collapse, 2, 2.2),
    "horn": (horn, 2, None),
    "arcane_bolt": (arcane_bolt, 6, 0.38),
    "arcane_hit": (arcane_hit, 6, 0.3),
    "starfall_charge": (starfall_charge, 2, 0.85),
    "starfall": (starfall, 3, 1.3),
    "fire_spit": (fire_spit, 6, 0.32),
    "fire_hit": (fire_hit, 6, 0.38),
    "screech": (screech, 4, 0.6),
    "blink": (blink, 3, 0.55),
    "baloth_smash": (baloth_smash, 5, 0.4),
    "rite_summon": (rite_summon, 2, 1.6),
    "squelch": (squelch, 5, 0.2),
    "wolf_bite": (wolf_bite, 6, 0.25),
    "spear": (spear, 6, 0.22),
    "trample": (trample, 3, 0.6),
    "trample_hit": (trample_hit, 5, 0.22),
    "thorn_throw": (thorn_throw, 5, 0.25),
    "thorn_hit": (thorn_hit, 5, 0.2),
    "fae_bolt": (fae_bolt, 5, 0.22),
    "fae_hit": (fae_hit, 5, 0.2),
    "wisp_burst": (wisp_burst, 4, 0.3),
    "treant_smash": (treant_smash, 5, 0.4),
    "entangle": (entangle, 3, 0.6),
    "root": (root, 2, 0.5),
    "call": (call, 2, None),
    "seed": (seed, 3, 0.5),
    # The Abyssal Horde
    "cackle": (cackle, 2, None),
    "gnaw": (gnaw, 6, 0.15),
    "brood_spit": (brood_spit, 4, 0.28),
    "brood_hit": (brood_hit, 4, 0.24),
    "hellbolt": (hellbolt, 5, 0.32),
    "wildfire_throw": (wildfire_throw, 5, 0.22),
    "wildfire_hit": (wildfire_hit, 5, 0.18),
    "wildfire_flare": (wildfire_flare, 3, 0.5),
    "wildfire_burst": (wildfire_burst, 3, 0.6),
    "hellbolt_hit": (hellbolt_hit, 5, 0.28),
    "offering_charge": (offering_charge, 2, 0.8),
    "offering": (offering, 3, 0.8),
    "pit_summon": (pit_summon, 2, 1.2),
    "soul_claw": (soul_claw, 6, 0.2),
    "soul_sip": (soul_sip, 4, 0.45),
    "engine_launch": (engine_launch, 3, 0.9),
    "engine_fall": (engine_fall, 3, 0.75),
    "engine_impact": (engine_impact, 4, 1.3),
    "engine_setup": (engine_setup, 3, 1.1),
    "engine_pack": (engine_pack, 3, 0.95),
}


def save(path, x):
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def main():
    os.makedirs(OUT, exist_ok=True)
    only = sys.argv[1:]  # names to make (default: all)
    for name, (gen, count, max_len) in SOUNDS.items():
        if only and name not in only:
            continue
        for v in range(count):
            rng = np.random.default_rng(1000 * v + sum(map(ord, name)))  # fixed seeds: same sounds every run
            x = finish(gen(rng, v), max_len)
            rms = math.sqrt(float(np.mean(x ** 2)))
            path = os.path.join(OUT, f"{name}_{v + 1}.wav")
            save(path, x)
            print(f"{name}_{v + 1}: {len(x) / SR:.2f} s  rms {20 * math.log10(rms):.1f} dBFS")


if __name__ == "__main__":
    main()
