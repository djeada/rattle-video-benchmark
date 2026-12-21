#!/usr/bin/env python3
"""Generate a slow, soft ambient background track (royalty-free: synthesised here).

Warm detuned pad chords (maj7 / m7 / maj9 voicings), a few sparse bell notes from a
pentatonic scale, soft low-pass and a long reverb. No drums, no melody to compete
with speech.

  python ambient.py OUT.wav SECONDS [--seed N] [--transpose SEMITONES]

Needs only numpy. Peak-normalised to 0.5; set the final level in the mix.
"""
import argparse
import wave

import numpy as np

SR = 44100


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def env(n, attack, release):
    """Raised-cosine attack and release over n samples."""
    e = np.ones(n)
    a, r = min(int(attack * SR), n // 2), min(int(release * SR), n // 2)
    e[:a] = 0.5 - 0.5 * np.cos(np.pi * np.arange(a) / max(a, 1))
    e[n - r:] = 0.5 + 0.5 * np.cos(np.pi * np.arange(r) / max(r, 1))
    return e


def pad_note(freq, dur, rng):
    """One pad voice: three detuned oscillators (left, centre, right) with soft partials."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros((2, n))
    for cents, pan in ((-7, 0.2), (0, 0.5), (7, 0.8)):
        f = freq * 2 ** (cents / 1200)
        ph = rng.uniform(0, 2 * np.pi, 3)
        v = (np.sin(2 * np.pi * f * t + ph[0])
             + 0.30 * np.sin(2 * np.pi * 2 * f * t + ph[1])
             + 0.10 * np.sin(2 * np.pi * 3 * f * t + ph[2]))
        v *= 1 + 0.12 * np.sin(2 * np.pi * rng.uniform(0.10, 0.22) * t + rng.uniform(0, 6.3))
        out[0] += v * (1 - pan)
        out[1] += v * pan
    return out * env(n, 2.6, 3.4) / 3


def bell(freq, rng):
    n = int(4.0 * SR)
    t = np.arange(n) / SR
    v = (np.sin(2 * np.pi * freq * t)
         + 0.20 * np.sin(2 * np.pi * 2 * freq * t)
         + 0.05 * np.sin(2 * np.pi * 2.76 * freq * t))
    v *= np.exp(-t * 1.6) * (1 - np.exp(-t * 400))
    pan = rng.uniform(0.25, 0.75)
    return np.stack([v * (1 - pan), v * pan])


def lowpass(x, fc):
    """Smooth frequency-domain low-pass, one channel."""
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(spec / (1 + (f / fc) ** 4), len(x))


def highpass(x, fc):
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(spec * (f / fc) ** 2 / (1 + (f / fc) ** 2), len(x))


def reverb(x, rng, rt60=3.2):
    n = int(rt60 * 1.2 * SR)
    t = np.arange(n) / SR
    out = np.zeros_like(x)
    for ch in range(2):
        ir = rng.standard_normal(n) * np.exp(-t * 6.9 / rt60)
        ir = lowpass(ir, 2500)
        ir /= np.sqrt(np.sum(ir ** 2))
        size = 1 << int(np.ceil(np.log2(x.shape[1] + n)))
        wet = np.fft.irfft(np.fft.rfft(x[ch], size) * np.fft.rfft(ir, size), size)[: x.shape[1]]
        out[ch] = wet
    return out


# Chord voicings as MIDI notes (low, warm register), key of C; transposed later.
PROGRESSION = [
    [48, 55, 59, 64],   # Cmaj7
    [45, 52, 55, 60],   # Am7
    [41, 48, 57, 64],   # Fmaj7 (add 9 feel from the E)
    [43, 50, 59, 64],   # G6
]
PENTATONIC = [0, 2, 4, 7, 9]  # C major pentatonic degrees


def generate(seconds, seed=0, transpose=0):
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    mix = np.zeros((2, n + 12 * SR))
    step = 7.5  # seconds between chord starts; each lasts ~11 s, so they overlap
    k, start = 0, 0.0
    while start < seconds + 1:
        for note in PROGRESSION[(k + seed) % len(PROGRESSION)]:
            v = pad_note(hz(note + transpose), 11.0, rng)
            i = int(start * SR)
            mix[:, i:i + v.shape[1]] += v
        # soft low root, one octave under the chord
        root = PROGRESSION[(k + seed) % len(PROGRESSION)][0] - 12
        v = pad_note(hz(root + transpose), 11.0, rng)[:, :] * 0.8
        i = int(start * SR)
        mix[:, i:i + v.shape[1]] += v
        k, start = k + 1, start + step

    # sparse bell notes
    t = 4.0 + rng.uniform(0, 2)
    while t < seconds - 3:
        degree = rng.choice(PENTATONIC) + 12 * rng.integers(6, 8)  # octaves 5-6
        b = bell(hz(degree + transpose), rng) * 0.22
        i = int(t * SR)
        mix[:, i:i + b.shape[1]] += b[:, : mix.shape[1] - i]
        t += rng.uniform(3.5, 7.0)

    mix = mix[:, :n]
    for ch in range(2):
        mix[ch] = highpass(lowpass(mix[ch], 1800), 70)
    wet = reverb(mix, rng)
    out = 0.65 * mix + 0.55 * wet

    # fade in/out
    fi, fo = int(2.0 * SR), int(3.5 * SR)
    out[:, :fi] *= (0.5 - 0.5 * np.cos(np.pi * np.arange(fi) / fi))
    out[:, -fo:] *= (0.5 + 0.5 * np.cos(np.pi * np.arange(fo) / fo))
    out *= 0.5 / np.max(np.abs(out))
    return out


def write_wav(path, x):
    pcm = (np.clip(x.T, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("seconds", type=float)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--transpose", type=int, default=0)
    a = ap.parse_args()
    write_wav(a.out, generate(a.seconds, a.seed, a.transpose))
    print(f"wrote {a.out} ({a.seconds:.0f}s, seed {a.seed}, transpose {a.transpose:+d})")
