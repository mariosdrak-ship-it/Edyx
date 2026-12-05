#!/usr/bin/env python3
"""Builds assets/audio/music.wav and assets/audio/sfx.wav from the Epidemic Sound files in assets/sfx.
Mixed to match the client's reference: a calm sustained pad and near-inaudible effects.
Run from the project root: python3 tools/build_audio.py"""
import subprocess, wave, os
import numpy as np

SR = 48000
DUR = 27.4
N = int(SR * DUR)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SFX = os.path.join(ROOT, "assets", "sfx")
OUT = os.path.join(ROOT, "assets", "audio")
os.makedirs(OUT, exist_ok=True)
FRAME = 1 / 30


def load(name):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(SFX, name + ".mp3"), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()


def db(x): return 10 ** (x / 20)


def fade(a, fin=0.0, fout=0.0):
    a = a.copy()
    if fin > 0:
        k = min(len(a), int(fin * SR)); a[:k] *= np.linspace(0, 1, k)[:, None]
    if fout > 0:
        k = min(len(a), int(fout * SR)); a[-k:] *= np.linspace(1, 0, k)[:, None]
    return a


def place(buf, a, start_s):
    s = int(round(start_s * SR))
    if s < 0: a = a[-s:]; s = 0
    e = min(len(buf), s + len(a))
    if e > s: buf[s:e] += a[: e - s]


def peak_at(a):
    return int(np.argmax(np.abs(a).max(axis=1)))


def write(path, buf):
    pcm = (np.clip(buf, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())


S = {n: load(n) for n in ["whoosh-soft", "whoosh-medium", "boom", "logo-chord", "pad-wondering", "pad-sunny"]}


def hit(buf, a, t, gain_db, align="peak"):
    """Place `a` so its loudest point lands one frame after the picture at time t."""
    a = a * db(gain_db)
    start = (t + FRAME) - (peak_at(a) / SR if align == "peak" else 0)
    place(buf, a, start)


# ---------------- Sound effects ----------------
# Matched to the reference: almost inaudible. A soft airy whoosh on the big scene changes,
# one low swell on the black scene and a quiet chord on the logo. No pops, chimes, ticks or clicks.
sfx = np.zeros((N, 2), dtype=np.float32)
for t, s, g in [(1.0, "whoosh-soft", -19), (4.5, "whoosh-soft", -20), (7.4, "whoosh-medium", -11),
                (11.6, "whoosh-soft", -19), (14.4, "whoosh-soft", -20), (19.4, "whoosh-medium", -13),
                (22.6, "whoosh-soft", -19)]:
    hit(sfx, S[s], t - 0.06, g)
boom = fade(S["boom"], 0.0, 1.2)
hit(sfx, boom, 6.0, -11)                      # deep, soft hit under the black scene
hit(sfx, S["logo-chord"], 22.6 + 0.12, -11)   # gentle logo chord
write(os.path.join(OUT, "sfx.wav"), sfx)

# ---------------- Music bed ----------------
# One calm, sustained pad all the way through, like the reference: no beat, no sequence.
music = np.zeros((N, 2), dtype=np.float32)
pad1 = S["pad-wondering"][int(20 * SR): int(20 * SR) + int(7.6 * SR)]
pad1 = fade(pad1, 0.4, 1.4)
pad1[int(5.9 * SR):] *= 0.35                  # sinks under the black scene
place(music, pad1, 0.0)
pad2 = S["pad-sunny"][int(30 * SR): int(30 * SR) + int(20.2 * SR)]
place(music, fade(pad2, 0.9, 2.0), 7.2)
music *= 0.42 / max(1e-6, np.abs(music).max())
write(os.path.join(OUT, "music.wav"), music)
print("built", OUT)
