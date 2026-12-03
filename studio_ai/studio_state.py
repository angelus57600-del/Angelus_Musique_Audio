from __future__ import annotations


def build_track_entry(name, display_source, path, audio, sr, preview_peaks):
    import numpy as np

    audio = audio.astype("float32")
    if audio.ndim == 1:
        audio = audio.reshape(-1, 1)
    mono = audio.mean(axis=1)
    peak = float(np.max(np.abs(audio))) if audio.size else 0.0
    rms = float(np.sqrt(np.mean(np.square(mono)))) if mono.size else 0.0
    return {
        "name": name,
        "display_source": display_source,
        "path": path,
        "audio": audio,
        "mono": mono,
        "sr": sr,
        "duration_sec": float(len(mono)) / float(sr) if sr else 0.0,
        "total_samples": len(mono),
        "preview_peaks": preview_peaks,
        "peak": peak,
        "rms": rms,
        "muted": False,
    }


def build_segment_entry(name, track_index, track_name, start_sample, end_sample, sr):
    return {
        "name": name,
        "track_index": track_index,
        "track_name": track_name,
        "start_sample": start_sample,
        "end_sample": end_sample,
        "start_sec": start_sample / sr,
        "end_sec": end_sample / sr,
        "duration_sec": (end_sample - start_sample) / sr,
    }
