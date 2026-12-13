"""Prepare editable project directories from data. Never execute imported scripts."""

from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

from . import portability, render

ROOT = Path(__file__).resolve().parents[1]
DEMO = {
    "number": "demo", "id": "demo", "name": "Tidal Orrery", "family": "Celestial",
    "mood": "Awe", "scale": "Monumental", "camera": "Drift", "movement": "Orbit",
    "light": "Emissive", "colour": "Amber / ice", "tags": ["eclipse", "sea", "rings"],
    "palette": ["#091220", "#1e495e", "#8bc4df", "#d48b4d", "#ffe2af"],
    "source": "examples/tidal-orrery", "still": "explorer/orrery.webp",
    "preview": "explorer/orrery.mp4", "second": None, "near": [], "gaps": [],
}
DEMO_DETAIL = {
    "style": "Tidal Orrery",
    "mechanism": "A black moon cuts through two tilted dust rings above a mountain inlet.",
    "recipe": {
        "form": "Place two inclined particle orbits around one dark sphere.",
        "surface": "Keep copper and blue particles separate; mirror the sky through band-limited ripples.",
        "optics": "Let the moon hide the far particles; keep the nearer ring legible on the dark disk.",
        "timing": "Counter-rotate both dust fields once in 144 frames. Preserve the loop at the cut.",
        "frame": 36, "check": "Watch the edge of the moon. Far particles must vanish, near ones must cross.",
        "source": "main.cpp: Plate::moon, Plate::ring and Plate::water",
    },
    "entry": {
        "keep": "Keep the depth test and water reading from the finished sky.",
        "change": "Try changing MOON_RADIUS from 0.185f to 0.115f. Compare at frame 36.",
        "start": "main.cpp: MOON_RADIUS",
    },
}
_CODE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.+-]*\.(cpp|hpp|h|inc|ipp|inl|tpp)")
_ALT = {9: "variant-two", 250: "time-first", 299: "d", 349: "c", 363: "a"}


def local(root: Path, relative: str, directory=False) -> Path:
    if not relative or Path(relative).is_absolute() or ".." in Path(relative).parts:
        raise ValueError("Invalid or missing asset path. Rebuild the catalog.")
    path = root
    for part in Path(relative).parts:
        path = path / part
        if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
            raise ValueError("Linked assets are not supported.")
    if not (path.is_dir() if directory else path.is_file()):
        raise ValueError(f"Missing asset {relative}. Rebuild the catalog after moving files.")
    return path


def detail(root: Path, row: dict) -> dict:
    if row["id"] == "demo":
        return DEMO_DETAIL
    path = local(root, row["recipe"])
    if path.stat().st_size > 1024 * 1024:
        raise ValueError("Oversized recipe.")
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or data.get("id") != row["id"] or data.get("number") != row["number"]:
        raise ValueError("Recipe identity changed. Rebuild the catalog.")
    return data


def source_info(root: Path, row: dict, second: bool) -> tuple[Path, str]:
    if second:
        if not row["second"]:
            raise ValueError("No second application is indexed for this style.")
        return local(root, row["second"], True), _ALT.get(row["number"], "plain")
    if row["id"] == "demo":
        return local(ROOT, DEMO["source"], True), "a"
    base = local(root, row["source"], True)
    if not re.fullmatch(r"[0-9]{2,8}[a-d]", row["id"]):
        raise ValueError("Invalid study ID.")
    if (base / "src").is_dir():
        return local(base, "src/" + row["id"][:-1], True), "a"
    return base, row["id"][-1]


def copy_code(folder: Path, source: Path):
    folder.mkdir()
    for path in sorted(source.iterdir()):
        if not _CODE.fullmatch(path.name):
            continue
        if not path.is_file() or path.is_symlink():
            raise ValueError("Imported code must consist of ordinary files.")
        shutil.copyfile(path, folder / path.name)
    if not any(folder.glob("*.cpp")):
        raise ValueError("No editable C++ translation units in this style.")
    changes = portability.adapt(folder)
    if changes:
        print("Portability edits in copy only: " + ", ".join(changes), file=sys.stderr)
    return changes


def extract(root: Path, row: dict, destination: Path, second: bool):
    dest = destination.expanduser().absolute()
    render.fresh(dest)
    source, take = source_info(root, row, second)
    info = detail(root, row)
    if dest.is_relative_to(source) or dest.parent.resolve().is_relative_to(source.resolve()):
        raise ValueError("Select a new directory outside the input source.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".shotfoil-", dir=dest.parent) as scratch:
        folder = Path(scratch) / "study"
        folder.mkdir()
        changes = copy_code(folder / "src", source)
        shutil.copyfile(ROOT / "rushes/render.py", folder / "render.py")
        config = {"style": row["number"], "id": row["id"], "take": take, "second": second}
        for name, data in (("shotfoil.json", config), ("recipe.json", info)):
            (folder / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        note = "# Shotfoil study\n\nReview the C++ in `src/`, then from this directory run:\n\n"
        note += "```sh\npython3 render.py --out my-edit.mp4\n```\n\n"
        if row["id"] != "demo":
            note += ("Adapted from your local copy of [C++ 3D Styles](https://github.com/petergpt/cpp-3d-styles). "
                     "See LICENSE.petergpt for the upstream MIT terms. Check any local modifications separately.\n")
            shutil.copyfile(ROOT / "LICENSE.petergpt", folder / "LICENSE.petergpt")
        if changes:
            note += "\nShotfoil applied compiler portability edits to: " + ", ".join(changes) + ".\n"
        if (ROOT / "LICENSE").is_file():
            shutil.copyfile(ROOT / "LICENSE", folder / "LICENSE")
        if second:
            note += "\nThis is the secondary application. recipe.json describes its parent style.\n"
            if (source / "README.md").is_file():
                shutil.copyfile(local(source, "README.md"), folder / "APPLICATION.md")
        elif row["still"]:
            shutil.copyfile(local(root, row["still"]), folder / "reference.webp")
        (folder / "NOTICE.md").write_text(note, encoding="utf-8")
        render.fresh(dest)
        folder.rename(dest)
    return dest
