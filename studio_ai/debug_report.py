from __future__ import annotations


def build_debug_text(debug: dict) -> str:
    lines: list[str] = []
    lines.append("Mode debug separation IA")
    lines.append("")
    lines.append(f"Source : {debug.get('source_path', 'inconnue')}")
    lines.append(f"Cache utilise : {debug.get('cache_hit', False)}")
    lines.append(f"Speakers detectes : {debug.get('detected_speakers', 0)}")
    lines.append("")

    stems = debug.get("created_stems", [])
    lines.append("Pistes creees :")
    if stems:
        for stem in stems:
            confidence = stem.get("confidence")
            confidence_label = "n/a" if confidence is None else f"{confidence:.2f}"
            lines.append(f"- {stem.get('name', 'stem')} | confiance {confidence_label}")
    else:
        lines.append("- aucune")

    lines.append("")
    voice_split = debug.get("voice_split", {})
    if voice_split:
        lines.append("Detection des voix :")
        lines.append(f"- voix distinctes : {voice_split.get('voice_count', 0)}")
        lines.append(f"- frames vocales : {voice_split.get('voiced_frames', 0)}")
        for voice in voice_split.get("voices", [])[:8]:
            confidence = voice.get("confidence", 0.0)
            avg_pitch = voice.get("avg_pitch", 0.0)
            lines.append(
                f"- {voice.get('name', 'Voix')} | poids {confidence:.2f} | pitch moyen {avg_pitch:.1f} Hz"
            )

    segments = debug.get("detected_segments", [])
    lines.append("")
    lines.append("Segments vocaux detectes :")
    if segments:
        for seg in segments[:40]:
            lines.append(
                f"- {seg.get('label', 'segment')} | {seg.get('start_sec', 0.0):.2f}s -> {seg.get('end_sec', 0.0):.2f}s"
            )
    else:
        lines.append("- aucun segment exploitable")

    return "\n".join(lines)
