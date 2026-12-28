"""One clock for the camera, physical contacts and sample-aligned sound effects."""

import json
import re
import subprocess
from math import log10

import numpy as np
import soundfile as sf
from scipy import ndimage, signal
from sound_design import DEFAULTS, LEGACY, clip, sound, validate_sound

SR = 48000
SPF = SR // 60


def write(path, data):
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf8"
    )


def pcm(path):
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-protocol_whitelist",
            "file,pipe",
            "-i",
            str(path),
            "-vn",
            "-ac",
            "2",
            "-ar",
            str(SR),
            "-f",
            "f32le",
            "-",
        ]
    )
    return np.frombuffer(raw, "<f4").reshape(-1, 2)


def analyse(audio):
    if len(audio) < SR * 3:
        raise ValueError("Supply at least 3 seconds for tempo estimation")
    mono = signal.resample_poly(audio.mean(axis=1), 1, 4)
    freq, t, st = signal.stft(mono, 12000, nperseg=1024, noverlap=904)
    mag = abs(st)
    bass = np.linalg.norm(mag[freq < 155], axis=0)
    energy = np.linalg.norm(mag, axis=0)
    flux = np.maximum(np.diff(np.log1p(mag * 120), axis=1, prepend=0), 0).sum(axis=0)
    onset = np.maximum(flux - ndimage.median_filter(flux, 41), 0)
    if np.max(onset) < 0.001:
        raise ValueError("Silent input or no measurable transients")
    corr = signal.correlate(onset, onset, method="fft")[len(t) - 1 :]
    lags = np.arange(32, 87)
    votes = (corr[lags] + 0.45 * corr[2 * lags] + 0.18 * corr[3 * lags]) * (
        1 - 0.1 * abs(lags - 50) / 36
    )
    lag = lags[votes.argmax()]
    peaks = signal.find_peaks(onset, distance=16, prominence=np.percentile(onset, 98) * 0.14)[0]
    candidates = np.arange(lag - 1.1, lag + 1.11, 0.05)

    def fold(period):
        bins = np.rint(np.arange(len(onset)) % period).astype(int)
        return ndimage.gaussian_filter1d(np.bincount(bins, weights=onset), 1.9, mode="wrap")

    period = max(candidates, key=lambda p: fold(p).max())
    phase = np.argmax(fold(period))
    hits = np.arange(phase, len(t), period).round().astype(int)
    hits = hits[hits < len(bass)]
    weight = ndimage.maximum_filter1d(bass, 11)[hits]
    bar = int(np.argmax([weight[j::4].mean() if len(weight[j::4]) else 0 for j in range(4)]))
    delta = np.roll(ndimage.uniform_filter1d(bass, 60), -30) - np.roll(
        ndimage.uniform_filter1d(bass, 60), 30
    )
    delta[:60] = delta[-60:] = 0
    strong = signal.find_peaks(delta, distance=185, prominence=max(delta.max() * 0.22, 0.00001))[0]
    changes = strong[np.argsort(delta[strong])[::-1]][:12]
    return {
        "duration": len(audio) / SR,
        "bpm_estimate": round(6000 / period, 3),
        "phase_s": round(phase / 100, 4),
        "pulse_correlation": round(float(corr[lag] / max(corr[0], 0.001)), 3),
        "bar_offset_estimate": bar,
        "drop_candidates_s": (changes / 100).tolist(),
        "onsets_s": (peaks / 100).tolist(),
        "envelope_step_s": 0.1,
        "rms_db": np.round(20 * np.log10(energy[::10].astype(float) + 1e-7), 2).tolist(),
        "bass_db": np.round(20 * np.log10(bass[::10].astype(float) + 1e-7), 2).tolist(),
    }


