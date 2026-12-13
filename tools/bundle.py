"""Build a reproducible source or offline ZIP using tracked files only.

Run from a Shotfoil Git checkout. The optional offline edition requires an
already verified local library. No download or native execution is performed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from explorer.build import build  # noqa: E402
from rushes import __version__, catalog, installer  # noqa: E402

OPEN = """<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="0;url=.rushes/explorer/index.html">
<title>Shotfoil · Offline</title>
<a href=".rushes/explorer/index.html">Open Shotfoil / 打开镜头风格台</a></html>
"""


def tracked():
    names = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    files = {}
    for name in filter(None, names):
        path = ROOT / name
        if (path.is_symlink() or not path.is_file() or any(p in name.split("/")
                for p in (".git", ".rushes", "__pycache__", ".env", "node_modules"))):
            raise ValueError(f"Unexpected tracked path: {name}")
        files[name] = path
    if not {"rushes.py", "LICENSE", "LICENSE.petergpt", "explorer/index.html"} <= files.keys():
        raise ValueError("Use a complete Git checkout with the release files tracked.")
    return files


def offline_files(where: Path):
    library = ROOT / ".rushes/library"
    if not library.is_dir() or library.is_symlink():
        raise ValueError("Run python3 rushes.py install first.")
    installer._verify_existing(library)
    report = catalog.scan(library)
    if report["issues"] or report["counts"] != dict(recipes=630, source=630, still=630, preview=2, second=16):
        raise ValueError("Unexpected catalog coverage.")
    report.update(root="library", missing_numbers=[])
    # Build next to the library so all URLs resolve to ../library/ after extraction.
    with tempfile.TemporaryDirectory(dir=library.parent, prefix="site-") as temp:
        stage = Path(temp)
        build(report, stage, library)
        (stage / ".shotfoil-generated").touch()
        for site_file in stage.iterdir():
            if not site_file.is_file() or site_file.is_symlink():
                raise ValueError("Unexpected generated site entry.")
            (where / site_file.name).write_bytes(site_file.read_bytes())
    assets = {".rushes/library/" + p.relative_to(library).as_posix(): p
              for p in library.rglob("*") if p.is_file()}
    assets.update({".rushes/explorer/" + p.name: p for p in where.iterdir()})
    assets[".rushes/catalog.json"] = (json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode()
    assets["OPEN.html"] = OPEN.encode()
    return assets


def package(output: Path, offline: bool):
    with tempfile.TemporaryDirectory() as scratch:
        files = tracked()
        if offline:
            files.update(offline_files(Path(scratch)))
        prefix = f"Shotfoil-{__version__}/"
        def payload(item):
            return item if isinstance(item, bytes) else item.read_bytes()
        digest = hashlib.sha256
        checks = "".join(f"{digest(payload(files[k])).hexdigest()}  {k}\n" for k in sorted(files))
        files["SHA256SUMS"] = checks.encode()
        output.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(output, "x") as z:
            for name, item in sorted(files.items()):
                entry = zipfile.ZipInfo(prefix + name, (2026, 1, 1, 0, 0, 0))
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                z.writestr(entry, payload(item), compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
        with zipfile.ZipFile(output) as z:
            if z.testzip() is not None:
                raise ValueError("ZIP integrity check failed.")
        print(f"{digest(output.read_bytes()).hexdigest()}  {output.name} ({len(files)} files)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="include a verified local 630-style library")
    parser.add_argument("--out", type=Path, required=True, help="new ZIP file")
    args = parser.parse_args()
    if args.out.suffix.lower() != ".zip":
        parser.error("Choose a .zip file.")
    try:
        package(args.out, args.offline)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Bundle: {exc}\n")
