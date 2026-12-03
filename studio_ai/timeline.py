from __future__ import annotations


def get_active_track(tracks, active_track_index):
    if active_track_index is None:
        return None
    if active_track_index < 0 or active_track_index >= len(tracks):
        return None
    return tracks[active_track_index]


def get_max_duration(tracks) -> float:
    if not tracks:
        return 0.0
    return max(track["duration_sec"] for track in tracks)


def lane_usable_width(width: int, duration_sec: float, max_duration: float) -> int:
    if max_duration <= 0:
        return width
    return max(1, min(width, int(width * (duration_sec / max_duration))))


def sample_to_x(sample_index: int, width: int, total_samples: int, duration_sec: float, max_duration: float) -> int:
    if total_samples <= 1 or max_duration <= 0 or duration_sec <= 0:
        return 0
    time_pos = (sample_index / total_samples) * duration_sec
    ratio = time_pos / max_duration
    return int(ratio * max(1, width - 1))


def x_to_sample(x: int, width: int, total_samples: int, duration_sec: float, max_duration: float) -> int:
    if width <= 1 or total_samples <= 1 or max_duration <= 0 or duration_sec <= 0:
        return 0
    ratio = min(max(x, 0), width - 1) / max(1, width - 1)
    time_pos = ratio * max_duration
    local_ratio = min(1.0, max(0.0, time_pos / duration_sec))
    return int(local_ratio * max(0, total_samples - 1))


def selection_label(selection, track, fmt_time_fn):
    if not selection or track is None:
        return "Aucune selection"
    start = min(selection["start_sample"], selection["end_sample"])
    end = max(selection["start_sample"], selection["end_sample"])
    duration = (end - start) / track["sr"]
    return f"{fmt_time_fn(start / track['sr'])} -> {fmt_time_fn(end / track['sr'])} ({fmt_time_fn(duration)})"
