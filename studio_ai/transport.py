from __future__ import annotations

from dataclasses import dataclass


@dataclass
class PlaybackVisualState:
    playback_job: str | None = None
    playback_started_at: float | None = None
    playback_duration_sec: float = 0.0
    playback_track_index: int | None = None
    playback_start_sec: float = 0.0
    playback_mode: str | None = None

    def reset(self) -> None:
        self.playback_job = None
        self.playback_started_at = None
        self.playback_duration_sec = 0.0
        self.playback_track_index = None
        self.playback_start_sec = 0.0
        self.playback_mode = None
