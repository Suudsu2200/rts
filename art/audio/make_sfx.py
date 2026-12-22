"""Synthesizes the game's sound effects into assets/sfx/<name>_<variant>.wav (44.1 kHz mono).

Everything is built from oscillators, filtered noise, saturation and a convolution reverb, so the
sounds are original and can be re-tuned by editing the numbers here. Each sound has a few variants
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


def finish(x, tail_fade=0.05):
    """Removes DC rumble, trims trailing silence, fades the end and normalizes."""
    x = biquad(x, "hp", 28.0)
    peak = np.max(np.abs(x))
    loud = np.nonzero(np.abs(x) > peak * 0.001)[0]
    x = x[:loud[-1] + 1] if len(loud) else x
    k = min(n_of(tail_fade), len(x))
    x[-k:] *= np.linspace(1, 0, k)
    return x / np.max(np.abs(x)) * 0.89


# --- The sounds ----------------------------------------------------------------------------

def bow(rng, v):
    """Archer looses: the bowstring's twang and slap, the limbs' thock, the arrow's whoosh."""
    m = Mix(0.5)
    n = n_of(0.35)
    t = taxis(n)
    f0 = (116.0, 104.0, 128.0)[v]
    phase = 2 * np.pi * np.cumsum(f0 * (1 + 0.2 * np.exp(-t / 0.012))) / SR  # pitch drops as it settles
    twang = sum(np.sin(k * phase) * np.exp(-t / (0.17 / k ** 0.6)) / k for k in range(1, 10))
    m.add(twang * np.clip(t / 0.002, 0, 1), 0.0, 0.75)
    nc = n_of(0.01)
    m.add(biquad(noise(rng, nc) * env(nc, 0.0015), "hp", 2500), 0.0, 0.8)    # string slap
    nt = n_of(0.08)
    m.add(osc(glide(280, 170, 0.01, nt), nt) * env(nt, 0.022), 0.0, 0.45)    # limb thock
    nw = n_of(0.25)
    tw = taxis(nw)
    whoosh = biquad(noise(rng, nw), "bp", 2800 * np.exp(-tw / 0.11) + 650, q=2.2)
    m.add(whoosh * np.clip(tw / 0.015, 0, 1) * np.exp(-tw / 0.07), 0.004, 0.9)
    return reverb(m.buf, rng, 0.45, 0.12)


def arrow_hit(rng, v):
    """The arrow lands: a meaty thunk, a woody knock, and sometimes the shaft quivering."""
    m = Mix(0.4)
    n = n_of(0.2)
    m.add(osc(glide(150, 68, 0.018, n), n) * env(n, 0.05, 0.0008), 0.0, 1.0)
    m.add(biquad(noise(rng, n), "lp", 1300) * env(n, 0.022), 0.0, 0.8)
    m.add(biquad(noise(rng, n), "bp", 650 + 140 * v, q=6) * env(n, 0.03), 0.0, 1.2)
    if v != 1:
        nq = n_of(0.3)
        tq = taxis(nq)
        quiver = osc(255 + 30 * v, nq) * (0.5 + 0.5 * np.sin(2 * np.pi * 36 * tq)) * env(nq, 0.09, 0.01)
        m.add(quiver, 0.006, 0.18)
    return reverb(m.buf, rng, 0.35, 0.10)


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


