"""Edit sounds as gestures. Each recipe resolves to one measured stereo contact."""

import json
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

BANK = Path(__file__).parent / "foley"
SR = 48000
CATALOG = json.loads((BANK / "ui/sources.json").read_text("utf8"))["sha256"]
PACKS = sorted({s.split("/")[0] for s in CATALOG})
ACTIONS = sorted({Path(s).stem for s in CATALOG})
PHYSICAL = sorted(json.loads((BANK / "sources.json").read_text("utf8"))["sha256"])
DEFAULTS = {
    "keys": "press",
    "counter": "ratchet",
    "pair": "detent",
    "panel": "confirm",
    "receipt": "paper",
}
LEGACY = {
    "keys": "switch_01",
    "counter": "door_04",
    "pair": "switch_02",
    "panel": "glass_04",
    "receipt": "air_03",
}
RECIPES = (
    "ratchet",
    "paper",
    "whip",
    "feed",
    "doors",
    "damped impact",
    "riser",
    "detent",
    "confirm",
)
SUPPORTED = set(ACTIONS) | set(RECIPES) | {Path(n).stem for n in PHYSICAL}


def validate_sound(spec):
    if spec.get("sound_pack", "studio") not in PACKS:
        raise ValueError("Choose one of " + ", ".join(PACKS))
    for shot in spec["shots"]:
        key = shot.get("sfx", "auto")
        if key not in SUPPORTED | {"auto", "off"} | set(spec.get("effects", {})):
            raise ValueError("Unknown contact sound " + str(key))
        if not -1 <= shot.get("pan", 0) <= 1 or not -24 <= shot.get("sfx_db", 0) <= 6:
            raise ValueError("Invalid pan or sfx_db")
        if shot["layout"] == "lock" and key not in {"auto", "off"}:
            raise ValueError("Reserve the final hold for music")
        if shot.get("riser") and (shot["beat"] == 0 or shot["layout"] == "lock"):
            raise ValueError("Place the riser on a middle reveal")


def unit(x):
    peak = np.max(abs(x))
    if not np.isfinite(peak) or peak < 1e-8:
        raise ValueError("Empty or invalid sound effect")
    return x / peak


