"""Run SHOTFOIL_TEST_CUT=1 for the compiler → plate → recut integration test."""
from argparse import Namespace
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from rushes import motion, planner, project, render

CLI = Path(__file__).resolve().parents[1] / "rushes.py"


def sheet():
    return {"fps": 24, "aspect": "16:9", "seconds": 3, "beats": [
        {"start": 0, "end": 23, "source_start": 48},
        {"start": 24, "end": 47, "source_start": 0, "transition": "dip"},
        {"start": 48, "end": 71, "source_start": 24, "overlay": "Re-entry · 归潮"},
    ]}


class MotionTests(unittest.TestCase):
    def test_plan_compatibility(self):
        raw = planner.plan(project.DEMO, project.DEMO_DETAIL, "Dawn → Eclipse → Dusk", 6, "16:9")
        normalized = motion.validate(raw)
        self.assertNotIn("overlay", raw["beats"][0])
        self.assertEqual(motion.validate(normalized), normalized)
        for a, b in zip(raw["beats"], normalized["beats"]):
            self.assertEqual(a["action"], b["action"])
            self.assertEqual(a["start"], b["source_start"])
            self.assertEqual(b["transition"], "cut")

    def test_exact_export_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = Namespace(plan=root/"plan.json", out=root/"one", plate=None)
            args.plan.write_text(json.dumps(sheet()), encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                motion.run(args)
                with self.assertRaises(ValueError):
                    motion.run(args)
                args.out = root / "two"
                motion.run(args)
            for f in ("plan.json", "cut.edl", "captions.srt"):
                self.assertEqual((root/"one"/f).read_bytes(), (root/"two"/f).read_bytes())
            edl = (args.out / "cut.edl").read_text(encoding="utf-8")
            self.assertIn("00:00:02:00 00:00:03:00 00:00:00:00 00:00:01:00", edl)
            self.assertIn("DIP TO BLACK", edl)
            srt = (args.out / "captions.srt").read_text(encoding="utf-8")
            self.assertEqual(srt, "1\n00:00:02,000 --> 00:00:03,000\nRe-entry · 归潮\n\n")
            self.assertFalse((args.out / "cut.mp4").exists())

    def test_reject_bad_timing_and_markup(self):
        for change in ({"start": 23}, {"start": 25}, {"start": 24.0}, {"end": 20},
                       {"transition": "zoom"}, {"source_start": -1}, {"source_start": False},
                       {"source_start": 2879}, {"overlay": "A\nB"}, {"overlay": "{tag}"},
                       {"overlay": "<tag>"}, {"overlay": "bad\\path"}, {"overlay": "a"*81}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                doc = sheet()
                doc["beats"][1].update(change)
                motion.validate(doc)
        doc = sheet()
        doc["beats"][0]["end"] = 1
        doc["beats"][1]["start"] = 2
        with self.assertRaisesRegex(ValueError, "at least 4"):
            motion.validate(doc)
        for change in ({"fps": 25}, {"seconds": 4}, {"beats": []}, {"aspect": "auto"}):
            with self.assertRaises(ValueError):
                motion.validate({**sheet(), **change})

    def test_reject_duplicate_keys_and_bad_plate_path(self):
        with self.assertRaises(ValueError):
            motion._unique([("fps", 24), ("fps", 25)])
        with self.assertRaises(ValueError):
            motion._probe(Path("https://example.invalid/plate.mp4"), "16:9")


@unittest.skipUnless(os.getenv("SHOTFOIL_TEST_CUT") == "1", "set SHOTFOIL_TEST_CUT=1 to render demo")
class MovieTests(unittest.TestCase):
    def test_renderer_rec709_samples(self):
        # Compare decoded Y, Cb and Cr, not only the MP4 colour tags. Sample
        # each bar at its centre to avoid chroma subsampling at the edges.
        bars = [
            ((255, 0, 0), (63, 102, 240)),
            ((0, 255, 0), (173, 42, 26)),
            ((0, 0, 255), (32, 240, 118)),
            ((0, 0, 0), (16, 128, 128)),
            ((255, 255, 255), (235, 128, 128)),
        ]
        width, height = 160, 90
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            movie = root / "bars.mp4"
            line = b"".join(bytes(rgb) * 32 for rgb, _ in bars)
            (root / "bars.rgb").write_bytes(line * height)
            emit = "import sys; sys.stdout.buffer.write(open('bars.rgb', 'rb').read())"
            render._encode(Path(sys.executable), ["-c", emit], root, movie, width, height, 1)
            raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", movie, "-pix_fmt", "yuv420p",
                                           "-threads", "1", "-f", "rawvideo", "-"], timeout=30)
            area = width * height
            self.assertEqual(len(raw), area * 3 // 2)
            for i, (rgb, expected) in enumerate(bars):
                x, y = i * 32 + 16, height // 2
                uv = area + (y // 2) * (width // 2) + x // 2
                actual = raw[y * width + x], raw[uv], raw[uv + area // 4]
                with self.subTest(rgb=rgb):
                    for sample, target in zip(actual, expected):
                        self.assertAlmostEqual(sample, target, delta=3)

    def test_director_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            def cli(*args, reject=False):
                p = subprocess.run([sys.executable, "-B", str(CLI), *args], cwd=root, capture_output=True,
                                   env={**os.environ, "XDG_CACHE_HOME": tmp}, timeout=180)
                self.assertEqual(p.returncode != 0, reject, p.stderr.decode(errors="replace"))
                self.assertNotIn(b"Traceback", p.stderr)

            cli("render", "demo", "--out", "plate.mp4", "--width", "320", "--frames", "72")
            cli("plan", "demo", "--story", "Dawn → Eclipse → Dusk", "--seconds", "3",
                "--json", "--out", "plan.json")
            doc = json.loads((root/"plan.json").read_bytes())
            for beat, direction in zip(doc["beats"], sheet()["beats"]):
                beat.update(direction)
            (root/"director.json").write_text(json.dumps(doc), encoding="utf-8")
            cli("cut", "director.json", "--out", "edit", "--plate", "plate.mp4")
            doc["beats"][0]["source_start"] += 1
            (root/"bad.json").write_text(json.dumps(doc), encoding="utf-8")
            cli("cut", "bad.json", "--out", "invalid", "--plate", "plate.mp4", reject=True)
            self.assertFalse((root/"invalid").exists())

            def gray(file):
                data = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(file), "-pix_fmt",
                                                "gray", "-f", "rawvideo", "-"], timeout=60)
                size = 320 * 180
                self.assertEqual(len(data), 72 * size)
                return [data[i:i+size] for i in range(0, len(data), size)]

            src, dst = gray(root/"plate.mp4"), gray(root/"edit/cut.mp4")
            diff = lambda a, b: sum(abs(x-y) for x, y in zip(a, b))
            self.assertLess(diff(dst[0], src[48]), diff(dst[0], src[0]) / 2)
            self.assertLess(sum(dst[24]), sum(src[0]) / 8)  # Black on the cut
            self.assertGreater(sum(dst[28]), sum(dst[24]) * 5)
            # Compare the caption region with the corresponding uncaptioned plate.
            y = slice(144*320, 170*320)
            self.assertGreater(diff(dst[48][y], src[24][y]), diff(dst[47][y], src[23][y])*1.3)


if __name__ == "__main__":
    unittest.main()
