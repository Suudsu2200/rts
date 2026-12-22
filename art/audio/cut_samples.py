"""Cuts the source recordings used by make_sfx.py out of downloaded sound libraries.

Only needed to re-cut the samples; the cuts are committed in art/audio/samples/. Download and
unpack "Medieval sound effects - Weapon impacts" (CC0, Still North Media, via OpenGameArt:
https://opengameart.org/content/medieval-sound-effects-weapon-impacts), then run:
    python art/audio/cut_samples.py <folder with the unpacked .wav files>
"""
import os
import sys
import wave

import numpy as np

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))

# (output name, source file, hit time in seconds, length kept)
CUTS = [
    ("sword_clash_1", "Sabre Katana Blade on Blade", 12.29, 0.5),
    ("sword_clash_2", "Norse Sword Katana Blade on Blade", 13.86, 0.5),
    ("sword_clash_3", "Sabre Norse Sword Blade on Blade", 12.46, 0.5),
    ("sword_clash_4", "Spear Norse Sword Blade on Blade", 5.40, 0.5),
    ("sword_clash_5", "Seax Norse Sword Blade on Blade", 1.88, 0.5),
    ("sword_clash_6", "Axe Norse Sword Blade on Blade", 4.06, 0.5),
    ("sword_clash_7", "Axe Norse Sword Blade on Blade", 2.10, 0.5),
    ("sword_clash_8", "Sabre Katana Blade on Blade", 0.46, 0.5),
]


def load(path):
    with wave.open(path) as w:
        ch, sw, sr = w.getnchannels(), w.getsampwidth(), w.getframerate()
        b = w.readframes(w.getnframes())
    if sw == 3:
        a = np.frombuffer(b, np.uint8).reshape(-1, 3).astype(np.int32)
        x = a[:, 0] | (a[:, 1] << 8) | (a[:, 2] << 16)
        x = np.where(x >= 1 << 23, x - (1 << 24), x) / float(1 << 23)
    else:
        x = np.frombuffer(b, "<i2") / 32768.0
    return x.reshape(-1, ch).mean(1), sr


def main(src):
    for name, f, t, length in CUTS:
        x, sr = load(os.path.join(src, f + ".wav"))
        seg = x[int((t - 0.006) * sr):int((t + length) * sr)]
        n = int(len(seg) * SR / sr)
        y = np.fft.irfft(np.fft.rfft(seg)[:n // 2 + 1], n) * n / len(seg)  # band-limited resample
        y -= np.mean(y)
        k = int(0.15 * SR)
        y[-k:] *= np.linspace(1, 0, k) ** 2
        y = y / np.max(np.abs(y)) * 0.95
        with wave.open(os.path.join(HERE, "samples", name + ".wav"), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((y * 32767).astype("<i2").tobytes())
        print(name, "<-", f, t)


if __name__ == "__main__":
    main(sys.argv[1])