def clip(path, speed=1, high=130, low=9300):
    x, rate = sf.read(path, always_2d=True)
    if not 0.03 <= len(x) / rate <= 4:
        raise ValueError("Use a 30ms to 4s effect")
    # Keep natural decay. Pad the resampler's boundaries to avoid a circular splice.
    count = round(len(x) * SR / (rate * speed))
    x = signal.resample(np.pad(x.mean(1), (96, 96)), count + round(192 * SR / (rate * speed)))
    start = round(96 * SR / (rate * speed))
    x = x[start : start + count]
    x = signal.sosfilt(signal.butter(3, [high, low], fs=SR, btype="bandpass", output="sos"), x)
    x[:48] *= np.linspace(0, 1, 48) ** 2
    n = min(720, len(x) // 4)
    x[-n:] *= np.linspace(1, 0, n) ** 2
    return unit(x)


def layer(*parts):
    """Position the accents relative to the dominant transient, not file heads."""
    offsets = [round(ms * SR / 1000) - int(abs(x).argmax()) for x, ms, _ in parts]
    earliest = min(offsets)
    y = np.zeros(max(a + len(part[0]) for a, part in zip(offsets, parts)) - earliest)
    for (x, _, gain), a in zip(parts, offsets):
        y[a - earliest : a - earliest + len(x)] += x * 10 ** (gain / 20)
    return unit(y)


def sound(name, pack, variant=0):
    sources = []

    def take(key, speed=1, high=150, low=9500):
        if key in ACTIONS:
            path = BANK / "ui" / pack / (key + ".ogg")
        elif key + ".ogg" in PHYSICAL:
            path = BANK / (key + ".ogg")
        else:
            raise ValueError("Unknown sound " + key)
        sources.append(path.relative_to(BANK).as_posix())
        return clip(path, speed, high, low)

    def transient(x, decay):
        t = (np.arange(len(x)) - abs(x).argmax()) / SR
        return unit(x * np.exp(-np.abs(t) / np.where(t < 0, 0.007, decay)))

    speed = (1.0, 0.965, 1.04, 0.985)[variant % 4]
    if name in ("whip", "feed", "doors", "riser"):
        # Different bandwidth, approach length and release for each camera move.
        frequency, before, after, lo, hi = {
            "whip": (0.70, 0.128, 0.119, 440, 7600),
            "feed": (0.53, 0.107, 0.164, 285, 4300),
            "doors": (0.42, 0.19, 0.259, 175, 3500),
            "riser": (0.56, 0.66, 0.045, 250, 5300),
        }[name]
        air = take("air_02", frequency * speed, lo, hi)
        a, b = round(before * SR), round(after * SR)
        start = max(0, min(len(air) - a - b, int(abs(air).argmax()) - a))
        u = np.arange(-a, b) / SR
        # A broad moving band makes the air gather, pass the lens, then lose top end.
        noise = np.random.default_rng(132 + variant).normal(size=len(u))

        def band(center):
            filtered = signal.sosfilt(
                signal.butter(
                    2, [0.58 * center, 1.55 * center], btype="bandpass", fs=SR, output="sos"
                ),
                noise,
            )
            return unit(filtered)

        phase = np.clip((u + before) / (before + after), 0, 1)
        upper = band(1860 if name == "whip" else 1180)
        lower = band(345 if name == "feed" else 204)
        sweep = (1 - phase) * upper + phase * lower
        envelope = np.exp(-((u / np.where(u < 0, before, after)) ** 2) * 5)
        wind = unit((sweep + 0.28 * unit(air[start : start + a + b])) * envelope)
        if name == "riser":
            y = unit(
                (lower * (1 - phase) + upper * phase + 0.4 * wind)
                * np.exp(-abs(u) * np.where(u < 0, 4 / before, 9 / after))
            )
        elif name == "doors":
            y = layer(
                (wind, 0, 0),
                (transient(take("lock", speed, 115, 4100), 0.027), 0, -6),
                (take("door_04", 0.7, 320, 5600), 0, -8),
            )
        elif name == "feed":
            y = layer((wind, 0, 0), (take("air_03", 0.67, 400, 4900), 0, -7))
        else:
            y = wind
        y[:300] *= np.linspace(0, 1, 300) ** 2
        y[-450:] *= np.linspace(1, 0, 450) ** 2
    elif name == "damped impact":
        body = take("wood_hit_02" if variant % 2 else "door_01", 0.94, 95, 2400)
        edge = transient(take("drop", speed, 105, 2800), 0.039)
        y = layer((body, 0, 0), (edge, 3, -8), (take("hit_01", 1.17, 420, 5500), -2, -11))
    elif name == "ratchet":
        y = layer(
            (take("door_04", speed, 240, 5200), -48, -8),
            (transient(take("snap", speed), 0.012), 0, -8),
            (take("switch_02", 1.03, 350, 6300), 0, 0),
        )
    elif name == "paper":
        y = layer((take("air_03", 0.81, 460, 5300), -31, -5), (take("switch_01", 1.22), 0, 0))
    elif name in ("press", "detent", "confirm"):
        key = {"press": "switch_01", "detent": "switch_02", "confirm": "door_04"}[name]
        texture = {"press": "press", "detent": "lock", "confirm": "select"}[name]
        y = layer(
            (transient(take(texture, speed), 0.012), 0, -7),
            (transient(take(key, 1.06 * speed, 250, 6900), 0.021), 0, 0),
        )
    else:
        y = take(name, speed)
    # Make repeat contacts similar in loudness, especially for long resonant tails.
    y = unit(y)
    return y, sources


def audition(out, pack):
    """Write a dry indexed reel. No music or synthetic test tone."""
    parts = []
    index = []
    n = 0
    for key in (*RECIPES, *ACTIONS, *(Path(s).stem for s in PHYSICAL)):
        x, sources = sound(key, pack)
        index.append(
            {
                "name": key,
                "start_s": round(n / SR, 4),
                "peak_ms": round(abs(x).argmax() * 1000 / SR, 3),
                "duration_ms": round(len(x) * 1000 / SR, 3),
                "files": sources,
            }
        )
        parts.extend([x * 0.4, np.zeros(12960)])
        n += len(x) + 12960
    sf.write(out / f"audition-{pack}.wav", np.concatenate(parts), SR, subtype="PCM_24")
    (out / f"audition-{pack}.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf8")
    return index
