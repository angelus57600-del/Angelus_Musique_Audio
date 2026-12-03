from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .session_state import remove_track_state
from .studio_state import build_track_entry


@dataclass
class StudioSessionState:
    tracks: list[dict[str, Any]] = field(default_factory=list)
    segments: list[dict[str, Any]] = field(default_factory=list)
    active_track_index: int | None = None
    selection: dict[str, Any] | None = None
    drag_anchor: int | None = None

    def clear(self) -> None:
        self.tracks.clear()
        self.segments.clear()
        self.active_track_index = None
        self.selection = None
        self.drag_anchor = None

    def append_track(self, name, display_source, path, audio, sr, preview_peaks) -> dict[str, Any]:
        track = build_track_entry(name, display_source, path, audio, sr, preview_peaks)
        self.tracks.append(track)
        if self.active_track_index is None:
            self.active_track_index = 0
        return track

    def remove_track(self, index: int) -> None:
        self.tracks, self.segments, self.active_track_index = remove_track_state(
            self.tracks,
            self.segments,
            self.active_track_index,
            index,
        )
        if self.selection and self.selection.get("track_index") == index:
            self.selection = None
            self.drag_anchor = None
        elif self.selection and self.selection.get("track_index", -1) > index:
            self.selection = dict(self.selection)
            self.selection["track_index"] -= 1

    def rename_track(self, index: int, new_name: str) -> tuple[str, str]:
        track = self.tracks[index]
        old_name = track["name"]
        track["name"] = new_name
        for segment in self.segments:
            if segment["track_index"] == index:
                segment["track_name"] = new_name
        return old_name, new_name
