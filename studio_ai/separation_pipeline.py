from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable
import importlib.util

from .audio_models import AnalysisResult, StemTrack
from .stem_cache import StemCache


class SeparationPipeline:
    def __init__(self, cache: StemCache, pip_cb: Callable[[str], None] | None = None):
        self.cache = cache
        self.pip_cb = pip_cb
        self.algorithm_version = "voice-split-v4"

    def ensure_package(self, pkg_name: str) -> None:
        if self.pip_cb:
            self.pip_cb(pkg_name)

    def _diag_log(self, cache_dir: str, text: str) -> None:
        try:
            stamp = __import__("time").strftime("%Y-%m-%d %H:%M:%S")
            workspace_log = Path.cwd() / "angelus_audio_diagnostic.log"
            cache_log = Path(cache_dir) / "analysis_diagnostic.log"
            for target in (workspace_log, cache_log):
                with open(target, "a", encoding="utf-8") as f:
                    f.write(f"\n[{stamp}] {text}\n")
        except Exception:
            pass

    def analyze_file(
        self,
        input_path: str,
        progress_cb: Callable[[float], None] | None = None,
        forced_voice_count: int | None = None,
    ) -> AnalysisResult:
        cache_key = self.cache.key_for_file(input_path)
        cache_dir = self.cache.dir_for_key(cache_key)
        self._diag_log(cache_dir, f"[ANALYZE] source={input_path} python={sys.executable}")
        self.ensure_package("torch")
        self.ensure_package("demucs")
        self.ensure_package("soundfile")
        self.ensure_package("numpy")
        self.ensure_package("imageio-ffmpeg")
        module_state = {
            name: bool(importlib.util.find_spec(name))
            for name in ("torch", "demucs", "soundfile", "numpy", "imageio_ffmpeg")
        }
        self._diag_log(cache_dir, f"[ANALYZE] modules={module_state}")
        missing = [name for name, ok in module_state.items() if not ok]
        if missing:
            raise RuntimeError(
                "L'analyse IA ne peut pas commencer car des composants audio ne sont toujours pas disponibles.\n\n"
                f"Manquants : {', '.join(missing)}\n\n"
                f"Log diagnostic :\n{Path.cwd() / 'angelus_audio_diagnostic.log'}"
            )

        import soundfile as sf

        debug = {
            "source_path": input_path,
            "cache_hit": False,
            "algorithm_version": self.algorithm_version,
            "forced_voice_count": forced_voice_count,
            "created_stems": [],
            "detected_segments": [],
            "voice_split": {},
            "detected_speakers": 0,
        }

        accompaniment_path = os.path.join(cache_dir, "instrumental.wav")
        vocals_path = os.path.join(cache_dir, "vocals.wav")
        cache_ready = os.path.exists(accompaniment_path) and os.path.exists(vocals_path)
        if cache_ready:
            debug["cache_hit"] = True
            cached = self.cache.load_debug(cache_key)
            if cached:
                if cached.get("algorithm_version") == self.algorithm_version:
                    debug.update(cached)
                    result = AnalysisResult(source_path=input_path, debug=debug)
                    stem_specs = debug.get("stem_specs") or self._legacy_cached_stem_specs(cache_dir, debug)
                    for key, name, display, path, conf in stem_specs:
                        if not os.path.exists(path):
                            continue
                        audio, sr = sf.read(path, always_2d=True)
                        result.stems.append(StemTrack(key=key, name=name, display_source=display, path=path, audio=audio.astype("float32"), sr=sr, confidence=float(conf)))
                    return result
                self._diag_log(cache_dir, f"[CACHE] stale algorithm cached={cached.get('algorithm_version')} current={self.algorithm_version}")

        tmp_dir = os.path.join(cache_dir, "_demucs_tmp")
        if os.path.exists(tmp_dir):
            shutil.rmtree(tmp_dir, ignore_errors=True)
        os.makedirs(tmp_dir, exist_ok=True)

        analysis_input = self._prepare_analysis_input(input_path, cache_dir)
        debug["analysis_input"] = analysis_input
        self._run_demucs_api_fallback(analysis_input, tmp_dir, cache_dir, progress_cb)

        located = self._locate_outputs(tmp_dir)
        if not located["accompaniment"] or not located["vocals"]:
            raise RuntimeError("Impossible de retrouver les stems Demucs apres analyse.")

        accompaniment, acc_sr = sf.read(located["accompaniment"], always_2d=True)
        vocals, voc_sr = sf.read(located["vocals"], always_2d=True)
        accompaniment = accompaniment.astype("float32")
        vocals = vocals.astype("float32")
        if acc_sr != voc_sr:
            raise RuntimeError("Les stems IA n'ont pas la meme frequence d'echantillonnage.")

        voice_stems, split_debug = self._split_vocals_by_voice(vocals, voc_sr, forced_voice_count=forced_voice_count)
        debug["voice_split"] = split_debug
        debug["detected_speakers"] = len(voice_stems)
        debug["detected_segments"] = split_debug.get("segments", [])
        self._diag_log(
            cache_dir,
            "[VOICE_SPLIT] "
            f"source={input_path} voiced_frames={split_debug.get('voiced_frames', 0)} "
            f"voice_count={split_debug.get('voice_count', 0)} "
            f"voices={split_debug.get('voices', [])} "
            f"cluster_debug={split_debug.get('cluster_debug', {})}",
        )

        sf.write(accompaniment_path, accompaniment, acc_sr)
        sf.write(vocals_path, vocals, voc_sr)

        result = AnalysisResult(source_path=input_path, debug=debug)
        result.stems.append(StemTrack(key="instrumental", name="Piste Musique", display_source="Musique detectee", path=accompaniment_path, audio=accompaniment, sr=acc_sr, confidence=1.0))
        stem_specs = [("instrumental", "Piste Musique", "Musique detectee", accompaniment_path, 1.0)]
        for stem in voice_stems:
            stem_path = os.path.join(cache_dir, f"{stem['key']}.wav")
            sf.write(stem_path, stem["audio"], voc_sr)
            result.stems.append(
                StemTrack(
                    key=stem["key"],
                    name=stem["name"],
                    display_source=stem["display_source"],
                    path=stem_path,
                    audio=stem["audio"],
                    sr=voc_sr,
                    confidence=float(stem["confidence"]),
                    metadata=stem.get("metadata", {}),
                )
            )
            stem_specs.append((stem["key"], stem["name"], stem["display_source"], stem_path, float(stem["confidence"])))

        debug["created_stems"] = [
            {"name": stem.name, "confidence": stem.confidence}
            for stem in result.stems
        ]
        debug["stem_specs"] = stem_specs
        self.cache.store_debug(cache_key, debug)
        shutil.rmtree(tmp_dir, ignore_errors=True)
        return result

    def _run_demucs(self, analysis_input: str, tmp_dir: str, cache_dir: str, progress_cb: Callable[[float], None] | None) -> None:
        cmd = [sys.executable, "-m", "demucs", "--two-stems", "vocals", "--out", tmp_dir, analysis_input]
        self._diag_log(cache_dir, f"[ANALYZE] demucs_cmd={' '.join(cmd)}")
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        progress = 4.0
        while proc.poll() is None:
            if progress_cb:
                progress_cb(progress)
            progress = min(progress + 0.9, 92.0)
            import time
            time.sleep(1)

        output = proc.stdout.read() if proc.stdout else ""
        self._diag_log(cache_dir, f"[ANALYZE] demucs_returncode={proc.returncode}\noutput={output[-2000:] if output else ''}")
        if proc.returncode == 0:
            return

        lower_output = output.lower()
        if any(token in lower_output for token in ("torchcodec", "load_with_torchcodec", "libtorchcodec")):
            self._diag_log(cache_dir, "[ANALYZE] fallback_demucs_api=triggered")
            self._run_demucs_api_fallback(analysis_input, tmp_dir, cache_dir, progress_cb)
            return

        raise RuntimeError(output[-800:] if output else "Erreur inconnue pendant l'analyse IA.")

    def _run_demucs_api_fallback(self, analysis_input: str, tmp_dir: str, cache_dir: str, progress_cb: Callable[[float], None] | None) -> None:
        import soundfile as sf
        import torch
        import torch.nn.functional as F
        from demucs.apply import apply_model
        from demucs.pretrained import get_model

        if progress_cb:
            progress_cb(18.0)

        wav, sr = sf.read(analysis_input, always_2d=True)
        wav = wav.astype("float32")
        tensor = torch.from_numpy(wav.T)
        if torch.cuda.is_available():
            device = "cuda"
        elif getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
            device = "mps"
        else:
            device = "cpu"
        model = get_model(name="htdemucs")
        model.to(device)
        model.eval()
        converted = self._prepare_model_audio(tensor, sr, model.samplerate, model.audio_channels, F)
        if progress_cb:
            progress_cb(36.0)
        with torch.no_grad():
            try:
                sources = apply_model(
                    model,
                    converted[None],
                    device=device,
                    progress=False,
                    split=True,
                    shifts=2,
                    overlap=0.25,
                )
            except Exception:
                model.cpu()
                sources = apply_model(
                    model,
                    converted[None],
                    device="cpu",
                    progress=False,
                    split=True,
                    shifts=2,
                    overlap=0.25,
                )
        if progress_cb:
            progress_cb(78.0)

        sources = sources[0].detach().cpu()
        source_map = {name: sources[idx] for idx, name in enumerate(model.sources)}
        vocals = source_map.get("vocals")
        if vocals is None:
            raise RuntimeError("Demucs n'a pas retourne de stem vocal exploitable via le mode de secours.")
        instrumental = None
        for name, tensor_src in source_map.items():
            if name == "vocals":
                continue
            instrumental = tensor_src if instrumental is None else instrumental + tensor_src
        if instrumental is None:
            raise RuntimeError("Demucs n'a pas retourne de stem instrumental exploitable via le mode de secours.")

        fallback_root = os.path.join(tmp_dir, "_api_fallback")
        os.makedirs(fallback_root, exist_ok=True)
        vocals_path = os.path.join(fallback_root, "vocals.wav")
        accompaniment_path = os.path.join(fallback_root, "no_vocals.wav")
        sf.write(vocals_path, vocals.transpose(0, 1).numpy(), model.samplerate)
        sf.write(accompaniment_path, instrumental.transpose(0, 1).numpy(), model.samplerate)
        self._diag_log(cache_dir, f"[ANALYZE] fallback_outputs vocals={vocals_path} accompaniment={accompaniment_path}")
        if progress_cb:
            progress_cb(92.0)

    def _prepare_model_audio(self, tensor, src_sr: int, target_sr: int, target_channels: int, F):
        import torch

        if tensor.ndim != 2:
            raise RuntimeError("Format audio inattendu pour la preparation Demucs.")
        channels, length = tensor.shape
        if channels < target_channels:
            repeats = target_channels - channels
            tensor = torch.cat([tensor, tensor[:1].repeat(repeats, 1)], dim=0)
        elif channels > target_channels:
            tensor = tensor[:target_channels]

        if src_sr != target_sr and length > 1:
            resampled = None
            try:
                import torchaudio
                resampled = torchaudio.functional.resample(tensor, int(src_sr), int(target_sr))
            except Exception:
                resampled = None
            if resampled is None:
                try:
                    import math
                    from scipy.signal import resample_poly
                    g = math.gcd(int(src_sr), int(target_sr))
                    up = int(target_sr) // g
                    down = int(src_sr) // g
                    arr = resample_poly(tensor.cpu().numpy(), up, down, axis=1).astype("float32")
                    resampled = torch.from_numpy(arr)
                except Exception:
                    resampled = None
            if resampled is not None:
                tensor = resampled
            else:
                tensor = F.interpolate(
                    tensor.unsqueeze(0),
                    size=max(1, int(round(length * float(target_sr) / float(src_sr)))),
                    mode="linear",
                    align_corners=False,
                ).squeeze(0)
        return tensor.contiguous()

    def _prepare_analysis_input(self, input_path: str, cache_dir: str) -> str:
        suffix = Path(input_path).suffix.lower()
        if suffix in {".wav", ".flac"}:
            return input_path

        decoded_path = os.path.join(cache_dir, "analysis_input.wav")
        if os.path.exists(decoded_path):
            return decoded_path

        self._decode_to_wav(input_path, decoded_path)
        return decoded_path

    def _decode_to_wav(self, input_path: str, output_path: str) -> None:
        import imageio_ffmpeg

        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        cmd = [
            ffmpeg_exe,
            "-y",
            "-i",
            input_path,
            "-vn",
            "-acodec",
            "pcm_s16le",
            "-ar",
            "44100",
            "-ac",
            "2",
            output_path,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0 or not os.path.exists(output_path):
            detail = proc.stderr[-800:] if proc.stderr else proc.stdout[-800:]
            raise RuntimeError(
                "Impossible de convertir le fichier audio source en WAV pour l'analyse IA.\n\n"
                f"Details :\n{detail}"
            )

    def _locate_outputs(self, out_dir: str) -> dict[str, str | None]:
        accompaniment = None
        vocals = None
        for root_dir, _dirs, files in os.walk(out_dir):
            for file_name in files:
                if not file_name.lower().endswith(".wav"):
                    continue
                path = os.path.join(root_dir, file_name)
                lower = file_name.lower()
                if "no_vocals" in lower or "accompaniment" in lower:
                    accompaniment = path
                elif "vocals" in lower:
                    vocals = path
        return {"accompaniment": accompaniment, "vocals": vocals}

    def _legacy_cached_stem_specs(self, cache_dir: str, debug: dict) -> list[tuple]:
        specs = [("instrumental", "Piste Musique", "Musique detectee", os.path.join(cache_dir, "instrumental.wav"), 1.0)]
        legacy_gender = debug.get("gender_split", {})
        legacy_files = [
            ("voice_male", "Piste Voix Homme", "Voix homme detectee", os.path.join(cache_dir, "voice_male.wav"), legacy_gender.get("male_ratio", 0.0)),
            ("voice_female", "Piste Voix Femme", "Voix femme detectee", os.path.join(cache_dir, "voice_female.wav"), legacy_gender.get("female_ratio", 0.0)),
        ]
        for spec in legacy_files:
            if os.path.exists(spec[3]):
                specs.append(spec)
        if len(specs) == 1 and os.path.exists(os.path.join(cache_dir, "vocals.wav")):
            specs.append(("voice_1", "Piste Voix 1", "Voix detectee 1", os.path.join(cache_dir, "vocals.wav"), 1.0))
        return specs

    def _split_vocals_by_voice(self, vocals, sr: int, forced_voice_count: int | None = None) -> tuple[list[dict], dict]:
        import numpy as np

        if vocals.ndim == 1:
            vocals = vocals.reshape(-1, 1)
        mono = vocals.mean(axis=1).astype(np.float32)
        length = len(mono)
        if length == 0:
            return [], {"voiced_frames": 0, "segments": [], "voice_count": 0, "voices": []}

        if forced_voice_count == 1:
            return self._fallback_single_voice(vocals), {
                "voiced_frames": 0,
                "segments": [],
                "voice_count": 1,
                "voices": [{"name": "Piste Voix 1", "confidence": 1.0, "frame_count": 0, "avg_pitch": 0.0}],
                "cluster_debug": {"forced_voice_count": 1, "mode": "single_intact"},
            }

        # 1. Segmentation par phrases vocales continues (enveloppe RMS 20 ms, pontage silences < 300 ms)
        hop = max(256, int(sr * 0.02))
        win_len = max(512, int(sr * 0.04))
        rms_vals = []
        starts = list(range(0, max(1, length - win_len + 1), hop))
        for s in starts:
            seg = mono[s : s + win_len]
            rms_vals.append(float(np.sqrt(np.mean(seg * seg))))
        if not rms_vals:
            return self._fallback_single_voice(vocals), {
                "voiced_frames": 0,
                "segments": [],
                "voice_count": 1,
                "voices": [{"name": "Piste Voix 1", "confidence": 1.0, "frame_count": 0, "avg_pitch": 0.0}],
            }

        rms_arr = np.array(rms_vals, dtype=np.float32)
        nonzero_rms = rms_arr[rms_arr > 1e-4]
        global_med = float(np.median(nonzero_rms)) if len(nonzero_rms) else 0.01
        active_thresh = max(0.008, global_med * 0.28)
        active = rms_arr >= active_thresh

        # Pontage des micro-pauses (< 300 ms) pour ne jamais hacher les mots/consonnes
        bridge_frames = max(1, int(0.30 / (hop / float(sr))))
        bridged = active.copy()
        i = 0
        n_frames = len(bridged)
        while i < n_frames:
            if not bridged[i]:
                j = i
                while j < n_frames and not bridged[j]:
                    j += 1
                if i > 0 and j < n_frames and (j - i) <= bridge_frames:
                    bridged[i:j] = True
                i = j
            else:
                i += 1

        # Extraire les segments vocaux continus
        raw_phrases = []
        i = 0
        pad_samples = int(sr * 0.06)
        while i < n_frames:
            if bridged[i]:
                j = i
                while j < n_frames and bridged[j]:
                    j += 1
                s_sample = max(0, starts[i] - pad_samples)
                e_sample = min(length, starts[j - 1] + win_len + pad_samples)
                if (e_sample - s_sample) >= int(sr * 0.18):
                    raw_phrases.append((s_sample, e_sample))
                i = j
            else:
                i += 1

        if not raw_phrases:
            return self._fallback_single_voice(vocals), {
                "voiced_frames": 0,
                "segments": [],
                "voice_count": 1,
                "voices": [{"name": "Piste Voix 1", "confidence": 1.0, "frame_count": 0, "avg_pitch": 0.0}],
            }

        # 2. Caracteriser chaque phrase par sa F0 mediane et son centroide spectral
        phrase_features = []
        f_size = max(1024, int(sr * 0.06))
        f_hop = max(256, int(sr * 0.03))
        for s_sample, e_sample in raw_phrases:
            seg_mono = mono[s_sample:e_sample]
            pitches = []
            centroids = []
            for p_start in range(0, max(1, len(seg_mono) - f_size + 1), f_hop):
                fr = seg_mono[p_start : p_start + f_size]
                if float(np.sqrt(np.mean(fr * fr))) < active_thresh:
                    continue
                pitch = self._estimate_frame_pitch(fr, sr)
                if pitch is not None:
                    pitches.append(pitch)
                centroids.append(self._estimate_spectral_centroid(fr, sr))
            if not pitches:
                continue
            phrase_features.append({
                "start": s_sample,
                "end": e_sample,
                "start_sec": s_sample / sr,
                "end_sec": e_sample / sr,
                "pitch": float(np.median(pitches)),
                "centroid": float(np.median(centroids)) if centroids else 1200.0,
                "rms": float(np.sqrt(np.mean(seg_mono * seg_mono))),
            })

        if len(phrase_features) < 2:
            return self._fallback_single_voice(vocals), {
                "voiced_frames": len(phrase_features),
                "segments": [],
                "voice_count": 1,
                "voices": [{"name": "Piste Voix 1", "confidence": 1.0, "frame_count": len(phrase_features), "avg_pitch": phrase_features[0]["pitch"] if phrase_features else 0.0}],
            }

        # 3. Clustering au niveau des PHRASES (jamais frame par frame)
        feats = np.array(
            [[p["pitch"] / 320.0, p["centroid"] / 4000.0] for p in phrase_features],
            dtype=np.float32,
        )
        if forced_voice_count is not None:
            k_target = max(1, min(len(phrase_features), int(forced_voice_count)))
            labels, _centers, _inertia = self._kmeans(feats, k_target)
        else:
            # Mode Auto conservateur : ne scinder que si 2 groupes bien distincts (>= 50 Hz)
            labels1, _c1, inertia1 = self._kmeans(feats, 1)
            labels2, _c2, inertia2 = self._kmeans(feats, 2)
            counts2 = np.bincount(labels2, minlength=2)
            pitch0 = float(np.median([phrase_features[idx]["pitch"] for idx in np.where(labels2 == 0)[0]])) if counts2[0] else 0.0
            pitch1 = float(np.median([phrase_features[idx]["pitch"] for idx in np.where(labels2 == 1)[0]])) if counts2[1] else 0.0
            gap = abs(pitch0 - pitch1)
            min_share = counts2.min() / max(1, len(phrase_features))
            improvement = (inertia1 - inertia2) / max(inertia1, 1e-6)
            if len(phrase_features) >= 4 and gap >= 50.0 and min_share >= 0.22 and improvement >= 0.35:
                labels = labels2
            else:
                return self._fallback_single_voice(vocals), {
                    "voiced_frames": len(phrase_features),
                    "segments": [],
                    "voice_count": 1,
                    "voices": [{"name": "Piste Voix 1", "confidence": 1.0, "frame_count": len(phrase_features), "avg_pitch": float(np.median([p["pitch"] for p in phrase_features]))}],
                    "cluster_debug": {"mode": "auto_single_intact", "pitch_gap": gap, "improvement": improvement},
                }

        unique_clusters = sorted(set(int(x) for x in labels))
        if len(unique_clusters) <= 1:
            return self._fallback_single_voice(vocals), {
                "voiced_frames": len(phrase_features),
                "segments": [],
                "voice_count": 1,
                "voices": [{"name": "Piste Voix 1", "confidence": 1.0, "frame_count": len(phrase_features), "avg_pitch": float(np.median([p["pitch"] for p in phrase_features]))}],
            }

        # Reindexer proprement les clusters actifs
        remap = {old_id: new_id for new_id, old_id in enumerate(unique_clusters)}
        for idx, p in enumerate(phrase_features):
            p["cluster"] = remap[int(labels[idx])]

        # 4. Masques doux par segments complets avec fondu enchaine (45 ms)
        k_final = len(unique_clusters)
        masks = [np.zeros(length, dtype=np.float32) for _ in range(k_final)]
        for p in phrase_features:
            masks[p["cluster"]][p["start"] : p["end"]] = 1.0

        # Combler les zones non couvertes par le cluster le plus proche temporellement
        covered = np.sum(masks, axis=0) > 0.5
        if not np.all(covered):
            # Attribuer chaque trou au cluster de la phrase la plus proche (ou 0 par defaut)
            default_c = phrase_features[0]["cluster"]
            last_end = 0
            for p in phrase_features:
                if p["start"] > last_end:
                    masks[default_c][last_end : p["start"]] = 1.0
                last_end = max(last_end, p["end"])
                default_c = p["cluster"]
            if last_end < length:
                masks[default_c][last_end:length] = 1.0

        fade_samples = max(256, int(sr * 0.045))
        masks = [self._smooth_mask(m, window_samples=fade_samples) for m in masks]
        total_mask = np.maximum(np.sum(masks, axis=0), 1e-6)
        masks = [(m / total_mask).astype(np.float32) for m in masks]

        stems = []
        segments = []
        for idx in range(k_final):
            members = [p for p in phrase_features if p["cluster"] == idx]
            avg_pitch = float(np.mean([p["pitch"] for p in members])) if members else 0.0
            weight = float(len(members) / max(1, len(phrase_features)))
            voice_audio = (vocals * masks[idx][:, None]).astype("float32")
            name = f"Piste Voix {idx + 1}"
            stems.append({
                "key": f"voice_{idx + 1}",
                "name": name,
                "display_source": f"Voix detectee {idx + 1}",
                "audio": voice_audio,
                "confidence": weight,
                "metadata": {"avg_pitch": avg_pitch, "frame_count": len(members)},
            })
            for p in members:
                segments.append({
                    "label": f"voice_{idx + 1}",
                    "start_sec": p["start_sec"],
                    "end_sec": p["end_sec"],
                    "pitch": p["pitch"],
                })

        return stems, {
            "voiced_frames": len(phrase_features),
            "segments": segments,
            "voice_count": len(stems),
            "voices": [
                {
                    "name": s["name"],
                    "confidence": s["confidence"],
                    "avg_pitch": s["metadata"]["avg_pitch"],
                    "frame_count": s["metadata"]["frame_count"],
                }
                for s in stems
            ],
            "cluster_debug": {"mode": "phrase_split_v3", "phrase_count": len(phrase_features)},
        }

    def _fallback_single_voice(self, vocals) -> list[dict]:
        return [
            {
                "key": "voice_1",
                "name": "Piste Voix 1",
                "display_source": "Voix detectee 1",
                "audio": vocals.astype("float32"),
                "confidence": 1.0,
                "metadata": {"avg_pitch": 0.0, "frame_count": 0},
            }
        ]

    def _cluster_voice_frames(self, voice_frames: list[dict], forced_voice_count: int | None = None) -> tuple[list[dict], dict]:
        import numpy as np

        features = np.array(
            [
                [
                    frame["pitch"] / 320.0,
                    frame["centroid"] / 4000.0,
                    min(1.0, frame["rms"] / 0.2),
                ]
                for frame in voice_frames
            ],
            dtype=np.float32,
        )
        estimated_k = self._estimate_probable_voice_count(voice_frames)
        target_k = max(1, min(4, int(forced_voice_count))) if forced_voice_count is not None else None
        max_k = target_k or estimated_k
        best = None
        evals = []
        for k in range(1, max_k + 1):
            labels, centers, inertia = self._kmeans(features, k)
            counts = np.bincount(labels, minlength=k)
            if k <= 2:
                min_ratio = 0.11
            elif k == 3:
                min_ratio = 0.12
            else:
                min_ratio = 0.13
            valid = counts.min() >= max(5, int(len(voice_frames) * min_ratio))
            evals.append({"k": k, "inertia": float(inertia), "counts": counts.tolist()})
            if not valid and k > 1:
                continue
            if best is None:
                best = (k, labels, centers, inertia)
                continue
            prev_inertia = max(best[3], 1e-6)
            improvement = (prev_inertia - inertia) / prev_inertia
            if k <= 2:
                threshold = 0.28
            elif k == 3:
                threshold = 0.24
            else:
                threshold = 0.34
            if improvement > threshold:
                best = (k, labels, centers, inertia)

        if target_k is not None:
            labels, centers, inertia = self._kmeans(features, target_k)
            best = (target_k, labels, centers, inertia)

        if best is None:
            labels = np.zeros(len(voice_frames), dtype=np.int32)
            centers = features[:1]
        else:
            labels = best[1]
            centers = best[2]

        ordered_clusters = []
        for idx in range(int(labels.max()) + 1):
            member_indexes = np.where(labels == idx)[0]
            if len(member_indexes) == 0:
                continue
            avg_pitch = float(np.mean([voice_frames[i]["pitch"] for i in member_indexes]))
            ordered_clusters.append(
                {
                    "original_index": idx,
                    "frame_indexes": member_indexes.tolist(),
                    "avg_pitch": avg_pitch,
                    "frame_count": int(len(member_indexes)),
                    "weight": float(len(member_indexes) / max(1, len(voice_frames))),
                }
            )

        ordered_clusters.sort(key=lambda item: (-item["frame_count"], item["avg_pitch"]))
        ordered_clusters = self._merge_similar_voice_clusters(ordered_clusters, voice_frames)
        ordered_clusters = self._collapse_bridge_clusters(ordered_clusters, voice_frames)
        for new_idx, cluster in enumerate(ordered_clusters):
            for frame_index in cluster["frame_indexes"]:
                voice_frames[frame_index]["cluster"] = new_idx

        normalized_clusters = []
        for cluster in ordered_clusters:
            normalized_clusters.append(
                {
                    "avg_pitch": cluster["avg_pitch"],
                    "frame_count": cluster["frame_count"],
                    "weight": cluster["weight"],
                }
            )
        return normalized_clusters, {
            "evaluations": evals,
            "centers": centers.tolist(),
            "probable_voice_count": estimated_k,
            "forced_voice_count": target_k,
        }

    def _estimate_probable_voice_count(self, voice_frames: list[dict]) -> int:
        import numpy as np

        if not voice_frames:
            return 1
        frame_count = len(voice_frames)
        pitches = np.array([frame["pitch"] for frame in voice_frames], dtype=np.float32)
        centroids = np.array([frame["centroid"] for frame in voice_frames], dtype=np.float32)
        pitch_span = float(np.percentile(pitches, 90) - np.percentile(pitches, 10)) if len(pitches) >= 4 else float(pitches.max() - pitches.min())
        centroid_span = float(np.percentile(centroids, 90) - np.percentile(centroids, 10)) if len(centroids) >= 4 else float(centroids.max() - centroids.min())

        probable = 1
        if frame_count >= 18 and pitch_span >= 38.0:
            probable = 2
        if frame_count >= 34 and pitch_span >= 72.0 and centroid_span >= 650.0:
            probable = 3
        if frame_count >= 56 and pitch_span >= 105.0 and centroid_span >= 1050.0:
            probable = 4
        for frame in voice_frames:
            frame["probable_voice_count"] = probable
        return max(1, min(4, probable))

    def _merge_similar_voice_clusters(self, ordered_clusters: list[dict], voice_frames: list[dict]) -> list[dict]:
        if len(ordered_clusters) <= 1:
            return ordered_clusters

        merged = [dict(cluster) for cluster in ordered_clusters]
        total_frames = max(1, len(voice_frames))
        i = 0
        while i < len(merged) - 1:
            current = merged[i]
            nxt = merged[i + 1]
            pitch_gap = abs(float(current["avg_pitch"]) - float(nxt["avg_pitch"]))
            if len(merged) <= 2:
                weak_next = nxt["frame_count"] <= max(4, int(total_frames * 0.08))
                weak_current = current["frame_count"] <= max(4, int(total_frames * 0.08))
            else:
                weak_next = nxt["frame_count"] <= max(4, int(total_frames * 0.12))
                weak_current = current["frame_count"] <= max(4, int(total_frames * 0.12))
            if pitch_gap <= 32.0 or weak_next or weak_current:
                reason = []
                if pitch_gap <= 32.0:
                    reason.append(f"pitch_gap={pitch_gap:.2f}")
                if weak_current:
                    reason.append(f"weak_current={current['frame_count']}")
                if weak_next:
                    reason.append(f"weak_next={nxt['frame_count']}")
                current.setdefault("merge_reasons", []).append(", ".join(reason))
                current_indexes = current["frame_indexes"] + nxt["frame_indexes"]
                avg_pitch = float(sum(voice_frames[idx]["pitch"] for idx in current_indexes) / max(1, len(current_indexes)))
                current["frame_indexes"] = current_indexes
                current["avg_pitch"] = avg_pitch
                current["frame_count"] = len(current_indexes)
                current["weight"] = float(len(current_indexes) / total_frames)
                del merged[i + 1]
                continue
            i += 1

        merged.sort(key=lambda item: (-item["frame_count"], item["avg_pitch"]))
        return merged

    def _collapse_bridge_clusters(self, ordered_clusters: list[dict], voice_frames: list[dict]) -> list[dict]:
        if len(ordered_clusters) < 3:
            return ordered_clusters

        total_frames = max(1, len(voice_frames))
        clusters = [dict(cluster) for cluster in ordered_clusters]
        changed = True
        while changed and len(clusters) >= 3:
            changed = False
            clusters.sort(key=lambda item: item["avg_pitch"])
            for idx in range(1, len(clusters) - 1):
                prev_cluster = clusters[idx - 1]
                cur_cluster = clusters[idx]
                next_cluster = clusters[idx + 1]
                weight = float(cur_cluster["frame_count"]) / total_frames
                gap_prev = abs(float(cur_cluster["avg_pitch"]) - float(prev_cluster["avg_pitch"]))
                gap_next = abs(float(next_cluster["avg_pitch"]) - float(cur_cluster["avg_pitch"]))
                bridge_span = abs(float(next_cluster["avg_pitch"]) - float(prev_cluster["avg_pitch"]))
                is_bridge = prev_cluster["avg_pitch"] <= cur_cluster["avg_pitch"] <= next_cluster["avg_pitch"]
                weak_bridge = weight <= 0.18 or cur_cluster["frame_count"] <= max(10, int(total_frames * 0.16))
                close_enough = gap_prev <= 55.0 and gap_next <= 55.0 and bridge_span <= 110.0
                if not (is_bridge and weak_bridge and close_enough):
                    continue

                target = prev_cluster if prev_cluster["frame_count"] >= next_cluster["frame_count"] else next_cluster
                target["frame_indexes"] = target["frame_indexes"] + cur_cluster["frame_indexes"]
                target["frame_count"] = len(target["frame_indexes"])
                target["avg_pitch"] = float(
                    sum(voice_frames[i]["pitch"] for i in target["frame_indexes"]) / max(1, len(target["frame_indexes"]))
                )
                target["weight"] = float(target["frame_count"] / total_frames)
                target.setdefault("merge_reasons", []).append(
                    f"bridge_cluster pitch={cur_cluster['avg_pitch']:.2f} weight={weight:.3f} "
                    f"gap_prev={gap_prev:.2f} gap_next={gap_next:.2f}"
                )
                del clusters[idx]
                changed = True
                break

        clusters.sort(key=lambda item: (-item["frame_count"], item["avg_pitch"]))
        return clusters

    def _kmeans(self, features, k: int, iterations: int = 20):
        import numpy as np

        if k <= 1 or len(features) == 1:
            center = np.mean(features, axis=0, keepdims=True)
            labels = np.zeros(len(features), dtype=np.int32)
            inertia = float(np.sum((features - center[0]) ** 2))
            return labels, center, inertia

        sorted_idx = np.argsort(features[:, 0])
        seeds = []
        for i in range(k):
            pos = int(round(i * (len(sorted_idx) - 1) / max(1, k - 1)))
            seeds.append(features[sorted_idx[pos]])
        centers = np.array(seeds, dtype=np.float32)

        for _ in range(iterations):
            distances = np.sum((features[:, None, :] - centers[None, :, :]) ** 2, axis=2)
            labels = np.argmin(distances, axis=1)
            new_centers = centers.copy()
            for idx in range(k):
                members = features[labels == idx]
                if len(members) > 0:
                    new_centers[idx] = members.mean(axis=0)
            if np.allclose(new_centers, centers, atol=1e-5):
                centers = new_centers
                break
            centers = new_centers

        distances = np.sum((features[:, None, :] - centers[None, :, :]) ** 2, axis=2)
        labels = np.argmin(distances, axis=1)
        inertia = float(np.sum((features - centers[labels]) ** 2))
        return labels.astype(np.int32), centers.astype(np.float32), inertia

    def _estimate_spectral_centroid(self, frame, sr: int) -> float:
        import numpy as np

        spectrum = np.abs(np.fft.rfft(frame.astype(np.float32)))
        if spectrum.size == 0:
            return 0.0
        freqs = np.fft.rfftfreq(len(frame), d=1.0 / sr)
        weight = float(spectrum.sum())
        if weight <= 1e-9:
            return 0.0
        return float((freqs * spectrum).sum() / weight)

    def _estimate_frame_pitch(self, frame, sr: int) -> float | None:
        import numpy as np

        if len(frame) < 8:
            return None
        x = frame.astype(np.float32) - float(frame.mean())
        energy = float(np.sqrt((x * x).mean()))
        if energy < 1e-4:
            return None
        x = x * np.hanning(len(x)).astype(np.float32)
        corr = np.correlate(x, x, mode="full")[len(x) - 1 :]
        fmin = 85.0
        fmax = 320.0
        min_lag = max(1, int(sr / fmax))
        max_lag = min(len(corr) - 1, int(sr / fmin))
        if max_lag <= min_lag:
            return None
        segment = corr[min_lag : max_lag + 1]
        if len(segment) == 0:
            return None
        peak_idx = int(segment.argmax())
        peak = float(segment[peak_idx])
        zero_lag = float(corr[0]) if corr[0] > 0 else 1.0
        if peak <= 0 or peak / zero_lag < 0.18:
            return None
        lag = min_lag + peak_idx
        pitch = float(sr / lag) if lag > 0 else 0.0
        if pitch < fmin or pitch > fmax:
            return None
        return pitch

    def _gender_scores_from_pitch(self, pitch: float) -> tuple[float, float]:
        if pitch <= 140.0:
            return 1.0, 0.0
        if pitch >= 185.0:
            return 0.0, 1.0
        if pitch < 162.5:
            t = (pitch - 140.0) / (162.5 - 140.0)
            return max(0.0, 1.0 - t), min(1.0, t)
        t = (pitch - 162.5) / (185.0 - 162.5)
        return max(0.0, 0.5 - 0.5 * t), min(1.0, 0.5 + 0.5 * t)

    def _smooth_mask(self, mask, window_samples: int = 1984):
        import numpy as np

        w = max(7, int(window_samples))
        if w % 2 == 0:
            w += 1
        kernel = np.hanning(w).astype(np.float32)
        kernel_sum = float(kernel.sum())
        if kernel_sum > 0:
            kernel /= kernel_sum
        return np.clip(np.convolve(mask, kernel, mode="same"), 0.0, 1.0).astype(np.float32)