def clock(root, spec):
    data = {}
    if spec.get("track"):
        data = analyse(pcm(root / spec["track"]))
    bpm = float(spec.get("bpm") or data.get("bpm_estimate", 120))
    if not 40 <= bpm <= 240:
        raise ValueError("Confirm BPM")
    offset = float(spec.get("start_s", 0))
    phase = float(spec.get("phase", (data.get("phase_s", 0) - offset) % (60 / bpm)))
    if phase < 0 or offset < 0:
        raise ValueError("Use nonnegative offsets")

    def at(b):
        if b == 0:
            return 0
        if spec.get("beat_seconds"):
            times = spec["beat_seconds"]
            if b > len(times) - 1:
                raise ValueError("Supply beat_seconds through final beat")
            return round(60 * np.interp(b, np.arange(len(times)), times))
        return round(60 * (phase + 60 * b / bpm))

    n = at(spec["beats"])
    if data and n / 60 + offset > data["duration"] + 0.01:
        raise ValueError("Music ends early. Shorten the beat map or supply a longer bed.")
    beats = [at(j) for j in range(spec["beats"] + 1)]
    if min(np.diff(beats)) < 6:
        raise ValueError("Beat landmarks must increase")
    T = []
    shots = spec["shots"]
    for i, s in enumerate(shots):
        start = at(s["beat"])
        end = at(shots[i + 1]["beat"]) if i + 1 < len(shots) else n
        if end - start < (98 if s["layout"] == "lock" else 61):
            raise ValueError(f"Shot {i + 1} needs more beats")
        contact = at(s["beat"] + s.get("contact_beat", 0.5))
        if not start + 7 <= contact <= end - 31:
            raise ValueError("Place contact after reveal with time to read")
        T.append(
            {
                "frame": start,
                "contact": contact,
                "end": end,
                "hero": round(min(end - 18, max(contact + 18, start + 0.58 * (end - start)))),
                "layout": s["layout"],
                "join": s["join"],
                "title": s["title"],
            }
        )
    off = spec.get(
        "bar_offset",
        (
            data.get("bar_offset_estimate", 0)
            - round((offset + phase - data.get("phase_s", 0)) * bpm / 60)
        )
        % 4,
    )
    g = {
        "fps": 60,
        "frames": n,
        "T": T,
        "bpm": bpm,
        "beat_frames": beats,
        "bar_frames": beats[off::4],
        "two_bar_frames": beats[off::8],
        "start_s": offset,
        "analysis": data,
    }
    write(root / "audio_grid.json", g)
    return g


def db(d):
    return 10 ** (d / 20)


def loudness(path):
    res = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-protocol_whitelist",
            "file,pipe",
            "-i",
            str(path),
            "-vn",
            "-af",
            "loudnorm=I=-14:TP=-1.4:LRA=11:print_format=json",
            "-f",
            "null",
            "-",
        ],
        check=True,
        capture_output=True,
    )
    result = json.loads(
        re.findall(r'\{[^}]*"input_i"[^}]*\}', res.stderr.decode("utf8", "replace"))[-1]
    )
    return {"lufs": float(result["input_i"]), "true_peak": float(result["input_tp"])}


def level(x, target):
    rms = np.sqrt(np.mean(x**2, axis=1))
    active = rms[rms > rms.max() * 0.035]
    if not len(active):
        raise ValueError("Silent track")
    return x * (db(target) / np.sqrt(np.mean(active**2)))


