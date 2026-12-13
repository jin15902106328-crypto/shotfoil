"""Offline regression tests; no network, compiler, Git or credentials required."""
import hashlib
from pathlib import Path
import stat
import tempfile
import unittest
from unittest import mock
import zipfile

from rushes import installer


class PinnedLibraryTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name).resolve()
        self.dest = self.root / "cache" / "library"
        self.prefix = f"cpp-3d-styles-{installer.REVISION}/"
        self.files = {
            "LICENSE": b"test license",
            "viewer/data/scenes.json": b"{}",
            "skills/code-to-video-cpp/library/recipes/1.json": b'{"number":1}',
        }
        digest = hashlib.sha256()
        for name, content in sorted(self.files.items()):
            digest.update(name.encode() + b"\0" + hashlib.sha256(content).digest())
        values = mock.patch.multiple(
            installer, _COUNT=len(self.files), _SIZE=sum(map(len, self.files.values())),
            DATA_SHA256=digest.hexdigest(), _download=self.download,
        )
        values.start()
        self.addCleanup(values.stop)
        self.extra = []
        self.downloads = 0

    def download(self, stream):
        self.downloads += 1
        with zipfile.ZipFile(stream, "w") as z:
            for name, data in self.files.items():
                z.writestr(self.prefix + name, data)
            z.writestr(self.prefix + "AGENTS.md", b"not installed")
            z.writestr(self.prefix + "films/unrelated.jpg", b"not installed")
            for entry in self.extra:
                z.writestr(entry, b"../outside")
        stream.seek(0)

    def test_verified_import_reuse_and_preservation(self):
        self.assertEqual(installer.install(self.dest), self.dest)
        actual = {p.relative_to(self.dest).as_posix(): p.read_bytes()
                  for p in self.dest.rglob("*") if p.is_file()}
        self.assertEqual(actual, self.files)
        self.assertEqual(installer.install(self.dest), self.dest)
        self.assertEqual(self.downloads, 1)
        (self.dest / "LICENSE").write_bytes(b"EDIT license")
        with self.assertRaises(ValueError):
            installer.install(self.dest)
        self.assertEqual((self.dest / "LICENSE").read_bytes(), b"EDIT license")
        self.assertEqual(self.downloads, 1)

    def test_decline_existing_destination(self):
        self.dest.mkdir(parents=True)
        with self.assertRaises(ValueError):
            installer.install(self.dest)
        self.assertEqual(self.downloads, 0)

    def test_reject_tampering_before_publish(self):
        self.files["LICENSE"] = b"fake license"
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            installer.install(self.dest)
        self.assertFalse(self.dest.exists())
        self.assertEqual(list(self.dest.parent.iterdir()), [])

    def test_unsafe_entries(self):
        link = zipfile.ZipInfo(self.prefix + "bad-link")
        link.external_attr = (stat.S_IFLNK | 0o777) << 16
        for bad in (link, "/tmp/bad", self.prefix + "../escape", self.prefix + "a\\b",
                    self.prefix + "LICENSE".lower()):
            with self.subTest(path=str(bad)):
                self.extra = [bad]
                with self.assertRaises(ValueError):
                    installer.install(self.dest)
                self.assertFalse(self.dest.exists())

    def test_decline_linked_destination_or_input(self):
        self.dest.parent.mkdir(parents=True)
        try:
            self.dest.symlink_to(self.root / "absent", target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks unavailable")
        with self.assertRaises(ValueError):
            installer.install(self.dest)
        self.assertEqual(self.downloads, 0)
        self.dest.unlink()
        installer.install(self.dest)
        header = self.dest / "LICENSE"
        outside = self.root / "copy"
        header.rename(outside)
        header.symlink_to(outside)
        with self.assertRaises(ValueError):
            installer.install(self.dest)
        self.assertEqual(outside.read_bytes(), self.files["LICENSE"])
