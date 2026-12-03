from __future__ import annotations

import os
import platform
import subprocess

from .audio_utils import prepare_mix_output


def export_audio_file(soundfile_module, out_path, data, sr):
    prepared = prepare_mix_output(data, sr, normalize=True)
    soundfile_module.write(out_path, prepared, sr)


def export_segments_to_dir(soundfile_module, out_dir, segments_with_audio):
    os.makedirs(out_dir, exist_ok=True)
    for out_name, data, sr in segments_with_audio:
        prepared = prepare_mix_output(data, sr, normalize=True)
        soundfile_module.write(os.path.join(out_dir, out_name), prepared, sr)


def open_folder(path):
    if platform.system() == "Windows":
        subprocess.Popen(f'explorer "{path}"')
    elif platform.system() == "Darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])