def mix(root, spec, grid):
    out = root / "out"
    size = grid["frames"] * SPF
    validate_sound(spec)
    pack = spec.get("sound_pack", "studio")
    gains = {"sweep": -12, "hit": -8, "tap": -12, "riser": -19, "music": -19, "voice": -16}
    gains.update(spec.get("gains", {}))
    buses = {b: np.zeros((size, 2)) for b in ("sweep", "hit", "tap", "riser")}
    dip = np.zeros(size)
    log = []
    stop = (grid["T"][-1]["frame"] + 32) * SPF

    # One smooth music pocket per large join. Never stack attenuations.
    def add(bus, name, frame, pan, index, trim=0, alias=None):
        overrides = spec.get("effects", {})
        override = overrides.get(name) or overrides.get(alias)
        if override:
            local = (root / override["file"]).resolve()
            if not local.is_relative_to(root.resolve()):
                raise ValueError("Keep custom samples in the project")
            x = clip(local, high=95 if bus == "hit" else 150)
            sources = [override["file"]]
        else:
            x, sources = sound(name, pack, index)
        spot = frame * SPF
        # Follow the camera. The shutter closes symmetrically, the vertical feed stays central.
        u = (np.arange(len(x)) - int(abs(x).argmax())) / SR
        az = pan * np.tanh(u / 0.045) if name == "whip" else np.full(len(x), pan)
        stereo = x[:, None] * np.stack([np.sqrt(1 - az), np.sqrt(1 + az)], axis=1)
        if name == "doors":
            # Reflections widen on departure. The direct signal survives mono fold-down.
            tail = np.zeros_like(x)
            tail[421:] = x[:-421] * 0.17
            stereo += np.stack([tail, -tail], axis=1)
        peak = int(np.argmax(abs(stereo).max(axis=1)))
        start = spot - peak
        if start < 0 or start >= stop:
            raise ValueError("Trim the lead-in of " + name + " to place the transient")
        count = min(len(x), stop - start)
        stereo = stereo[:count].copy()
        if count < len(x):
            fade = min(count - peak - 1, 1600)
            if fade <= 0:
                raise ValueError("Effect falls outside the active portion")
            stereo[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 2
        stereo *= db(gains[bus] + trim) / abs(stereo).max()
        if int(abs(stereo).max(axis=1).argmax()) != peak:
            raise ValueError("Transient moved during trim")
        buses[bus][start : start + count] += stereo
        log.append(
            {
                "name": name,
                "shot": index + 1,
                "source": override or "bundled CC0",
                "files": sources,
                "bus": bus,
                "frame": frame,
                "start_sample": start,
                "peak_sample": peak,
                "peak_ms": round(peak * 1000 / SR, 4),
                "end_sample": start + count,
                "pan": pan,
                "peak_dbfs": round(20 * log10(abs(stereo).max()), 2),
            }
        )

    for j, t in enumerate(grid["T"]):
        shot = spec["shots"][j]
        f = t["frame"]
        join = t["join"]
        if shot.get("mute_sfx"):
            continue
        if shot.get("riser"):
            add("riser", "riser", f - 1, 0, j)
        major = j and (join != "cut" or t["layout"] in ("counter", "type"))
        if major:
            lo = max(0, f * SPF - 9000)
            hi = min(stop, f * SPF + 17600)
            u = (np.arange(lo, hi) - f * SPF) / SR
            dip[lo:hi] = np.maximum(
                dip[lo:hi], 2.35 * np.exp(-((u / np.where(u < 0, 0.068, 0.152)) ** 2))
            )
        if join != "cut":
            add(
                "sweep",
                join,
                f,
                0.58 if join == "whip" else 0,
                j,
                -4 if t["layout"] == "lock" else 0,
            )
        if major and t["layout"] in ("counter", "type", "panel"):
            add("hit", "damped impact", f, 0, j)
        key = shot.get("sfx", "auto")
        if key == "auto":
            key = DEFAULTS.get(t["layout"])
        if key and key != "off":
            pan = shot.get(
                "pan", {"keys": 0.27, "panel": 0.14, "receipt": 0.18}.get(t["layout"], 0)
            )
            add(
                "tap",
                key,
                t["contact"],
                pan,
                j,
                shot.get("sfx_db", 0),
                LEGACY.get(t["layout"]) if shot.get("sfx", "auto") == "auto" else None,
            )
    sfx = sum(buses.values())
    stems = out / "stems"
    stems.mkdir(exist_ok=True)
    for bus, values in buses.items():
        sf.write(stems / (bus + ".wav"), values, SR, subtype="FLOAT")
    sf.write(out / "sfx_only.wav", sfx, SR, subtype="FLOAT")
    voice = np.zeros_like(sfx)
    if spec.get("voice"):
        spoken = level(pcm(root / spec["voice"]), gains["voice"])
        if len(spoken) > stop:
            raise ValueError("Trim voice stem before lockup")
        voice[: len(spoken)] = spoken
        # Phrase islands, 240ms gap bridging, 350ms release. Work at 100 Hz.
        env = np.sqrt(np.mean(voice[: size // 480 * 480].reshape(-1, 960) ** 2, axis=1))
        gate = ndimage.maximum_filter1d((env > db(-39)).astype(float), 25)
        for i in range(1, len(gate)):
            gate[i] = max(gate[i], gate[i - 1] * np.exp(-1 / 14))
        dip = np.maximum(
            dip,
            3.5
            * np.interp(
                np.arange(size) / 480, np.arange(len(gate)), ndimage.gaussian_filter1d(gate, 4)
            ),
        )
    bed = np.zeros_like(sfx)
    if spec.get("track"):
        k = round(grid["start_s"] * SR)
        track = pcm(root / spec["track"])[k : k + size]
        bed[: len(track)] = level(track, gains["music"])
        mid = bed.mean(axis=1)
        side = signal.sosfilt(
            signal.butter(4, 110, fs=SR, btype="high", output="sos"), (bed[:, 0] - bed[:, 1]) / 2
        )
        bed = np.stack((mid + side, mid - side), axis=1)
        bed[:480] *= np.linspace(0, 1, 480)[:, None]
        bed[-12000:] *= np.linspace(1, 0, 12000)[:, None]
        bed *= db(-dip)[:, None]
    sf.write(out / "bed.wav", bed, SR, subtype="FLOAT")
    write(
        out / "cues.json",
        {
            "sound_pack": pack,
            "buses_db": gains,
            "events": log,
            "lock_sample": stop,
            "duck_max_db": float(dip.max()),
            "duck_db_10ms": np.round(dip[::480], 3).tolist(),
        },
    )
    src = bed + voice + sfx
    master = out / "master.wav"
    sf.write(master, src, SR, subtype="FLOAT")
    if not np.any(src):
        raise ValueError("Empty audio. Add a soundtrack or an audible cue")
    report = loudness(master)
    target = -14 if spec.get("track") or spec.get("voice") else -22
    gain = -report["lufs"] + target
    # Static trim plus short lookahead peak control, no automatic music compression.
    ceiling = db(-1.95)
    for _ in range(4):
        raw = src * db(gain)
        env = ndimage.maximum_filter1d(abs(raw).max(axis=1), 961)
        limiter = np.minimum(1, ceiling / (env + 1e-9))
        result = raw * ndimage.uniform_filter1d(limiter, 480)[:, None]
        sf.write(master, result, SR, subtype="PCM_24")
        report = loudness(master)
        if abs(report["lufs"] - target) < 0.16 and report["true_peak"] <= -1.25:
            break
        if report["true_peak"] > -1.25:
            ceiling *= db(-0.5)
        gain += target - report["lufs"]
    active = sfx[:stop]
    mono_peak = float(abs(active.mean(axis=1)).max())
    corr = float(np.corrcoef(active.T)[0, 1]) if np.all(active.std(axis=0) > 0) else None
    report.update(
        sfx_correlation=corr,
        mono_sfx_peak=mono_peak,
        target=target,
        sfx_peak=float(abs(sfx).max()),
        lock_sfx_peak=float(abs(sfx[stop:]).max()),
        limiter_fraction=float((limiter < 0.99).mean()),
    )
    write(out / "mix.json", report)
    if report["sfx_peak"] >= 1 or report["true_peak"] > -1.2 or abs(report["lufs"] - target) > 0.4:
        raise ValueError("Rebalance buses. Inspect out/mix.json")
    return report