def sword(rng, v):
    """Swordsman's blow: a whoosh, then two steel blades slamming together. Each blade is a bank
    of resonant modes struck by the impact, a few bounces of chatter and a stick-slip scrape as
    the edges grind along each other; a driven, bit-crushed copy adds the raw grit."""
    m = Mix(1.3)
    nw = n_of(0.1)
    tw = taxis(nw)
    whoosh = biquad(noise(rng, nw), "bp", 500 + 1900 * (tw / 0.1) ** 1.5, q=1.8)
    m.add(whoosh * np.sin(np.pi * tw / 0.1) ** 2, 0.0, 0.55)
    hit = 0.055

    # What strikes the blades: the impact, chatter as they bounce, then the edges scraping.
    ne = n_of(0.3)
    e = np.zeros(ne)
    nb = n_of(0.0015)
    e[:nb] += noise(rng, nb) * env(nb, 0.0004, 0.0)
    e[0] += 1.0
    at = 0.0
    for amp in (0.55, 0.35, 0.2)[:2 + v % 2]:
        at += rng.uniform(0.004, 0.011)
        e[n_of(at)] += amp * rng.choice((-1, 1))
    scrape = (0.12, 0.05, 0.2)[v]
    t0 = at + 0.003
    while t0 < at + scrape:
        u = (t0 - at) / scrape
        rate = 2600 - 1900 * u                        # the slip rate slows as the blades bind
        e[n_of(t0)] += rng.uniform(0.05, 0.22) * math.sin(math.pi * min(u * 4, 1) / 2) * (1 - u)
        t0 += rng.exponential(1 / rate)
    ns = n_of(scrape)
    e[n_of(at):n_of(at) + ns] += noise(rng, ns) * 0.03 * np.linspace(1, 0, ns)

    n = n_of(1.1)
    ring = (_fftconv(e, blade(rng, n, (205.0, 240.0, 190.0)[v], (0.75, 0.6, 0.85)[v]))[:n]
            + 0.8 * _fftconv(e, blade(rng, n, (265.0, 220.0, 290.0)[v], 0.6))[:n])
    ring /= np.max(np.abs(ring))
    m.add(ring, hit, 0.75)

    # Grit: an overdriven, crushed copy that is loudest at the moment of impact.
    grit = biquad(crush(np.tanh(ring * 9.0), 10, 3), "hp", 1400)
    m.add(grit * env(n, 0.07, 0.0), hit, 0.32)
    nc = n_of(0.012)
    m.add(drive(biquad(noise(rng, nc), "hp", 2500) * env(nc, 0.0015, 0.0), 4.0), hit, 0.9)  # tick

    # Weight behind the blow: a short, punchy thud, not a boom.
    nt = n_of(0.15)
    m.add(drive(osc(glide(190, 75, 0.012, nt), nt) * env(nt, 0.045, 0.0005), 3.0), hit, 0.55)
    m.add(biquad(noise(rng, nt), "lp", 700) * env(nt, 0.018), hit, 0.45)

    x = drive(m.buf / np.max(np.abs(m.buf)) * 2.0, 1.0)  # glue: lifts the ring under the hit
    slap = biquad(x, "lp", 3500)                          # a hard wall nearby
    out = Mix(len(x) / SR + 0.12)
    out.add(x)
    out.add(slap, 0.085 + 0.01 * v, 0.14)
    return reverb(out.buf, rng, 0.7, 0.14, bright=5000)


def clank(rng, v):
    """A worker's tool striking: short, bright and boxy."""
    m = Mix(0.45)
    n = n_of(0.3)
    m.add(metal(rng, n, (880.0, 980.0, 1090.0)[v], (1, 2.6, 4.1, 6.3), (1, 0.6, 0.4, 0.25),
                (0.12, 0.08, 0.05, 0.03)), 0.0, 0.5)
    m.add(drive(osc(glide(160, 80, 0.02, n), n) * env(n, 0.04), 2.0), 0.0, 0.8)
    m.add(biquad(noise(rng, n), "hp", 2000) * env(n, 0.01), 0.0, 0.7)
    return reverb(m.buf, rng, 0.4, 0.1)


def heal(rng, v):
    """Cleric's blessing: a rising arpeggio of soft bells with sparkles and a breath of air."""
    m = Mix(2.6)
    chord = ((880.0, 1108.7, 1318.5, 1760.0), (659.3, 880.0, 1108.7, 1318.5))[v]
    n = n_of(1.6)
    t = taxis(n)
    for i, f in enumerate(chord):
        bell = (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.9)
                + 0.35 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.4)
                + 0.12 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t / 0.2))
        bell += 0.3 * np.sin(2 * np.pi * f * 1.003 * t) * np.exp(-t / 0.9)   # chorus
        m.add(bell * np.clip(t / 0.004, 0, 1), 0.05 * i, 0.45 * 0.85 ** i)
    for _ in range(14):
        ns = n_of(0.15)
        ping = osc(rng.uniform(3000, 6500), ns) * env(ns, 0.05, 0.002)
        m.add(ping, rng.uniform(0.05, 0.75), 0.07 * rng.uniform(0.4, 1.0))
    na = n_of(1.0)
    ta = taxis(na)
    air = biquad(noise(rng, na), "lp", 1800) * np.clip(ta / 0.25, 0, 1) * np.exp(-np.maximum(ta - 0.25, 0) / 0.3)
    m.add(air, 0.0, 0.12)
    return reverb(m.buf, rng, 2.0, 0.4, bright=6000)


