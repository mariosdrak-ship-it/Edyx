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


NAMES = ["whoosh-soft", "whoosh-medium", "logo-chord", "pad-wondering", "pad-sunny", "tick-light", "pop-bubbly",
         "swish-air", "swish-bright", "glitch-burst", "glitch-interference", "thump", "shimmer"]
S = {n: load(n) for n in NAMES}
for n in NAMES:  # every effect normalised to peak 1.0, so the gains below are absolute peak levels in dBFS
    if not n.startswith("pad"):
        S[n] = S[n] / max(1e-6, np.abs(S[n]).max())


def hit(buf, a, t, gain_db, align="peak"):
    """Place `a` so its loudest point lands one frame after the picture at time t."""
    a = a * db(gain_db)
    start = (t + FRAME) - (peak_at(a) / SR if align == "peak" else 0)
    place(buf, a, start)


# ---------------- Sound effects ----------------
# Modelled on the client's reference: light, airy and close. A soft tick under each word that pops in,
# light swishes as cards and devices move, a short digital glitch on the black scene, small bubbly pops
# for cards and pins, a soft low thump when the phone arrives, and a shimmer on the logo and end card.
# Effects sit around -20 to -26 dBFS peak, under the pad, as in the reference.
sfx = np.zeros((N, 2), dtype=np.float32)
tick = fade(S["tick-light"], 0.0, 0.25)
EV = [
    # 0-1 s intro: one tick per word
    (0.00, "tick-light", -24), (0.16, "tick-light", -26), (0.31, "tick-light", -26), (0.46, "tick-light", -25),
    # 1-3 s phone: swish in, Insights box pops, swish out
    (0.96, "swish-air", -22), (1.35, "pop-bubbly", -23), (1.9, "tick-light", -26), (2.94, "swish-air", -23),
    # 3-4.5 s glossy icon pops, the blue line swishes away, cards scatter in
    (3.02, "pop-bubbly", -23), (3.30, "swish-air", -23), (3.72, "swish-bright", -22), (3.85, "swish-air", -27), (4.40, "swish-air", -25),
    # 4.5-6 s words tick in, punch-in to the huge close-up, "κολλάει" jams with a tiny glitch
    (4.52, "tick-light", -25), (4.60, "tick-light", -26), (4.68, "tick-light", -26), (4.76, "tick-light", -26),
    (4.84, "tick-light", -25), (5.00, "swish-bright", -21), (5.32, "glitch-burst", -27), (5.80, "swish-air", -25),
    # 6-7.4 s hard cut to black: low thump + digital glitch cluster
    (6.00, "thump", -16), (6.00, "glitch-interference", -22), (6.45, "glitch-burst", -25), (6.90, "glitch-burst", -27),
    # 7.4-11.6 s map: icon pops with a ping, zoom through it, huge word lands, pins pop, pull-back, card
    (7.42, "pop-bubbly", -22), (7.60, "tick-light", -24), (7.85, "swish-bright", -20), (7.98, "thump", -22),
    (8.76, "swish-air", -23), (8.90, "pop-bubbly", -24), (9.68, "pop-bubbly", -26), (9.78, "pop-bubbly", -26), (9.95, "swish-air", -24),
    (10.48, "pop-bubbly", -26), (10.64, "pop-bubbly", -27), (10.80, "pop-bubbly", -27), (10.96, "pop-bubbly", -27),
    (10.70, "swish-bright", -24),
    # 11.6-14.4 s words tick, phone rises with a soft thump, icons pop round it, pop away, phone spins off
    (11.65, "tick-light", -25), (11.77, "tick-light", -26), (11.89, "tick-light", -26),
    (12.34, "swish-air", -22), (12.52, "thump", -19),
    (12.65, "pop-bubbly", -24), (12.70, "pop-bubbly", -26), (12.75, "pop-bubbly", -25), (12.68, "pop-bubbly", -27),
    (13.72, "swish-air", -26), (13.93, "swish-bright", -21),
    # 14.4-19.4 s process cards: one bubbly pop each
    (14.85, "pop-bubbly", -22), (15.45, "pop-bubbly", -22), (16.05, "pop-bubbly", -22),
    (16.70, "pop-bubbly", -22), (17.30, "pop-bubbly", -22), (17.95, "pop-bubbly", -22),
    # 19.4-22.6 s dashboard: tooltip pop, swish into "Τώρα…"
    (20.58, "pop-bubbly", -23), (21.70, "swish-air", -23),
    # 22.6 s logo shimmer, 25.2 s end card airy hit
    (22.62, "shimmer", -22), (25.18, "swish-bright", -20), (25.22, "shimmer", -21), (25.20, "thump", -22),
]
for t, n, g in EV:
    a = tick if n == "tick-light" else S[n]
    if n == "glitch-interference": a = fade(a[: int(0.9 * SR)], 0.0, 0.3)
    if n == "shimmer": a = fade(a, 0.0, 1.5)
    if n == "thump": a = fade(a, 0.0, 1.4)
    hit(sfx, a, t, g, align="start" if n in ("shimmer", "glitch-interference") else "peak")
# big scene changes keep their soft whooshes
for t, s, g in [(7.4, "whoosh-medium", -20), (11.6, "whoosh-soft", -24), (14.4, "whoosh-soft", -24),
                (19.4, "whoosh-medium", -22), (22.6, "whoosh-soft", -24)]:
    hit(sfx, S[s], t - 0.06, g)
hit(sfx, S["logo-chord"], 22.6 + 0.12, -16)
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
