"""Index a user-selected C++ styles checkout without importing or running it."""

from __future__ import annotations

import json
from pathlib import Path
import re
import unicodedata

_LIBRARY = Path("skills/code-to-video-cpp/library")
_NUMBER = re.compile(r"[1-9][0-9]{0,8}")
_ID = re.compile(r"([0-9]{2,8})[a-z]")
_COLOR = re.compile(r"#[0-9a-fA-F]{6}")
_FACETS = ("family", "mood", "scale", "camera", "movement", "light")
_LIMIT = 1024 * 1024


def _text(value):
    """Reject control characters, including terminal escapes and bidi overrides."""
    if not isinstance(value, str) or len(value) > 160:
        return ""
    if any(unicodedata.category(c) in ("Cc", "Cs", "Cf") for c in value):
        return ""
    return value.strip()


def _labels(value, pattern=None):
    if not isinstance(value, list):
        return []
    return list(dict.fromkeys(
        s for s in map(_text, value) if s and (pattern is None or pattern.fullmatch(s))
    ))


def _ordinary(root, path, directory=False):
    """Don't traverse links anywhere under the selected root."""
    p = root
    for part in path.relative_to(root).parts:
        p = p / part
        if p.is_symlink() or (hasattr(p, "is_junction") and p.is_junction()):
            return False
    if directory:
        return p.is_dir()
    return p.is_file() and p.stat().st_size > 0


def _library(root):
    for lib in (root / _LIBRARY, root / "library", root):
        if _ordinary(root, lib / "recipes", directory=True):
            return lib
    raise ValueError("No recipes directory. Select a C++ styles checkout or its library directory.")


def _read(root, path):
    if not _ordinary(root, path):
        raise ValueError("missing, empty or linked JSON")
    with path.open("rb") as f:
        raw = f.read(_LIMIT + 1)
    if len(raw) > _LIMIT:
        raise ValueError("oversized JSON")
    return json.loads(raw.decode("utf-8-sig"))


def _media(root, path):
    if not _ordinary(root, path):
        return None
    with path.open("rb") as f:
        head = f.read(12)
    if path.suffix == ".webp":
        ok = head[:4] == b"RIFF" and head[8:] == b"WEBP"
    else:
        ok = len(head) == 12 and head[4:8] == b"ftyp"
    return path.relative_to(root).as_posix() if ok else None


def _source(root, folder, group):
    # A source path is a *directory*, never an assertion that a build succeeds.
    for parent in (folder, folder / "src" / group):
        if not _ordinary(root, parent, directory=True):
            continue
        if any(_ordinary(root, p) for p in parent.glob("*.cpp")):
            return folder.relative_to(root).as_posix()
    return None


def _record(root, lib, path, doc, scenes):
    n = int(path.stem)
    if not isinstance(doc, dict) or type(doc.get("number")) is not int or doc["number"] != n:
        raise ValueError("number does not match filename")
    key = _text(doc.get("id"))
    match = _ID.fullmatch(key)
    name = _text(doc.get("style")) or _text(doc.get("title"))
    if not match or not name:
        raise ValueError("invalid id or style")
    # Numbering in the first 500 styles is non-arithmetic. Trust the stable
    # recipe ID and the extension flag, never infer the ID from the number.
    group = match[1]
    folder = key if doc.get("extension") is True else group
    source = _source(root, lib / "source" / folder, group)
    second = _source(root, lib / "second" / str(n), group)
    still = _media(root, lib / "stills" / f"{n}.webp")
    preview = _media(root, lib / "previews" / f"{n}.mp4")
    recipe, visual = doc.get("recipe", {}), doc.get("visual", {})
    if not isinstance(recipe, dict) or not isinstance(visual, dict):
        raise ValueError("invalid metadata")
    scene = scenes.get(key, {})
    if not isinstance(scene, dict):
        scene = {}
    gaps = []
    if not source:
        gaps.append("source")
    if not still:
        gaps.append("still")
    if not second and doc.get("other") is not None:
        gaps.append("second")
    # Allow-list short factual metadata; do not embed the upstream recipe,
    # build instructions, descriptive paragraphs, source files or media.
    return {
        "number": n, "id": key, "name": name,
        **{field: _text(recipe.get(field)) for field in _FACETS},
        "colour": _text(visual.get("colour")),
        "tags": _labels(recipe.get("tags")),
        "palette": _labels(visual.get("palette"), _COLOR),
        "near": _labels(visual.get("near"), _ID),
        "look": _text(scene.get("look")),
        "subjects": _labels(scene.get("subjects")),
        "recipe": path.relative_to(root).as_posix(),
        "source": source, "still": still, "preview": preview, "second": second,
        "gaps": gaps,
    }


def scan(root: Path) -> dict:
    """Return a deterministic JSON-ready index. Paths are POSIX, relative to root.

    Accept a checkout, its code-to-video-cpp skill or the library itself.
    Invalid recipes never shadow valid ones. Missing optional preview clips
    and undeclared alternate examples are normal. All reads are local.
    """
    root = Path(root).expanduser().resolve()
    lib = _library(root)
    issues, styles, seen = [], [], set()
    scenes = {}
    scene_file = root / "viewer/data/scenes.json"
    if _ordinary(root, scene_file):
        try:
            scenes = _read(root, scene_file)
            if not isinstance(scenes, dict):
                raise ValueError("not a scene lookup")
        except (OSError, ValueError, RecursionError):
            scenes = {}
            issues.append("Skipped invalid optional scene metadata.")
    recipes = lib / "recipes"
    files = sorted(recipes.glob("*.json"), key=lambda p: (len(p.name), p.name))
    for p in files:
        if not _NUMBER.fullmatch(p.stem):
            issues.append("Skipped a noncanonical recipe filename.")
            continue
        try:
            row = _record(root, lib, p, _read(root, p), scenes)
        except (OSError, ValueError, RecursionError):
            issues.append(f"#{p.stem}: invalid or unreadable recipe or assets.")
            continue
        if row["id"] in seen:
            issues.append(f"#{p.stem}: duplicate ID {row['id']}.")
            continue
        seen.add(row["id"])
        styles.append(row)
        if row["gaps"]:
            issues.append(f"#{p.stem}: missing or invalid " + ", ".join(row["gaps"]) + ".")
    if not styles:
        raise ValueError("No usable numbered style recipes were found.")
    numbers = {str(r["number"]) for r in styles}
    for folder, suffix in (("stills", ".webp"), ("previews", ".mp4"), ("second", "")):
        base = lib / folder
        if not _ordinary(root, base, directory=True):
            continue
        for p in sorted(base.iterdir()):
            if p.suffix == suffix and _NUMBER.fullmatch(p.stem) and p.stem not in numbers:
                issues.append(f"#{p.stem}: orphan {folder} entry.")
    if scenes and set(scenes) != seen:
        issues.append("Scene and recipe IDs differ.")
    counts = {"recipes": len(styles)}
    counts.update({
        field: sum(row[field] is not None for row in styles)
        for field in ("source", "still", "preview", "second")
    })
    return {"schema": 1, "count": len(styles), "styles": styles,
            "counts": counts, "issues": issues}
