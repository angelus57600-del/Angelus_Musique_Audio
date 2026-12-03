from __future__ import annotations

import json
from pathlib import Path


def build_runtime_manifest(session_name: str, tracks: list[dict], segments: list[dict]) -> dict:
    return {
        "schema": "angelus.audio.runtime.v1",
        "session_name": session_name,
        "root_time": {
            "mode": "absolute_seconds",
            "start_sec": 0.0,
        },
        "tracks": [
            {
                "id": f"track_{index:03d}",
                "name": track["name"],
                "source": track.get("path") or "",
                "display_source": track.get("display_source") or "",
                "sample_rate": track["sr"],
                "duration_sec": track["duration_sec"],
                "muted": bool(track.get("muted", False)),
                "root_time_start_sec": 0.0,
            }
            for index, track in enumerate(tracks)
        ],
        "segments": [
            {
                "id": f"segment_{index:03d}",
                "name": segment["name"],
                "track_name": segment["track_name"],
                "track_index": segment["track_index"],
                "start_sec": segment["start_sec"],
                "end_sec": segment["end_sec"],
                "duration_sec": segment["duration_sec"],
                "root_time_start_sec": segment["start_sec"],
                "root_time_end_sec": segment["end_sec"],
            }
            for index, segment in enumerate(segments)
        ],
    }


def write_runtime_manifest(path: str, manifest: dict) -> None:
    Path(path).write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
