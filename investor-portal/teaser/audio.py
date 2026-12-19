"""Soundtrack for the 10-second teaser: a short music bed plus sound effects timed to teaser.html.
Pure numpy. Usage: python3 audio.py out.wav"""
import sys, wave
import numpy as np

SR, DUR = 48000, 10.0
N = int(SR * DUR)
rng = np.random.default_rng(7)
mix = np.zeros((N, 2))
BEAT = 0.625                      # 96 BPM: 4 beats = 2.5 s = one scene

def hz(m): return 440.0 * 2 ** ((m - 69) / 12)
def tt(d): return np.arange(int(SR * d)) / SR

def lowpass(x, fc, order=2):
    """zero-phase Butterworth-shaped low-pass in the frequency domain"""
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / np.sqrt(1 + (f / fc) ** (2 * order)), len(x))
def highpass(x, fc, order=2):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X * (1 - 1 / np.sqrt(1 + (f / fc) ** (2 * order))), len(x))

def env(d, a, r, curve=1.0):
    n = int(SR * d); e = np.ones(n)
    na, nr = max(1, int(SR * a)), max(1, int(SR * r))
    e[:na] = np.linspace(0, 1, na) ** curve
    e[-nr:] *= np.linspace(1, 0, nr) ** curve
    return e

def put(sig, t, gain=1.0, pan=0.0):
    """place a mono signal at time t; pan -1 (left) .. 1 (right), constant power"""
    i = int(SR * t)
    if i >= N: return
    sig = sig[: N - i]
    th = (pan + 1) * np.pi / 4
    mix[i:i + len(sig), 0] += sig * gain * np.cos(th)
    mix[i:i + len(sig), 1] += sig * gain * np.sin(th)

# ---------- instruments ----------
def pad(notes, d):
    t = tt(d); s = np.zeros_like(t)
    for m in notes:
        for det in (-0.07, 0.0, 0.07):                       # three slightly detuned voices
            f = hz(m + det); ph = rng.uniform(0, 2 * np.pi)
            s += sum(np.sin(2 * np.pi * f * k * t + ph * k) / k for k in range(1, 9))
    return lowpass(s, 2300) * env(d, 0.55, 0.9, 1.5) / len(notes)

def pluck(m, d=0.9, bright=4500):
    t = tt(d); f = hz(m)
    s = sum(np.sin(2 * np.pi * f * k * t) / k ** 1.4 for k in range(1, 7))
    return lowpass(s * np.exp(-t * 5.5), bright) * env(d, 0.004, 0.05)

def bell(m, d=2.6):
    t = tt(d); f = hz(m)
    s = np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * f * 2.01 * t) * np.exp(-t * 3) \
        + 0.22 * np.sin(2 * np.pi * f * 3.02 * t) * np.exp(-t * 6)
    return s * np.exp(-t * 1.7) * env(d, 0.003, 0.3)

def sub(m, d):
    t = tt(d); return np.sin(2 * np.pi * hz(m) * t) * env(d, 0.03, 0.35)

def kick(d=0.32):
    t = tt(d); f = 46 + 70 * np.exp(-t * 34)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 11)

def tick(f=2200, d=0.03):
    t = tt(d); return np.sin(2 * np.pi * f * t) * np.exp(-t * 150)

def pop(m, d=0.22):
    t = tt(d); f = hz(m) * (1 + 0.5 * np.exp(-t * 60))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 16)

def noise_sweep(d, f0, f1, shape):
    """band-limited noise whose brightness glides f0 -> f1; shape is the amplitude curve"""
    n = int(SR * d); x = rng.standard_normal(n); out = np.zeros(n); hop = 1024
    for i in range(0, n, hop):
        fc = f0 * (f1 / f0) ** (i / n)
        seg = x[max(0, i - hop): i + 2 * hop]
        y = highpass(lowpass(seg, fc), fc * 0.35)
        out[i:i + hop] = y[min(i, hop): min(i, hop) + hop][: n - i]
    return out * shape(np.linspace(0, 1, n))

