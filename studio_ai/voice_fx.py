from __future__ import annotations


def process_voice_audio(audio, sr, pitch, presence, warmth, reverb):
    import numpy as np

    data = audio.astype(np.float32)
    if data.ndim == 1:
        data = data.reshape(-1, 1)

    processed = data.copy()
    for ch in range(processed.shape[1]):
        processed[:, ch] = _voice_chain_channel(processed[:, ch], sr, pitch, presence, warmth, reverb)

    processed = _soft_limit(processed)
    peak = float(np.max(np.abs(processed))) if processed.size else 0.0
    if peak > 0.98:
        processed = processed / peak * 0.98
    return processed.astype(np.float32)


def _voice_chain_channel(channel, sr, pitch, presence, warmth, reverb):
    import numpy as np

    y = channel.astype(np.float32).copy()
    if np.max(np.abs(y)) > 0:
        y = y / np.max(np.abs(y))

    if abs(pitch) > 0.01:
        y = _pitch_shift_like(y, pitch)

    y = _high_pass(y, sr, 90.0 + max(0.0, -warmth) * 70.0)
    y = _tone_shape(y, sr, presence, warmth)
    drive = 1.0 + max(0.0, presence) * 0.5 + max(0.0, -warmth) * 0.3
    y = np.tanh(y * drive)
    if warmth > 0.0:
        y = _low_pass(y, sr, max(1400.0, 6800.0 - warmth * 2400.0))

    if reverb > 0.001:
        y = _simple_reverb(y, sr, reverb)

    return y.astype(np.float32)


def _pitch_shift_like(y, semitones):
    import numpy as np

    n = len(y)
    if n < 8:
        return y
    factor = 2.0 ** (semitones / 12.0)
    temp_len = max(8, int(n / factor))
    x_old = np.linspace(0.0, 1.0, n)
    x_mid = np.linspace(0.0, 1.0, temp_len)
    pitched = np.interp(x_mid, x_old, y)
    x_back = np.linspace(0.0, 1.0, n)
    x_pitched = np.linspace(0.0, 1.0, len(pitched))
    return np.interp(x_back, x_pitched, pitched).astype(np.float32)


def _tone_shape(y, sr, presence, warmth):
    import numpy as np

    spec = np.fft.rfft(y)
    freqs = np.fft.rfftfreq(len(y), d=1.0 / sr)
    gain = np.ones_like(freqs, dtype=np.float32)

    if warmth != 0.0:
        low_curve = np.exp(-freqs / 1200.0)
        gain *= 1.0 + warmth * 0.45 * low_curve

    if presence != 0.0:
        center = 3200.0
        width = 2200.0
        presence_curve = np.exp(-0.5 * ((freqs - center) / max(width, 1.0)) ** 2)
        gain *= 1.0 + presence * 0.65 * presence_curve

    shaped = spec * gain
    return np.fft.irfft(shaped, n=len(y)).astype(np.float32)


def _simple_reverb(y, sr, amount):
    out = y.copy()
    taps = [
        (0.045, 0.38),
        (0.082, 0.24),
        (0.137, 0.16),
    ]
    for delay_sec, gain in taps:
        delay = int(sr * delay_sec)
        if delay <= 0 or delay >= len(out):
            continue
        out[delay:] += y[:-delay] * gain * amount
    dry = max(0.35, 1.0 - amount * 0.6)
    wet = min(0.65, amount * 1.2)
    return (y * dry + out * wet).astype("float32")


def _high_pass(y, sr, cutoff):
    import numpy as np

    if len(y) < 4 or cutoff <= 0:
        return y
    rc = 1.0 / (2.0 * np.pi * cutoff)
    dt = 1.0 / max(float(sr), 1.0)
    alpha = rc / (rc + dt)
    out = np.empty_like(y, dtype=np.float32)
    out[0] = y[0]
    for i in range(1, len(y)):
        out[i] = alpha * (out[i - 1] + y[i] - y[i - 1])
    return out


def _low_pass(y, sr, cutoff):
    import numpy as np

    if len(y) < 4 or cutoff <= 0:
        return y
    rc = 1.0 / (2.0 * np.pi * cutoff)
    dt = 1.0 / max(float(sr), 1.0)
    alpha = dt / (rc + dt)
    out = np.empty_like(y, dtype=np.float32)
    out[0] = y[0]
    for i in range(1, len(y)):
        out[i] = out[i - 1] + alpha * (y[i] - out[i - 1])
    return out


def _soft_limit(data):
    import numpy as np

    return np.tanh(data * 1.1).astype(np.float32)
