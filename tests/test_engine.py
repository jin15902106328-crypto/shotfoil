"""Offline checks of editorial boundaries, metadata safety and build routing."""
import json
import os
from pathlib import Path
import re
import tempfile
import unittest

from explorer.build import build
from rushes import catalog, planner, portability, project, render


class TestPlanning(unittest.TestCase):
    def test_every_frame_belongs_to_one_beat(self):
        story = "The tide turns → 灯亮了 → One light remains"
        for seconds in (3, 6, 12, 120):
            for motion in ("Impact", "Flight", "Reveal", "Orbit"):
                row = dict(project.DEMO, movement=motion)
                result = planner.plan(row, project.DEMO_DETAIL, story, seconds, "9:16")
                beats = result["beats"]
                self.assertEqual([r["action"] for r in beats], story.split(" → "))
                self.assertEqual([n for b in beats for n in range(b["start"], b["end"] + 1)],
                                 list(range(24 * seconds)))
                self.assertIn("灯亮了", planner.markdown(result))

    def test_bad_briefs(self):
        for story, seconds in (("", 5), ("  ", 6), ("Title", 2), ("Title", 121)):
            with self.assertRaises(ValueError):
                planner.plan(project.DEMO, project.DEMO_DETAIL, story, seconds, "16:9")

    def test_demo_extract_and_existing_project_guard(self):
        with tempfile.TemporaryDirectory() as t:
            dest = Path(t) / "second take"
            project.extract(project.ROOT, project.DEMO, dest, False)
            self.assertTrue((dest / "src/main.cpp").is_file())
            self.assertTrue((dest / "render.py").is_file())
            self.assertTrue((dest / "LICENSE").is_file())
            self.assertFalse((dest / "LICENSE.petergpt").exists())
            with self.assertRaises(ValueError):
                project.extract(project.ROOT, project.DEMO, dest, False)

    def test_paths_and_user_edits(self):
        with tempfile.TemporaryDirectory() as t:
            folder = Path(t)
            with self.assertRaises(ValueError):
                project.local(folder, "../x.cpp")
            user_code = folder / "press.hpp"
            user_code.write_text("int start=0,int end=n)", encoding="utf-8")
            self.assertEqual(portability.adapt(folder), [])
            self.assertEqual(user_code.read_text(), "int start=0,int end=n)")

    def test_render_arguments(self):
        self.assertEqual(render._arguments("c", 960, 540, 0, 24), ["c", "960", "540", "0", "24"])
        self.assertEqual(render._arguments("time-first", 960, 540, 0, 24), ["0", "24", "960"])
        self.assertEqual(render._arguments("variant-two", 960, 540, 0, 24)[-1], "2")
        with self.assertRaises(ValueError):
            render._arguments("bogus", 960, 540, 0, 24)


class TestBrowserBuild(unittest.TestCase):
    def test_hostile_metadata_remains_inert_and_portable(self):
        with tempfile.TemporaryDirectory() as t:
            base = Path(t).resolve()
            library = base / "library with spaces"
            library.mkdir()
            (library / "1.webp").write_bytes(b"RIFF\0\0\0\0WEBP")
            attack = "</script><img src=x onerror='alert(1)'>"
            row = dict(number=1, id="01a", name=attack, recipe="../private.json",
                       still="1.webp", preview="https://example.org/video.mp4")
            page = build({"styles": [row]}, base / "desk", library)
            html = page.read_text(encoding="utf-8")
            self.assertNotIn(attack, html)
            payload = re.search(r'<script id="catalog" type="application/json">(.*?)</script>', html)[1]
            card = json.loads(payload)[0]
            self.assertEqual(card["name"], attack)
            self.assertIsNone(card["recipe"])
            self.assertIsNone(card["preview"])
            self.assertEqual(card["still"], "../library%20with%20spaces/1.webp")


@unittest.skipUnless(os.getenv("RUSHES_REFERENCE"), "set RUSHES_REFERENCE to the complete pinned checkout")
class TestFullReference(unittest.TestCase):
    def test_all_edit_points_and_permanent_style_ids(self):
        root = Path(os.environ["RUSHES_REFERENCE"]).resolve()
        rows = catalog.scan(root)["styles"]
        folders = set()
        alternates = 0
        with tempfile.TemporaryDirectory() as t:
            for row in rows:
                source, take = project.source_info(root, row, False)
                detail = project.detail(root, row)
                expected = "a" if detail.get("extension") else row["id"][-1]
                self.assertEqual(take, expected)
                for key in ("start", "main"):
                    file, line = detail["entry"][key].rsplit(":", 1)
                    lines = project.local(source, file).read_bytes().splitlines()
                    self.assertTrue(1 <= int(line) <= len(lines))
                project.extract(root, row, Path(t) / row["id"], False)
                folders.add(source)
                if row["second"]:
                    project.extract(root, row, Path(t) / (row["id"] + "-alt"), True)
                    alternates += 1
        self.assertEqual((len(rows), len(folders), alternates), (630, 255, 16))
