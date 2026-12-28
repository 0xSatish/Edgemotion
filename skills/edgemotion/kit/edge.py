"""Edgemotion production entry point. Stored frames and measurements live in the project."""

import argparse
import json
import shutil
import subprocess
import sys
from itertools import pairwise
from pathlib import Path

import numpy as np
from edit_inspection import inspect
from hooks import board
from music import import_track
from PIL import Image, ImageDraw
from research import capture, verify
from score import analyse, clock, loudness, mix, pcm, write
from sound_design import PACKS, audition
from stage import DEFAULT_FONT, Stage, font

KIT = Path(__file__).resolve().parent


def load(path):
    return json.loads(path.read_text("utf-8-sig"))


def init(root, demo):
    root.mkdir(parents=True, exist_ok=True)
    if any((root / name).exists() for name in ("film.json", "proof.json", "brief.txt")):
        raise ValueError("Choose a new project directory")
    for folder in ["refs", "assets", "out"]:
        (root / folder).mkdir(exist_ok=True)
    spec = load(KIT / "example.json")
    proof = load(KIT / "example-proof.json")
    if not demo:
        spec.update(brand="", slug="", shots=[], palette={}, bpm=None)
        spec.pop("phase")
        proof.update(verified=False, sources=[], story="", evidence=[], sound="", palette_source="")
        proof["hooks"] = {"audience": "", "selected": "", "reason": "", "options": []}
    write(root / "film.json", spec)
    write(root / "proof.json", proof)
    (root / "brief.txt").write_text(
        (KIT / "example-brief.txt").read_text("utf8") if demo else "", encoding="utf8"
    )


def forge(root):
    dest = root / "rig.npz"
    script = KIT / "forge.py"
    if dest.exists() and dest.stat().st_mtime >= script.stat().st_mtime:
        return
    import importlib.util

    if importlib.util.find_spec("bpy"):
        command = [sys.executable, str(script)]
    elif shutil.which("blender"):
        command = [
            "blender",
            "-b",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "-P",
            str(script),
            "--",
        ]
    else:
        raise RuntimeError("Install bpy in this environment or put Blender on PATH")
    subprocess.run([*command, str(dest)], check=True)


