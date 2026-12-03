from __future__ import annotations


def ensure_2d_float32(audio):
    import numpy as np

    data = audio.astype(np.float32)
    if data.ndim == 1:
        data = data.reshape(-1, 1)
    return data


def remove_dc_offset(audio):
    import numpy as np

    data = ensure_2d_float32(audio).copy()
    if data.size == 0:
        return data
    return (data - np.mean(data, axis=0, keepdims=True)).astype(np.float32)


def apply_fade_edges(audio, sr, fade_ms=12.0):
    import numpy as np

    data = ensure_2d_float32(audio).copy()
    if data.size == 0 or sr <= 0:
        return data
    fade_samples = min(len(data) // 2, max(0, int(sr * (fade_ms / 1000.0))))
    if fade_samples <= 1:
        return data
    curve = np.linspace(0.0, 1.0, fade_samples, dtype=np.float32)
    data[:fade_samples] *= curve[:, None]
    data[-fade_samples:] *= curve[::-1][:, None]
    return data.astype(np.float32)


def peak_normalize(audio, target_peak=0.98):
    import numpy as np

    data = ensure_2d_float32(audio).copy()
    peak = float(np.max(np.abs(data))) if data.size else 0.0
    if peak > 0:
        data *= float(target_peak) / peak
    return data.astype(np.float32)


def soft_limit(audio, drive=1.08):
    import numpy as np

    data = ensure_2d_float32(audio)
    if data.size == 0:
        return data
    # Limiteur transparent : intact sous 0.92, compression douce uniquement sur les cretes
    threshold = 0.92
    abs_d = np.abs(data)
    over = abs_d > threshold
    if not np.any(over):
        return data.astype(np.float32)
    out = data.copy()
    excess = abs_d[over] - threshold
    headroom = 1.0 - threshold
    out[over] = np.sign(data[over]) * (threshold + headroom * np.tanh((excess * drive) / headroom))
    return out.astype(np.float32)


def prepare_mix_output(audio, sr, normalize=True):
    import numpy as np

    data = remove_dc_offset(audio)
    data = soft_limit(data, drive=1.04)
    if normalize:
        data = peak_normalize(data, target_peak=0.98)
    data = apply_fade_edges(data, sr, fade_ms=12.0)
    return data.astype(np.float32)


def suppress_voice_residuals(audio, sr, strength=0.85):
    """
    Attenue les residus de voix dans une piste instrumentale apres separation IA.
    Applique un masque spectral sur la plage 300-3400 Hz (zone voix humaine) :
    detecte les composantes a variation temporelle rapide (signature voix) et les attenue.
    strength : 0.0 = aucun effet, 1.0 = suppression maximale
    """
    import numpy as np

    data = ensure_2d_float32(audio)
    if data.size == 0 or sr <= 0:
        return data

    n_fft = 2048
    hop = n_fft // 4
    results = []

    for ch in range(data.shape[1]):
        signal = data[:, ch]
        frames = []
        for i in range(0, max(1, len(signal) - n_fft), hop):
            frames.append(signal[i:i + n_fft] * np.hanning(n_fft).astype(np.float32))
        if not frames:
            results.append(signal)
            continue

        stft = np.fft.rfft(np.array(frames), axis=1)
        mag = np.abs(stft)
        phase = np.angle(stft)

        freqs = np.fft.rfftfreq(n_fft, d=1.0 / sr)
        voice_mask = (freqs >= 300) & (freqs <= 3400)

        voice_energy = mag[:, voice_mask]
        if len(voice_energy) > 1:
            temporal_var = np.abs(np.diff(voice_energy, axis=0, prepend=voice_energy[:1]))
            local_mean = np.maximum(voice_energy.mean(axis=0, keepdims=True), 1e-8)
            relative_var = temporal_var / local_mean
            residual_mask = relative_var > 0.5
            attenuation = np.where(residual_mask, 1.0 - strength, 1.0).astype(np.float32)
            mag[:, voice_mask] *= attenuation

        modified_stft = mag * np.exp(1j * phase)
        reconstructed = np.zeros(len(signal), dtype=np.float32)
        count = np.zeros(len(signal), dtype=np.float32)
        window = np.hanning(n_fft).astype(np.float32)
        for i, frame_stft in enumerate(modified_stft):
            start = i * hop
            end = start + n_fft
            if end > len(signal):
                break
            frame = np.fft.irfft(frame_stft).real.astype(np.float32)
            reconstructed[start:end] += frame * window
            count[start:end] += window ** 2

        count = np.maximum(count, 1e-8)
        reconstructed /= count
        results.append(reconstructed)

    out = np.stack(results, axis=1)
    original_peak = float(np.max(np.abs(data))) if data.size else 1.0
    output_peak = float(np.max(np.abs(out))) if out.size else 1.0
    if output_peak > 1e-8 and original_peak > 1e-8:
        out *= (original_peak / output_peak)
    return out.astype(np.float32)


def detect_voice_gender(audio, sr):
    """
    Estime si une piste voix est plutot masculine ou feminine.
    Analyse la frequence fondamentale moyenne (F0) :
    - Homme : F0 typiquement 85-180 Hz
    - Femme : F0 typiquement 165-300 Hz
    Retourne "Voix homme" | "Voix femme" | "Voix" (indetermine)
    """
    import numpy as np

    data = ensure_2d_float32(audio)
    if data.size == 0 or sr <= 0:
        return "Voix"

    mono = data.mean(axis=1).astype(np.float32)
    mono = mono - float(np.mean(mono))
    if len(mono) < int(sr * 0.25):
        return "Voix"

    frame_size = max(256, int(sr * 0.06))
    hop = max(128, frame_size // 2)
    min_lag = max(1, int(sr / 300.0))
    max_lag = max(min_lag + 1, int(sr / 80.0))
    f0_estimates = []

    for start in range(0, max(1, len(mono) - frame_size), hop):
        frame = mono[start:start + frame_size]
        if len(frame) < frame_size:
            break
        rms = float(np.sqrt(np.mean(frame * frame)))
        if rms < 0.01:
            continue
        windowed = frame * np.hanning(frame_size).astype(np.float32)
        corr = np.correlate(windowed, windowed, mode="full")[frame_size - 1:]
        if len(corr) <= max_lag:
            continue
        corr[:min_lag] = 0.0
        search = corr[min_lag:max_lag]
        if len(search) == 0:
            continue
        peak_idx = int(np.argmax(search))
        peak = float(search[peak_idx])
        zero_lag = float(corr[0]) if corr[0] > 1e-8 else 1e-8
        clarity = peak / zero_lag
        if clarity < 0.18:
            continue
        lag = min_lag + peak_idx
        f0 = float(sr) / float(lag)
        if 80.0 <= f0 <= 300.0:
            f0_estimates.append(f0)

    if len(f0_estimates) < 8:
        return "Voix"

    median_f0 = float(np.median(f0_estimates))
    spread = float(np.std(f0_estimates))
    if spread > 45.0:
        return "Voix"
    if median_f0 <= 155.0:
        return "Voix homme"
    if median_f0 >= 190.0:
        return "Voix femme"
    return "Voix"
