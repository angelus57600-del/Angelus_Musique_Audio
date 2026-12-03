from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class StemTrack:
    key: str
    name: str
    display_source: str
    path: str
    audio: Any
    sr: int
    confidence: float = 1.0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class AnalysisResult:
    source_path: str
    stems: list[StemTrack] = field(default_factory=list)
    debug: dict[str, Any] = field(default_factory=dict)