def sheet(root, stage, grid):
    out = root / "out"
    stills = out / "stills"
    stills.mkdir(exist_ok=True)
    cols = 2 if len(grid["T"]) <= 10 else 3
    w, h = 768, 432
    img = Image.new(
        "RGB",
        (cols * (w + 22) + 22, ((len(grid["T"]) + cols - 1) // cols) * (h + 63) + 22),
        "#16171a",
    )
    draw = ImageDraw.Draw(img)
    for i, event in enumerate(grid["T"]):
        n = event["hero"]
        hero = stage.frame_at(n)
        hero.save(stills / f"{i + 1:02d}-{event['layout']}.png")
        x, y = 22 + (i % cols) * (w + 22), 22 + i // cols * (h + 63)
        img.paste(hero.resize((w, h), Image.Resampling.LANCZOS), (x, y))
        label = f"{i + 1:02d}   /   {n / 60:.2f}s     {event['title'].replace(chr(10), ' ')}"
        draw.text((x, y + h + 10), label, "#eceef0", font(DEFAULT_FONT, 24, 510))
    img.save(out / "sheet.png")


def joins(root, stage, grid):
    for i, t in enumerate(grid["T"][1:]):
        # All frames from 12f before to 19f after, including peak occlusion.
        strip = Image.new("RGB", (8 * 320, 4 * 180))
        for j in range(32):
            frame = stage.frame_at(t["frame"] + j - 12)
            strip.paste(frame.resize((320, 180)), (320 * (j % 8), 180 * (j // 8)))
        strip.save(root / "out" / f"join-{i + 1:02d}-{t['join']}.png")


def movie(root, stage, grid, preview):
    out = root / "out"
    dest = out / ("preview.mp4" if preview else stage.spec["slug"] + "-1080p60.mp4")
    tmp = dest.with_suffix(".partial.mp4")
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{stage.w}x{stage.h}",
        "-r",
        "60",
        "-i",
        "pipe:0",
        "-i",
        str(out / "master.wav"),
        "-vf",
        "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-c:v",
        "libx264",
        "-profile:v",
        "high",
        "-preset",
        "veryfast" if preview else "fast",
        "-crf",
        "19" if preview else "16",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-movflags",
        "+faststart",
        "-c:a",
        "aac",
        "-b:a",
        "320k",
        "-ar",
        "48000",
        str(tmp),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as job:
        for f in range(grid["frames"]):
            job.stdin.write(stage.frame_at(f).tobytes())
        job.stdin.close()
        if job.wait():
            raise RuntimeError("FFmpeg failed")
    tmp.replace(dest)
    return dest


def check(root, spec, grid, path):
    streams = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)]
        )
    )["streams"]
    video, audio = streams[:2]
    report = dict(
        file=path.name,
        width=video["width"],
        height=video["height"],
        fps=video["avg_frame_rate"],
        profile=video["profile"],
        colors=video["color_space"],
        audio=audio["codec_name"],
        sample_rate=audio["sample_rate"],
        channels=audio["channels"],
        **loudness(path),
    )
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        str(path),
        "-vf",
        "scale=192:108:flags=area",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "gray",
        "-",
    ]
    frames = np.frombuffer(subprocess.check_output(cmd), dtype="uint8").reshape(-1, 192 * 108)
    idx = grid["T"][-1]["frame"] + 32
    diff = np.array([np.abs(b.astype("int16") - a).mean() for a, b in pairwise(frames)])
    report.update(
        frames=len(frames),
        static_lock_excluded_after=idx,
        identical_pairs=int(np.sum(diff[:idx] == 0)),
        low_motion_pct=round(float(np.mean(diff[:idx] < 0.12) * 100), 2),
        low_motion_ranges=[
            [int(v[0]), int(v[-1] + 1)]
            for v in np.split(
                np.where(diff[:idx] < 0.12)[0],
                np.where(np.diff(np.where(diff[:idx] < 0.12)[0]) > 1)[0] + 1,
            )
            if len(v) >= 10
        ],
    )
    target = load(root / "out" / "mix.json")["target"]
    report["pass_format"] = all(
        [
            report["frames"] == grid["frames"],
            report["fps"] == "60/1",
            report["sample_rate"] == "48000",
            report["channels"] == 2,
            report["audio"] == "aac",
            report["profile"] == "High",
            report["colors"] == "bt709",
            (report["width"], report["height"])
            == ((960, 540) if path.name == "preview.mp4" else (1920, 1080)),
            abs(report["lufs"] - target) <= 0.4,
            report["true_peak"] <= -1,
        ]
    )
    report["review_motion"] = bool(report["identical_pairs"] or report["low_motion_pct"] >= 10)
    write(root / "out" / ("preview.json" if path.name == "preview.mp4" else "qa.json"), report)
    print(report)
    if not report["pass_format"]:
        raise ValueError("Encoded QA failed")


