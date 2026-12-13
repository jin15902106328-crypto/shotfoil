"""Offline inventory checks. Set RUSHES_REFERENCE for the upstream regression."""
import json
import os
from pathlib import Path
import tempfile
import unittest

from rushes.catalog import scan


class CatalogTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.lib = self.root / "skills/code-to-video-cpp/library"

    def add(self, path, data):
        path = self.lib / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def recipe(self, n=3, key="07c", **extra):
        doc = {"number": n, "id": key, "style": f"Test {n}",
               "recipe": {"light": "Moon", "tags": ["ice", "ice", 9]},
               "visual": {"palette": ["#123AbC", "#000", "url(unsafe)"]},
               "description": "not exported", **extra}
        return self.add(f"recipes/{n}.json", json.dumps(doc).encode())

    def still(self, n):
        self.add(f"stills/{n}.webp", b"RIFF0000WEBP")

    def test_mapping_and_defaults(self):
        self.recipe(101, "07a")
        self.recipe()
        self.recipe(12, "131b", extension=True, other={})
        self.add("source/07/a.cpp", b"//")
        self.add("source/131b/src/131/main.cpp", b"//")
        self.add("second/12/extra.cpp", b"//")
        self.add("previews/3.mp4", b"0000ftypisom")
        for n in (101, 3, 12):
            self.still(n)
        report = scan(self.root)
        self.assertEqual(report["schema"], 1)
        self.assertEqual(report["counts"],
                         dict(recipes=3, source=3, still=3, preview=1, second=1))
        self.assertEqual(report["issues"], [])
        rows = report["styles"]
        self.assertEqual([r["number"] for r in rows], [3, 12, 101])
        self.assertEqual(rows[0]["source"], rows[2]["source"])
        self.assertTrue(rows[1]["source"].endswith("source/131b"))
        self.assertEqual(rows[0]["tags"], ["ice"])
        self.assertEqual(rows[0]["palette"], ["#123AbC"])
        self.assertEqual(rows[0]["light"], "Moon")
        self.assertIsNone(rows[1]["preview"])
        self.assertNotIn("not exported", json.dumps(report))
        self.assertNotIn(str(self.root), json.dumps(report))
        self.assertEqual(scan(self.lib)["styles"][0]["source"], "source/07")
        self.assertEqual(scan(self.lib.parent)["styles"][0]["recipe"], "library/recipes/3.json")
        self.assertEqual(report, scan(self.root))

    def test_missing_required_assets_and_unusable_media(self):
        self.recipe(other={})
        self.add("source/07/run.sh", b"not a source file")
        self.add("stills/3.webp", b"version https://git-lfs.github.com/spec/v1")
        self.add("previews/3.mp4", b"wrong")
        self.still(4)
        result = scan(self.lib)
        row = result["styles"][0]
        self.assertTrue({"source", "still", "second"}.issubset(row["gaps"]))
        self.assertIsNone(row["preview"])
        self.assertTrue(any("#4: orphan" in issue for issue in result["issues"]))

    def test_skip_invalid_records_and_prevent_shadowing(self):
        self.recipe()
        self.recipe(10, "07c")  # same stable ID
        self.recipe(11, "../../other")
        self.add("recipes/5.json", b"{")
        self.add("recipes/6.json", b'{"number":7,"id":"15a","style":"mismatch"}')
        self.add("recipes/02.json", b"{}")
        self.add("recipes/9.json", b'{"number":9,"id":"02a","style":"\\u001b[2J"}')
        result = scan(self.root)
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["styles"][0]["number"], 3)
        self.assertTrue(any("duplicate ID" in issue for issue in result["issues"]))
        self.assertNotIn("../", json.dumps(result))

    def test_linked_recipe_or_media_not_followed(self):
        self.recipe()
        self.add("outside.webp", b"RIFF0000WEBP")
        self.add("outside.json", b'{"number":9,"id":"09a","style":"other"}')
        (self.lib / "stills").mkdir()
        try:
            (self.lib / "stills/3.webp").symlink_to(self.lib / "outside.webp")
            (self.lib / "recipes/9.json").symlink_to(self.lib / "outside.json")
        except (OSError, NotImplementedError):
            self.skipTest("filesystem does not permit symlinks")
        result = scan(self.lib)
        self.assertEqual(result["count"], 1)
        self.assertIsNone(result["styles"][0]["still"])

    def test_missing_or_empty_library(self):
        with self.assertRaises(ValueError):
            scan(self.root)
        self.add("recipes/1.json", b"[]")
        with self.assertRaises(ValueError):
            scan(self.root)


@unittest.skipUnless(os.getenv("RUSHES_REFERENCE"), "set RUSHES_REFERENCE to a full source checkout")
class ReferenceInventoryTests(unittest.TestCase):
    def test_complete_reference_inventory(self):
        root = Path(os.environ["RUSHES_REFERENCE"])
        report = scan(root)
        self.assertEqual(report["issues"], [])
        self.assertEqual(report["counts"], dict(recipes=630, source=630, still=630, preview=2, second=16))
        rows = report["styles"]
        self.assertEqual([row["number"] for row in rows], list(range(1, 631)))
        ids = {row["id"] for row in rows}
        self.assertEqual(len(ids), 630)
        self.assertEqual(len({row["source"] for row in rows}), 255)
        self.assertEqual([row["number"] for row in rows if row["preview"]], [113, 503])
        self.assertEqual([rows[i-1]["id"] for i in (1, 32, 42, 55, 503, 510, 630)],
                         ["01a", "01b", "01c", "01d", "126c", "128b", "158b"])
        for row in rows:
            with self.subTest(number=row["number"]):
                self.assertEqual(row["gaps"], [])
                self.assertTrue(set(row["near"]).issubset(ids))
                self.assertTrue(row["tags"])
                self.assertTrue(row["palette"])
                folder = row["id"][:-1] if row["number"] <= 500 else row["id"]
                self.assertEqual(Path(row["source"]).name, folder)
                for key in ("recipe", "source", "still", "preview", "second"):
                    if row[key]:
                        self.assertTrue((root / row[key]).exists())


if __name__ == "__main__":
    unittest.main()
