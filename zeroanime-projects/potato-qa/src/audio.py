"""Synthesised ambience + foley, cut-aware. 48 kHz stereo, exactly 10.0 s."""
import os, wave
import numpy as np
import potato_qa as Z

SR = 48000
n = SR * Z.N // Z.FPS
t = np.arange(n) / SR
rng = np.random.default_rng(11)


def lp(x, a):  # one-pole low-pass
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)):
        acc += a * (x[i] - acc); y[i] = acc
    return y


def fr(f):
    return int(f * SR / Z.FPS)


hum = 0.05 * np.sin(2 * np.pi * 50 * t) + 0.025 * np.sin(2 * np.pi * 100 * t + 0.3)
hum *= 1 + 0.15 * np.sin(2 * np.pi * 0.31 * t)
room = lp(rng.standard_normal(n), 0.02) * 0.12
rattle = np.zeros(n)
for k in np.arange(0, n, int(SR * 0.37)):  # roller clicks under the belt
    L = 900
    e = np.exp(-np.arange(L) / 120.0) * rng.standard_normal(L) * 0.12
    rattle[k:k + L] += e[: max(0, min(L, n - k))]
rattle = rattle - lp(rattle, 0.05)
tumble = np.zeros(n)
for k in rng.integers(0, n - 4000, 40):  # soft potato knocks on the belt
    L = 2400
    tumble[k:k + L] += np.exp(-np.arange(L) / 300.0) * np.sin(2 * np.pi * rng.uniform(140, 260) * np.arange(L) / SR) * 0.05


def burst(at, dur, gain, a, freq=None):
    out = np.zeros(n); s = fr(at); L = int(SR * dur)
    env = np.exp(-np.arange(L) / (L / 4.0))
    sig = lp(rng.standard_normal(L), a) if freq is None else np.sin(2 * np.pi * freq * np.arange(L) / SR * (1 - 0.3 * np.arange(L) / L))
    out[s:s + L] = (sig * env * gain)[: n - s]
    return out


fol = burst(96, 0.25, 0.35, 0.25) + burst(100, 0.12, 0.5, 0.15)          # glove rustle + grip
fol += burst(140, 0.35, 0.18, 0.2) + burst(152, 0.3, 0.15, 0.2)            # turning in fingers
fol += burst(198, 0.2, 0.25, 0.3)                                          # sleeve whoosh of the lob
fol += burst(210, 0.35, 0.9, 0, freq=95) + burst(210, 0.12, 0.6, 0.35)     # thunk into the bin
fol += burst(213, 0.15, 0.25, 0, freq=130)                                 # small settle knock
bed = hum + room + rattle + tumble
gain = np.ones(n)
gain[fr(132):fr(192)] = 0.7   # MCU: machinery recedes, foley forward
mix = bed * gain + fol
mix = np.tanh(mix * 1.6) * 0.55
fade = np.ones(n); fl = int(SR * 0.4)
fade[:fl] = np.linspace(0, 1, fl); fade[-fl:] = np.linspace(1, 0, fl)
mix *= fade
st = np.stack([mix * 0.95 + 0.05 * np.roll(mix, 240), mix * 0.95 + 0.05 * np.roll(mix, -240)], 1)
pcm = (np.clip(st, -1, 1) * 32767).astype("<i2")
with wave.open(os.path.join(Z.ROOT, "build", "mix.wav"), "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("audio", n / SR, "s")
