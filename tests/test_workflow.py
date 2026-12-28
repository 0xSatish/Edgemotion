"""Offline regression tests. The noise calibration signal contains no music."""

import copy
import shutil
import sys
import unittest
from pathlib import Path
from subprocess import CompletedProcess
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
import soundfile as sf

KIT = Path(__file__).resolve().parents[1] / "skills" / "edgemotion" / "kit"
sys.path.insert(0, str(KIT))
from edge import init, load
from research import capture, digest, public, verify
from score import SPF, SR, clock, mix


class Workflow(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        init(self.root, True)
        self.s = load(self.root / "film.json")
        self.p = load(self.root / "proof.json")

    def test_no_empty_briefs_or_private_urls(self):
        verify(self.root, self.s, self.p)
        self.p["verified"] = False
        with self.assertRaises(ValueError):
            verify(self.root, self.s, self.p)
        with self.assertRaises(ValueError):
            public("http://127.0.0.1/private")
        with self.assertRaises(ValueError):
            init(self.root, True)

    def test_drift_and_layout(self):
        for key, value in [("ink", "#555555"), ("accent", "#abadca")]:
            bad = copy.deepcopy(self.s)
            bad["palette"][key] = value
            with self.assertRaises(ValueError):
                verify(self.root, bad, self.p)
        self.s["shots"][1]["layout"] = "keys"
        with self.assertRaises(ValueError):
            verify(self.root, self.s, self.p)

    def test_no_retry_on_rate_limit(self):
        response = CompletedProcess([], 1, b'{"ok":false,"error":{"code":"RATE_LIMITED"}}')
        with (
            patch("research.shutil.which", return_value="agent-reach"),
            patch("research.subprocess.run", return_value=response) as run,
        ):
            capture(self.root, [], [], ["one", "two"])
            self.assertEqual(run.call_count, 1)
        rows = load(self.root / "refs" / "index.json")
        self.assertIn("Skipped after RATE_LIMITED", rows[-1]["failed"])

    def test_source_link_required(self):
        brief = self.root / "brief.txt"
        brief.write_text(brief.read_text() + " https://example.org")
        with self.assertRaises(ValueError):
            verify(self.root, self.s, self.p)

    def test_grid(self):
        self.s["beat_seconds"] = [b * 0.52 for b in range(33)]
        g = clock(self.root, self.s)
        self.assertEqual(g["T"][1]["frame"], 94)
        self.assertEqual(g["frames"], 998)
        self.s["shots"][1]["beat"] = 0.5
        with self.assertRaises(ValueError):
            clock(self.root, self.s)

    def test_bank(self):
        bank = KIT / "foley"
        for k, v in load(bank / "sources.json")["sha256"].items():
            self.assertEqual(digest(bank / k), v)

    @unittest.skipUnless(shutil.which("ffmpeg"), "needs FFmpeg")
    def test_analysis_mix(self):
        rng = np.random.default_rng(2)
        noise = rng.normal(0, 0.015, SR * 17)
        for i in range(34):
            k = i * SR // 2
            noise[k : k + 1200] += rng.normal(0, 0.12, 1200) * np.hanning(1200)
        sf.write(self.root / "calibration.wav", noise, SR)
        self.s.update(track="calibration.wav", track_rights="original", bpm=None)
        g = clock(self.root, self.s)
        self.assertAlmostEqual(g["bpm"], 120, delta=0.6)
        r = mix(self.root, self.s, g)
        print("Calibration", g["bpm"], r)
        self.assertAlmostEqual(r["lufs"], -14, delta=0.4)
        self.assertLessEqual(r["true_peak"], -1.2)
        self.assertEqual(r["lock_sfx_peak"], 0)
        log = load(self.root / "out" / "cues.json")
        self.assertLessEqual(log["duck_max_db"], 2.36)
        for e in log["events"]:
            self.assertEqual(e["start_sample"] + e["peak_sample"], e["frame"] * SPF)
        self.assertEqual(log["duck_db_10ms"][25], 0)
        self.assertAlmostEqual(log["duck_db_10ms"][150], 2.35, delta=0.1)


if __name__ == "__main__":
    unittest.main()
