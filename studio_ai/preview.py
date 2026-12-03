from __future__ import annotations


def build_preview_peaks(mono):
    import numpy as np

    if mono is None or len(mono) == 0:
        return []
    target = min(1400, max(300, len(mono) // 220))
    step = max(1, len(mono) // target)
    trimmed_len = (len(mono) // step) * step
    if trimmed_len <= 0:
        values = np.abs(mono)
    else:
        trimmed = mono[:trimmed_len]
        values = np.abs(trimmed.reshape(-1, step)).max(axis=1)
    peak = float(values.max()) if len(values) else 0.0
    if peak > 0:
        values = values / peak
    return values.astype(float).tolist()


def resample_preview(peaks, width):
    import numpy as np

    if not peaks:
        return []
    x_old = np.linspace(0, len(peaks) - 1, len(peaks))
    x_new = np.linspace(0, len(peaks) - 1, max(1, width))
    return np.interp(x_new, x_old, peaks).tolist()