def rescore(root, spec, grid, media):
    """Replace audio on a frame-locked Edgemotion export, preserving every video packet."""
    if not media or len(media) != 1 or not Path(media[0]).is_file():
        raise ValueError("Supply one local picture lock with --media")
    src = Path(media[0]).resolve()
    out = root / "out"
    dest = out / (spec["slug"] + "-rescore.mp4")
    if src == dest.resolve():
        raise ValueError("Use a separate source file")
    meta = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-protocol_whitelist",
                "file,pipe",
                "-select_streams",
                "v:0",
                "-show_streams",
                "-of",
                "json",
                str(src),
            ]
        )
    )["streams"][0]
    if not (
        meta.get("avg_frame_rate") == "60/1"
        and int(meta.get("nb_frames", 0)) == grid["frames"]
        and meta.get("width") == 1920
        and meta.get("height") == 1080
        and meta.get("codec_name") == "h264"
        and meta.get("profile") == "High"
        and meta.get("color_space") == "bt709"
    ):
        raise ValueError("Expected an Edgemotion 1080p60 export with the same frame count")
    mix(root, spec, grid)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-protocol_whitelist",
            "file,pipe",
            "-i",
            str(src),
            "-i",
            str(out / "master.wav"),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "320k",
            "-movflags",
            "+faststart",
            str(dest),
        ],
        check=True,
    )
    check(root, spec, grid, dest)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "command",
        choices=[
            "new",
            "research",
            "inspect-edit",
            "music",
            "analyse",
            "prepare",
            "hooks",
            "sheet",
            "still",
            "joins",
            "audition",
            "mix",
            "rescore",
            "preview",
            "render",
            "check",
            "all",
        ],
    )
    cli.add_argument("project", type=Path)
    cli.add_argument("--demo", action="store_true")
    cli.add_argument("--url", action="append", default=[])
    cli.add_argument("--image", type=Path, action="append", default=[])
    cli.add_argument("--query")
    cli.add_argument(
        "--trends",
        metavar="PLATFORM_REGION",
        help="Research public trend metadata, no audio downloads",
    )
    cli.add_argument("--frame", type=int, default=0)
    cli.add_argument("--media", action="append")
    cli.add_argument("--rights", choices=["supplied", "authorized-library", "original"])
    cli.add_argument("--turn", type=float)
    cli.add_argument("--pack", choices=PACKS)
    args = cli.parse_args()
    root, cmd = args.project.resolve(), args.command
    if cmd == "new":
        return init(root, args.demo)
    if cmd == "inspect-edit":
        return inspect(root, args.media)
    if cmd == "research":
        searches = [args.query] if args.query else []
        if args.trends:
            from datetime import date

            now = date.today().strftime("%B %Y")
            searches.extend(
                [
                    f"{args.trends} {now} trending sounds product launch short video official chart",
                    f"{args.trends} product motion design foley sound effects recording CC0 commercial",
                ]
            )
        if not (args.trends or args.query or args.url or args.image):
            cli.error("Provide sources, a public search query or a trend market")
        return capture(root, args.url, args.image, searches)
    spec, proof = load(root / "film.json"), load(root / "proof.json")
    if cmd == "music":
        return print(import_track(root, spec, args.media, args.rights, args.turn))
    if cmd == "audition":
        name = args.pack or spec.get("sound_pack", "studio")
        print(len(audition(root / "out", name)), "effects in", name)
        return
    if cmd == "analyse":
        if spec.get("track_rights") not in ("authorized-library", "supplied", "original"):
            raise ValueError("Set the local audio provenance first")
        track = (root / spec["track"]).resolve()
        if not track.is_relative_to(root):
            raise ValueError("Keep music in the project")
        return write(root / "analysis.json", analyse(pcm(track)))
    verify(root, spec, proof)
    grid = clock(root, spec)
    if cmd == "rescore":
        return rescore(root, spec, grid, args.media)
    if cmd == "check":
        return check(root, spec, grid, root / "out" / (spec["slug"] + "-1080p60.mp4"))
    if cmd == "mix":
        return print(mix(root, spec, grid))
    forge(root)
    if cmd == "prepare":
        return
    if cmd == "hooks":
        return board(root, spec, proof, grid)
    stage = Stage(root, spec, grid, 960 if cmd in ("preview", "joins") else 1920)
    if cmd in ("sheet", "all"):
        sheet(root, stage, grid)
    if cmd in ("joins", "all"):
        joins(root, stage, grid)
    if cmd == "still":
        if not 0 <= args.frame < grid["frames"]:
            raise ValueError("Frame outside timeline")
        stage.frame_at(args.frame).save(root / "out" / f"frame-{args.frame:05d}.png")
    if cmd in ("preview", "render", "all"):
        print(mix(root, spec, grid), flush=True)
        dest = movie(root, stage, grid, cmd == "preview")
        check(root, spec, grid, dest)


if __name__ == "__main__":
    main()
