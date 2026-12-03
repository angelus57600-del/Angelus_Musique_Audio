from __future__ import annotations


def play_block(sd_module, data, sr):
    import numpy as np
    from .audio_utils import apply_fade_edges, remove_dc_offset

    block = remove_dc_offset(data)
    block = apply_fade_edges(block, sr, fade_ms=10.0)
    block = np.clip(block, -1.0, 1.0)
    sd_module.play(block, sr)
    sd_module.wait()


def stop_playback(sd_module):
    sd_module.stop()
