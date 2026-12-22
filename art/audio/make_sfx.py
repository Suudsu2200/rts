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
    for name, (gen, count, max_len) in SOUNDS.items():
        for v in range(count):
            rng = np.random.default_rng(1000 * v + sum(map(ord, name)))  # fixed seeds: same sounds every run
            x = finish(gen(rng, v), max_len)
            rms = math.sqrt(float(np.mean(x ** 2)))
            path = os.path.join(OUT, f"{name}_{v + 1}.wav")
            save(path, x)
            print(f"{name}_{v + 1}: {len(x) / SR:.2f} s  rms {20 * math.log10(rms):.1f} dBFS")


if __name__ == "__main__":
    main()
