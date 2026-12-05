#!/usr/bin/env python3
"""Builds assets/audio/music.wav and assets/audio/sfx.wav from the Epidemic Sound files in assets/sfx.
Sparse on purpose: one soft whoosh per scene change, a few gentle pops, one riser + boom,
two chimes and the logo chord. No clicks on words, no ticking counters.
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


S = {n: load(n) for n in ["whoosh-soft", "whoosh-crisp", "whoosh-medium", "pop-glass", "pop-bubble", "riser", "boom",
                          "chime-confirm", "logo-chord", "pad-wondering", "synth-seq", "pad-sunny"]}
# Single pops carved out of the multi-pop files.
POP_A = fade(S["pop-glass"][int(0.55 * SR): int(0.66 * SR)], 0.005, 0.03)
POP_B = fade(S["pop-bubble"][0: int(0.5 * SR)], 0.0, 0.15)


def hit(buf, a, t, gain_db, align="peak"):
    """Place `a` so its loudest point lands one frame after the picture at time t."""
    a = a * db(gain_db)
    start = (t + FRAME) - (peak_at(a) / SR if align == "peak" else 0)
    place(buf, a, start)


# ---------------- Sound effects ----------------
sfx = np.zeros((N, 2), dtype=np.float32)
# Scene changes (zoom-throughs): one soft whoosh each, rotating three takes.
for t, s, g in [(1.0, "whoosh-soft", -9), (3.0, "whoosh-crisp", -12), (4.5, "whoosh-soft", -10),
                (7.4, "whoosh-medium", -2), (11.6, "whoosh-crisp", -11), (14.4, "whoosh-soft", -9),
                (19.4, "whoosh-medium", -3), (22.6, "whoosh-soft", -10)]:
    hit(sfx, S[s], t - 0.06, g)
# Map camera pulling back to all of Greece.
hit(sfx, S["whoosh-medium"], 7.4 + 2.6, -8)
# Gentle pops on a few key moments only.
hit(sfx, POP_A, 1.0 + 1.6, -10)            # insights lands on "12"
hit(sfx, POP_B, 3.0 + 0.1, -9)             # cards scatter
hit(sfx, POP_A, 7.4 + 0.3, -7)             # Heraklion pin
hit(sfx, POP_A, 7.4 + 1.83, -11)           # Crete pins
hit(sfx, POP_A, 7.4 + 3.05, -10)           # Greece pins
hit(sfx, POP_B, 7.4 + 3.2, -8)             # "Έχεις επιχείρηση;" card
hit(sfx, POP_B, 11.6 + 0.6, -9)            # icons spring out
for t in [0.45, 1.05, 1.65, 2.3, 2.9]:     # process cards 01–05
    hit(sfx, POP_A, 14.4 + t + 0.08, -13)
hit(sfx, S["chime-confirm"], 14.4 + 3.6, 0)   # 06 result card
hit(sfx, S["chime-confirm"], 19.4 + 1.24, -4) # dashboard tooltip
# Riser into the black scene, then the boom on the cut.
riser = fade(S["riser"], 1.2, 0.0)
riser = riser[: peak_at(riser) + int(0.05 * SR)]
riser = fade(riser, 0.0, 0.05)
hit(sfx, riser, 6.0, -10)
hit(sfx, S["boom"], 6.0, -1)
# Logo chord on the mark, boom under the end card.
hit(sfx, S["logo-chord"], 22.6 + 0.12, -3)
hit(sfx, S["boom"], 25.2, -6)
sfx *= db(2)
write(os.path.join(OUT, "sfx.wav"), sfx)

# ---------------- Music bed ----------------
music = np.zeros((N, 2), dtype=np.float32)
# Problem (0–6 s): a mellow, unresolved pad.
pad1 = S["pad-wondering"][int(20 * SR): int(20 * SR) + int(6.3 * SR)]
place(music, fade(pad1, 0.25, 0.5) * db(-2), 0.0)
# Black scene (6–7.4 s): only the boom. Solution (7.4–25.2 s): soft synth sequence over a warm pad.
seq = S["synth-seq"][int(16 * SR): int(16 * SR) + int(17.9 * SR)]
place(music, fade(seq, 0.08, 0.35) * db(0), 7.4)
pad2 = S["pad-sunny"][int(30 * SR): int(30 * SR) + int(20.0 * SR)]
place(music, fade(pad2, 0.6, 1.8) * db(-5), 7.4)
music *= 0.39 / max(1e-6, np.abs(music).max())
write(os.path.join(OUT, "music.wav"), music)
print("built", OUT)
