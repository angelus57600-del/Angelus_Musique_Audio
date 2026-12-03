from __future__ import annotations


def remove_track_state(tracks, segments, active_track_index, remove_index):
    if remove_index < 0 or remove_index >= len(tracks):
        return tracks, segments, active_track_index

    new_tracks = list(tracks)
    del new_tracks[remove_index]

    new_segments = []
    for seg in segments:
        if seg["track_index"] == remove_index:
            continue
        seg_copy = dict(seg)
        if seg_copy["track_index"] > remove_index:
            seg_copy["track_index"] -= 1
        new_segments.append(seg_copy)

    new_active = active_track_index
    if active_track_index == remove_index:
        new_active = None
    elif active_track_index is not None and active_track_index > remove_index:
        new_active -= 1

    return new_tracks, new_segments, new_active


def track_summary_label(total):
    suffix = "piste" if total == 1 else "pistes"
    return f"{total} {suffix}"


def segment_summary_label(total, kept):
    if total == 0:
        return "0 segment"
    suffix = "segment" if total == 1 else "segments"
    return f"{kept}/{total} {suffix}"
