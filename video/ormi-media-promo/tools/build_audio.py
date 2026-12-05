#!/usr/bin/env python3
"""Builds assets/audio/music.wav (ambient pad + light pulse) and assets/audio/sfx.wav
(every sound effect placed from the cue list below, peak aligned one frame after its picture).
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


CACHE = {}


def clip(name):
    if name not in CACHE:
        a = load(name)
        env = np.abs(a).max(axis=1)
        CACHE[name] = (a, int(np.argmax(env)))
    return CACHE[name]


def write(path, buf):
    buf = np.clip(buf, -1, 1)
    pcm = (buf * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())


# ---------------- Sound effects ----------------
cues = []  # (sound, time the picture happens, gain dB, align: "peak" | "start" | "end")
def cue(s, t, db=0.0, align="peak"):
    cues.append((s, t, db, align))

# 1 · words pop
for i in range(4): cue("click-soft", (0.0 if i == 0 else 0.16 + (i - 1) * 0.15), -4)
# transitions (zoom-throughs)
for t, s in [(0.78, "whoosh"), (2.78, "whoosh-short"), (4.28, "whoosh"), (11.4, "whoosh-short"), (14.2, "whoosh"), (19.2, "whoosh-short"), (22.4, "whoosh")]:
    cue(s, t, -3)
cue("whoosh-cinematic", 7.45, -4)          # into the map
cue("whoosh-short", 8.3, -8); cue("whoosh-short", 9.65, -7)  # map zoom-outs
# 2 · phone
cue("whoosh-short", 1.08, -8)
for i in range(5): cue("click-soft", 1.57 + i * 0.12, -6)
for n in range(1, 13):                      # ticking count to 12
    p = 1 - (1 - n / 12) ** 0.5
    cue("key-press", 1.5 + p * 1.1, -10, "start")
# 3 · cards
for i in range(5): cue("pop", 3.08 + i * 0.09, -5)
# 4 · stuck words, riser into the black, bass hit on it
for i in range(5): cue("click-soft", 4.6 + i * 0.13, -4)
cue("riser", 6.0, -6, "end")
cue("impact-bass-1", 6.0 + FRAME, 0)
# 6 · map pins + card
for t in [0.25, 1.78, 1.9, 3.0, 3.09, 3.18, 3.27, 3.36, 3.45, 3.54]: cue("pop", 7.4 + t + 0.05, -6)
cue("pop", 7.4 + 3.5, -3)
# 7 · we step in
for i in range(3): cue("click-soft", 11.7 + i * 0.14, -5)
cue("whoosh", 11.62, -6)
for i in range(6): cue("pop", 11.6 + 0.55 + i * 0.07, -7)
cue("whoosh-short", 13.85, -5)
# 8 · process
T = [0.45, 1.05, 1.65, 2.3, 2.9, 3.55]
for i, t in enumerate(T):
    cue("pop", 14.4 + t + 0.06, -4)
    if i: cue("sparkle", 14.4 + t - 0.3, -16, "start")
cue("notification", 14.4 + 3.6, -4, "start")
# 9 · proof
cue("whoosh-short", 19.45, -6)
for k in range(14):                          # counters rolling
    p = 1 - (1 - (k + 1) / 15) ** (1 / 3)
    cue("key-press", 19.7 + p * 1.1, -12, "start")
cue("notification", 19.4 + 1.24, -3, "start")
cue("whoosh", 19.4 + 2.3, -6)
cue("click", 19.4 + 2.34, -6)
# 10 · logo
cue("pop", 22.6 + 0.12, -3)
cue("chime", 22.6 + 0.1, -4, "start")
cue("whoosh-short", 22.6 + 0.7, -9)
for k in range(20): cue("key-press", 22.6 + 0.95 + k * 0.05, -13, "start")
# 11 · end card
cue("impact-bass-1", 25.2 + FRAME, 0)

sfx = np.zeros((N, 2), dtype=np.float32)
for s, t, db, align in cues:
    a, peak = clip(s)
    if align == "peak": start = int((t + FRAME) * SR) - peak
    elif align == "end": start = int(t * SR) - len(a)
    else: start = int(t * SR)
    a = a * (10 ** (db / 20))
    if start < 0: a = a[-start:]; start = 0
    end = min(N, start + len(a))
    sfx[start:end] += a[: end - start]
sfx *= 0.9 / max(1e-6, np.abs(sfx).max()) if np.abs(sfx).max() > 0.9 else 1.0
write(os.path.join(OUT, "sfx.wav"), sfx)

# ---------------- Music bed: soft ambient pad + light pulse ----------------
t = np.arange(N) / SR
def note(f): return 440.0 * 2 ** ((f - 69) / 12)
# Am9 → Fmaj7 → Cadd9 → G6, 4 bars of 2 s at 120 bpm
CH = [[45, 57, 60, 64, 71], [41, 53, 57, 64, 69], [48, 55, 60, 64, 74], [43, 55, 59, 62, 64]]
pad = np.zeros((N, 2))
bar = 2.0
for k in range(int(DUR / bar) + 1):
    notes = CH[k % 4]
    s0, s1 = int(k * bar * SR), min(N, int((k + 1) * bar * SR + 0.6 * SR))
    if s0 >= N: break
    tt = t[s0:s1] - k * bar
    env = np.minimum(1, tt / 0.5) * np.exp(-np.maximum(0, tt - bar) * 4)
    for j, m in enumerate(notes):
        f = note(m)
        for det, pan in [(-0.12, 0.3), (0.12, 0.7)]:
            ff = f * 2 ** (det / 12)
            v = (np.sin(2 * np.pi * ff * tt) + 0.25 * np.sin(4 * np.pi * ff * tt + 0.3)) * env * (0.05 if j else 0.07)
            pad[s0:s1, 0] += v * (1 - pan); pad[s0:s1, 1] += v * pan
pad *= (0.85 + 0.15 * np.sin(2 * np.pi * 0.25 * t))[:, None]
# simple one-pole low-pass for warmth
a = np.exp(-2 * np.pi * 2200 / SR)
for ch in range(2):
    y = np.zeros(N); prev = 0.0
    x = pad[:, ch]
    # vectorised IIR via lfilter-free recursion in chunks
    from itertools import accumulate
    y = np.array(list(accumulate(x * (1 - a), lambda p, v: p * a + v)))
    pad[:, ch] = y
# pulse: soft kick on every beat + light hat on off-beats, only once the solution starts
pulse = np.zeros(N)
beat = 0.5
for i in range(int(DUR / beat)):
    bt = i * beat
    if bt < 7.4 or bt >= 25.2: continue
    s0 = int(bt * SR); L = int(0.35 * SR)
    tt = np.arange(min(L, N - s0)) / SR
    freq = 48 + 70 * np.exp(-tt * 35)
    ph = 2 * np.pi * np.cumsum(freq) / SR
    pulse[s0:s0 + len(tt)] += np.sin(ph) * np.exp(-tt * 9) * 0.32
    h0 = int((bt + 0.25) * SR); HL = int(0.05 * SR)
    if h0 + HL < N:
        rng = np.random.default_rng(i)
        hat = rng.standard_normal(HL) * np.exp(-np.arange(HL) / SR * 90) * 0.035
        hat = np.diff(np.concatenate([[0], hat]))  # crude high-pass
        pulse[h0:h0 + HL] += hat
# the problem: pad alone; drop out under the black scene; pad + pulse from the map on
gain = np.ones(N)
def ramp(t0, t1, g0, g1):
    s0, s1 = int(t0 * SR), int(t1 * SR)
    gain[s0:s1] = np.linspace(g0, g1, s1 - s0)
gain[: int(0.3 * SR)] = np.linspace(0, 1, int(0.3 * SR))
ramp(5.6, 6.0, 1, 0.15); gain[int(6.0 * SR): int(7.3 * SR)] = 0.15; ramp(7.3, 7.45, 0.15, 1.1)
gain[int(7.45 * SR):] = 1.1
ramp(25.0, 25.25, 1.1, 0.55); gain[int(25.25 * SR):] = 0.55
ramp(26.2, 27.4, 0.55, 0)
music = pad * gain[:, None] + pulse[:, None] * np.minimum(gain, 1)[:, None]
music *= 0.5 / np.abs(music).max()
write(os.path.join(OUT, "music.wav"), music.astype(np.float32))
print("cues:", len(cues), "→", OUT)
