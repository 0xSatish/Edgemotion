"""Small offline tests for editorial and audio decisions."""

import copy
import shutil
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import soundfile as sf

KIT = Path(__file__).resolve().parents[1] / "skills" / "edgemotion" / "kit"
sys.path.insert(0, str(KIT))

from edge import init, load
from edit_inspection import compare
from hooks import check_hooks
from music import import_track
from research import digest
from score import SR
from sound_design import BANK, CATALOG, PACKS, audition, sound, validate_sound


class Production(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        init(self.root, True)
        self.spec = load(self.root / "film.json")
        self.proof = load(self.root / "proof.json")

    def test_competing_openings(self):
        self.assertEqual(3, len(check_hooks(self.spec, self.proof)))
        variants = self.proof["hooks"]["options"]
        variants[1]["opening"]["title"] = variants[0]["opening"]["title"]
        with self.assertRaises(ValueError):
            check_hooks(self.spec, self.proof)

    def test_source_and_payoff(self):
        for key, val in [("proof_shot", 8), ("source", "unreviewed.txt")]:
            proof = copy.deepcopy(self.proof)
            proof["hooks"]["options"][0][key] = val
            with self.assertRaises(ValueError):
                check_hooks(self.spec, proof)

    def test_winner_is_on_screen(self):
        self.spec["shots"][0]["title"] = "Different promise"
        with self.assertRaises(ValueError):
            check_hooks(self.spec, self.proof)

    def test_assets_and_recipes(self):
        self.assertEqual(96, len(CATALOG))
        for path, h in CATALOG.items():
            self.assertEqual(digest(BANK / "ui" / path), h)
        for pack in PACKS:
            cues = audition(self.root, pack)
            self.assertEqual(len(cues), 35)
            x, _ = sf.read(self.root / f"audition-{pack}.wav")
            self.assertTrue(np.isfinite(x).all())
            self.assertLess(abs(x).max(), 1)
            for cue in cues:
                self.assertTrue(0 <= cue["peak_ms"] < cue["duration_ms"])
        a, _ = sound("whip", "studio")
        b, _ = sound("whip", "studio")
        np.testing.assert_array_equal(a, b)

    def test_silent_hold(self):
        self.spec["shots"][-1]["sfx"] = "press"
        with self.assertRaises(ValueError):
            validate_sound(self.spec)

    def test_offset_signs(self):
        motion = np.zeros(90)
        motion[[10, 40, 70]] = [15, 20, 25]
        rows = compare(motion, np.array([7, 42]))
        self.assertEqual([-50.0, 33.33, None], [r["offset_ms"] for r in rows])

    def test_no_remote_music(self):
        with self.assertRaises(ValueError):
            import_track(self.root, self.spec, ["https://example.org/music.wav"], "supplied")
        with self.assertRaises(ValueError):
            import_track(self.root, self.spec, [], "unknown")

    @unittest.skipUnless(shutil.which("ffmpeg"), "needs ffmpeg")
    def test_select_long_enough_bed(self):
        # Non-musical pulse calibration fixture.
        rng = np.random.default_rng(14)
        x = rng.normal(0, 0.006, SR * 17)
        for k in range(0, len(x), SR // 2):
            x[k : k + 1500] += rng.normal(0, 0.14, 1500) * np.hanning(1500)
        files = [self.root / "short.wav", self.root / "long.wav"]
        for p, y in zip(files, [x[: 4 * SR], x]):
            sf.write(p, y, SR)
        selected = import_track(self.root, self.spec, files, "supplied")
        self.assertEqual(selected["name"], "long.wav")
        self.assertEqual(sf.info(self.root / self.spec["track"]).channels, 2)
        self.assertAlmostEqual(self.spec["bpm"], 120, delta=0.6)