def death(rng, v):
    """An armored soldier falls: knees, then body hitting the ground, armor clattering."""
    m = Mix(1.2)
    n = n_of(0.4)
    m.add(drive(osc(glide(95, 45, 0.04, n), n) * env(n, 0.14, 0.001), 2.0), 0.0, 1.0)
    m.add(biquad(noise(rng, n), "lp", 350) * env(n, 0.09), 0.0, 0.9)
    second = 0.17 + 0.04 * v
    m.add(drive(osc(glide(85, 42, 0.04, n), n) * env(n, 0.12), 2.0), second, 0.6)
    m.add(biquad(noise(rng, n), "lp", 300) * env(n, 0.08), second, 0.6)
    at = 0.02
    for k in range(7):  # armor plates clinking as they settle
        at += rng.exponential(0.045)
        nk = n_of(0.12)
        clink = metal(rng, nk, rng.uniform(1800, 4200), (1, 2.7, 5.2), (1, 0.5, 0.25), (0.06, 0.04, 0.02))
        m.add(clink, at, 0.28 * 0.8 ** k)
    for _ in range(30):  # mail rattle
        ng = n_of(0.01)
        m.add(biquad(noise(rng, ng), "hp", 4000) * env(ng, 0.003), rng.uniform(0.0, 0.32), 0.12)
    return reverb(m.buf, rng, 0.9, 0.15)


def collapse(rng, v):
    """A building comes down: a crack, a deep boom, rumbling timbers and stone, debris raining
    down, and the whole thing echoing back off the hills."""
    m = Mix(3.4)
    nc = n_of(0.03)
    m.add(drive(biquad(noise(rng, nc), "hp", 900) * env(nc, 0.005), 3.0), 0.0, 0.9)    # crack
    nb = n_of(1.5)
    boom = osc(glide(72, 29, 0.15, nb), nb) * env(nb, 0.7, 0.003)
    m.add(drive(boom, 2.5), 0.0, 1.0)
    m.add(biquad(noise(rng, nb), "lp", 180) * env(nb, 0.55, 0.003), 0.0, 1.2)
    nr = n_of(2.6)
    tr = taxis(nr)
    wobble = np.abs(biquad(rng.standard_normal(nr), "lp", 7)) * 25 + 0.4
    rumble = biquad(noise(rng, nr), "lp", 320) * wobble * np.clip(tr / 0.05, 0, 1) * np.exp(-tr / 0.9)
    m.add(rumble, 0.03, 0.9)
    for _ in range(9):  # timbers snapping
        nk = n_of(0.08)
        crk = biquad(noise(rng, nk), "bp", rng.uniform(700, 2600), q=3) * env(nk, rng.uniform(0.012, 0.03))
        m.add(crk, rng.uniform(0.05, 1.1), 0.5 * rng.uniform(0.5, 1.0))
    for _ in range(6):  # stone chunks landing
        nk = n_of(0.2)
        m.add(osc(glide(170, 80, 0.02, nk), nk) * env(nk, 0.05), rng.uniform(0.2, 1.3), 0.35)
    for _ in range(45):  # debris patter, thinning out
        u = rng.uniform() ** 1.6
        at = 0.35 + 1.7 * u
        nk = n_of(0.03)
        tick = biquad(noise(rng, nk), "bp", rng.uniform(1200, 5000), q=4) * env(nk, 0.008)
        m.add(tick, at, 0.25 * (1 - u * 0.85))
    dry = m.buf.copy()
    echo = biquad(dry, "lp", 1100)                                              # off the hills
    m.add(echo, 0.28 + 0.05 * v, 0.28)
    m.add(echo, 0.62 + 0.08 * v, 0.1)
    return reverb(m.buf, rng, 2.6, 0.3, bright=1800)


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
    # name: (generator, variants)
    "bow": (bow, 3),
    "arrow_hit": (arrow_hit, 3),
    "sword": (sword, 3),
    "clank": (clank, 3),
    "heal": (heal, 2),
    "death": (death, 3),
    "collapse": (collapse, 2),
    "horn": (horn, 2),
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
    for name, (gen, count) in SOUNDS.items():
        for v in range(count):
            rng = np.random.default_rng(1000 * v + sum(map(ord, name)))  # fixed seeds: same sounds every run
            x = finish(gen(rng, v))
            rms = math.sqrt(float(np.mean(x ** 2)))
            path = os.path.join(OUT, f"{name}_{v + 1}.wav")
            save(path, x)
            print(f"{name}_{v + 1}: {len(x) / SR:.2f} s  rms {20 * math.log10(rms):.1f} dBFS")


if __name__ == "__main__":
    main()