# ---------- music: F - Am - Dm - C(add9), one chord per scene ----------
chords = [
    (0.0,  [53, 57, 60, 64], 41, [65, 69, 72, 76]),   # Fmaj7
    (2.5,  [57, 60, 64, 67], 45, [69, 72, 76, 79]),   # Am7
    (5.0,  [50, 57, 60, 65], 38, [62, 69, 72, 77]),   # Dm7
    (7.45, [48, 55, 62, 64], 36, [72, 76, 79, 86]),   # Cadd9 — the reveal
]
for i, (t0, notes, root, arp) in enumerate(chords):
    last = i == len(chords) - 1
    d = 2.55 if last else 2.9
    put(pad(notes, d), t0, 0.20, -0.25); put(pad([n + 12 for n in notes[1:]], d), t0, 0.07, 0.3)
    put(sub(root, 2.5 if last else 2.3), t0, 0.11)
    put(sub(root + 12, 2.5 if last else 2.3), t0, 0.07)      # octave above, so small speakers still carry the bass
    if not last:
        for k in range(8):                                   # eighth-note arpeggio, up and back
            note = arp[[0, 1, 2, 3, 2, 1, 2, 3][k]]
            put(pluck(note), t0 + 0.02 + k * BEAT / 2, 0.13 if k % 2 == 0 else 0.095, 0.45 * (-1) ** k)
        for b in (0, 2):
            put(kick(), t0 + b * BEAT, 0.22)
put(kick(0.5), 7.45, 0.36)
for j, m in enumerate([72, 76, 79, 84, 88]):                 # bell chord blooms on the name
    put(bell(m), 7.6 + j * 0.07, 0.13, (-0.5, 0.5, -0.2, 0.3, 0.0)[j])

# ---------- sound effects, on the picture's own timings ----------
for k in range(22):                                          # capital counts up 0.25 -> 1.35 s
    x = k / 21; put(tick(1500 + 1500 * x), 0.25 + 1.10 * (1 - (1 - x) ** 2.2), 0.085 * (1 - 0.5 * x), 0.2)
for t0, m in ((3.0, 76), (3.2, 64), (3.4, 79), (3.6, 72)):   # bars land; the loss quarter sits lower
    put(pop(m), t0 + 0.28, 0.16, -0.2)
for k in range(14):                                          # payment counts up 5.5 -> 6.15 s
    x = k / 13; put(tick(1700 + 1100 * x), 5.5 + 0.65 * (1 - (1 - x) ** 2.2), 0.075 * (1 - 0.5 * x), 0.2)
put(tick(900, 0.05), 6.58, 0.30); put(lowpass(rng.standard_normal(int(SR * .04)), 3000) * np.exp(-tt(.04) * 90), 6.58, 0.22)
put(bell(79, 0.9), 6.72, 0.12, 0.1); put(bell(84, 1.1), 6.84, 0.12, 0.2)        # "received" confirmation
put(noise_sweep(0.75, 300, 5000, lambda x: x ** 2.4), 6.72, 0.20)               # riser into the curtain
put(noise_sweep(0.85, 5500, 250, lambda x: np.sin(np.pi * x) ** 1.3), 7.08, 0.30, -0.3)   # curtain whoosh
put(pop(96, 0.18), 8.97, 0.09, 0.3)                                              # "coming soon" chip

# ---------- space, master ----------
ir_n = int(SR * 1.6); irt = np.arange(ir_n) / SR
wet = np.zeros_like(mix)
for c in range(2):
    ir = lowpass(rng.standard_normal(ir_n) * np.exp(-irt * 3.6), 5000); ir[: int(SR * 0.012)] = 0
    n = N + ir_n
    wet[:, c] = np.fft.irfft(np.fft.rfft(mix[:, c], n) * np.fft.rfft(ir, n), n)[:N]
wet /= np.abs(wet).max() + 1e-9
out = mix + 0.16 * wet * np.abs(mix).max()
for c in range(2): out[:, c] = highpass(out[:, c], 28)
t = np.arange(N) / SR
out *= np.clip(t / 0.04, 0, 1)[:, None] * np.clip((DUR - t) / 0.9, 0, 1)[:, None] ** 1.5   # fade in / out
out = np.tanh(out / np.abs(out).max() * 1.05) / np.tanh(1.05)                             # gentle glue
out *= 10 ** (-5.0 / 20) / np.abs(out).max()                                              # lands near -15 LUFS

path = sys.argv[1] if len(sys.argv) > 1 else "teaser-audio.wav"
with wave.open(path, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((out * 32767).astype("<i2").tobytes())
print("wrote", path)
