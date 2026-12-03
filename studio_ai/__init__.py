"""Modules de base du studio IA Angelus."""

from .audio_models import AnalysisResult, StemTrack
from .audio_utils import (
    apply_fade_edges,
    detect_voice_gender,
    peak_normalize,
    prepare_mix_output,
    remove_dc_offset,
    soft_limit,
    suppress_voice_residuals,
)
from .debug_report import build_debug_text
from .export_utils import export_audio_file, export_segments_to_dir, open_folder
from .logo_widget import AngelusLogoWidget, AngelusSplashScreen, ensure_logo_file, render_logo_pixmap
from .playback import play_block, stop_playback
from .preview import build_preview_peaks, resample_preview
from .recording import build_recording_callback, list_input_devices
from .runtime_bridge import build_runtime_manifest, write_runtime_manifest
from .separation_pipeline import SeparationPipeline
from .session_model import StudioSessionState
from .session_state import remove_track_state, segment_summary_label, track_summary_label
from .stem_cache import StemCache
from .studio_state import build_segment_entry, build_track_entry
from .timeline import (
    get_active_track,
    get_max_duration,
    lane_usable_width,
    sample_to_x,
    selection_label,
    x_to_sample,
)
from .ui_widgets import SegmentRow, TrackLane
from .voice_fx import process_voice_audio

__all__ = [
    "AnalysisResult",
    "AngelusLogoWidget",
    "AngelusSplashScreen",
    "SegmentRow",
    "StemCache",
    "StemTrack",
    "SeparationPipeline",
    "TrackLane",
    "apply_fade_edges",
    "build_recording_callback",
    "build_runtime_manifest",
    "build_debug_text",
    "build_preview_peaks",
    "build_segment_entry",
    "build_track_entry",
    "detect_voice_gender",
    "ensure_logo_file",
    "export_audio_file",
    "export_segments_to_dir",
    "get_active_track",
    "get_max_duration",
    "lane_usable_width",
    "list_input_devices",
    "open_folder",
    "peak_normalize",
    "play_block",
    "process_voice_audio",
    "prepare_mix_output",
    "remove_track_state",
    "remove_dc_offset",
    "render_logo_pixmap",
    "resample_preview",
    "sample_to_x",
    "selection_label",
    "segment_summary_label",
    "soft_limit",
    "StudioSessionState",
    "suppress_voice_residuals",
    "track_summary_label",
    "write_runtime_manifest",
    "x_to_sample",
    "stop_playback",
]
