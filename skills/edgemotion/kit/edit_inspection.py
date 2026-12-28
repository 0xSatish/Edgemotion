"""Measure a supplied short edit without writing out its media or trusting a transcript."""

import json
import subprocess
from pathlib import Path

import numpy as np
from research import digest
from scipy import signal
from score import write


def compare(motion, attacks):
    """Pick local peaks and measure signed offsets. No causal attribution."""
    indices = signal.find_peaks(
        motion, distance=10, prominence=max(0.65, np.percentile(motion, 78))
    )[0]
    cues = []
    for i in indices:
        local = attacks[np.abs(attacks - i) <= 9]
        closest = int(local[np.argmin(np.abs(local - i))]) if len(local) else None
        cues.append(
            {
                "frame": int(i),
                "seconds": round(i / 60, 4),
                "change": round(float(motion[i]), 2),
                "nearby_attack": closest,
                "offset_ms": round((closest - i) * 1000 / 60, 2) if closest is not None else None,
            }
        )
    return cues


def inspect(root, media):
    if not media or len(media) != 1 or not Path(media[0]).is_file():
        raise ValueError("Supply a single local reference clip with --media")
    path = Path(media[0]).resolve()
    safe = ["-v", "error", "-protocol_whitelist", "file,pipe"]
    meta = json.loads(
        subprocess.check_output(
            ["ffprobe", *safe, "-show_streams", "-show_format", "-of", "json", str(path)]
        )
    )
    duration = float(meta["format"].get("duration", 0))
    if not 0 < duration <= 120:
        raise ValueError("Use a local excerpt up to 120 seconds")
    streams = meta["streams"]
    v = next(s for s in streams if s["codec_type"] == "video")
    a = next((s for s in streams if s["codec_type"] == "audio"), None)
    cmd = ["ffmpeg", *safe, "-i", str(path), "-t", "120"]
    raw = subprocess.check_output(
        [
            *cmd,
            "-map",
            "0:v:0",
            "-vf",
            "fps=60,scale=96:54:flags=area",
            "-pix_fmt",
            "gray",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    frames = np.frombuffer(raw, "u1").reshape(-1, 96 * 54)
    if len(frames) < 3:
        raise ValueError("Too few video frames")
    motion = np.r_[0.0, np.abs(np.diff(frames.astype("i2"), axis=0)).mean(axis=1)]
    attacks = np.array([], dtype=int)
    if a:
        raw = subprocess.check_output(
            [*cmd, "-map", "0:a:0", "-ac", "1", "-ar", "12000", "-f", "f32le", "-"]
        )
        x = np.frombuffer(raw, "<f4")
        if len(x) >= 600:
            _, _, bins = signal.stft(x, 12000, nperseg=600, noverlap=400)
            flux = np.maximum(np.diff(np.log1p(150 * abs(bins)), axis=1), 0).sum(axis=0)
            delta = float(a.get("start_time", 0)) - float(v.get("start_time", 0))
            attacks = (
                signal.find_peaks(
                    flux, distance=4, prominence=max(0.1, np.percentile(flux, 90) * 0.65)
                )[0]
                + 1
                + round(60 * delta)
            )
    result = {
        "source": path.name,
        "sha256": digest(path),
        "duration_s": duration,
        "source_fps": v["avg_frame_rate"],
        "analysis_fps": 60,
        "has_audio": bool(a),
        "attack_frames": attacks.tolist(),
        "events": compare(motion, attacks),
        "limitation": "Motion and broadband attacks are measured. Cuts, music beats, speech and effects cannot be disambiguated from a finished mix alone.",
    }
    dest = root / "refs" / ("edit-" + result["sha256"][:12] + ".json")
    write(dest, result)
    print(dest, len(result["events"]), "motion peaks")
    return result
