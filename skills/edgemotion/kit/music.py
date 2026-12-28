"""Choose a beat-compatible bed among explicitly supplied local files."""

import hashlib
import subprocess
from pathlib import Path

import soundfile as sf
from score import SR, analyse, pcm, write


def import_track(root, spec, media, rights, turn=None):
    if rights not in ("supplied", "authorized-library", "original"):
        raise ValueError("Declare --rights supplied, authorized-library or original")
    if not media:
        raise ValueError("Supply at least one local --media path")
    if turn is not None and not 0 < turn < spec["beats"]:
        raise ValueError("Place the turn inside the film in beats")
    choices = []
    best = None
    for item in media:
        src = Path(item)
        if "://" in str(item) or str(item).startswith(("//", "\\\\")) or not src.is_file():
            raise ValueError("Use an uploaded file or an authorized local export")
        if src.suffix.lower() not in {
            ".mp4",
            ".mov",
            ".webm",
            ".mkv",
            ".mp3",
            ".flac",
            ".wav",
            ".ogg",
            ".m4a",
            ".aac",
            ".aiff",
        }:
            raise ValueError("Expected a local audio or video file")
        try:
            stereo = pcm(src.resolve())
            info = analyse(stereo)
        except (ValueError, subprocess.CalledProcessError) as exc:
            choices.append({"name": src.name, "error": str(exc)[:150]})
            continue
        tempo = info["bpm_estimate"]
        if spec.get("bpm"):
            tempo = min(
                [x for x in (tempo * 0.5, tempo, tempo * 2) if 40 <= x <= 240],
                key=lambda x: abs(x - spec["bpm"]),
            )
        beat = 60 / tempo
        # Prefer a phrase that contains the whole edit and meets the desired turn.
        options = [(0.0, info["phase_s"] % beat)]
        if turn:
            for peak in info["drop_candidates_s"]:
                offset = peak - turn * beat
                if offset >= 0:
                    options.append((offset, 0.0))
        rank = []
        for start, phase in options:
            length = phase + spec["beats"] * beat
            if start + round(length * 60) / 60 > info["duration"] + 0.00001:
                continue
            distance = (
                min(
                    [abs(t - (start + phase + turn * beat)) for t in info["drop_candidates_s"]],
                    default=beat,
                )
                if turn
                else 0
            )
            error = abs(tempo - float(spec.get("bpm") or tempo)) / tempo
            cost = error + min(distance / beat, 1) * 0.4 - 0.2 * info["pulse_correlation"]
            rank.append((cost, start, phase))
        row = {
            "name": src.name,
            "duration_s": info["duration"],
            "bpm_estimate": info["bpm_estimate"],
            "chosen_pulse": tempo,
        }
        choices.append(row)
        if not rank:
            row["error"] = "Too short for this beat count"
            continue
        cost, start, phase = min(rank)
        row.update(cost=round(cost, 5), start_s=start, phase=phase)
        if best is None or cost < best[0]:
            best = (cost, row, stereo, info)
    if best is None:
        write(root / "music-candidates.json", choices)
        raise ValueError(
            "No usable music. Check music-candidates.json. Trim the shot plan if needed."
        )
    _, row, audio, info = best
    key = hashlib.sha256(audio.tobytes()).hexdigest()[:16]
    path = root / "assets" / ("bed-" + key + ".wav")
    sf.write(path, audio, SR, subtype="FLOAT")
    spec.update(
        track=path.relative_to(root).as_posix(),
        track_rights=rights,
        bpm=row["chosen_pulse"],
        phase=row["phase"],
        start_s=row["start_s"],
    )
    # A different clock invalidates timing overrides on the old source.
    for field in ("beat_seconds", "bar_offset"):
        spec.pop(field, None)
    write(
        root / "music-candidates.json",
        {"selected": row["name"], "turn_beat": turn, "candidates": choices},
    )
    write(root / "analysis.json", info)
    write(root / "film.json", spec)
    return row
