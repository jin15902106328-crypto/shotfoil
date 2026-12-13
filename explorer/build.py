"""Create a portable, offline Shotfoil desk from a validated catalog."""

import json
import os
from pathlib import Path
from urllib.parse import quote


_UI = Path(__file__).resolve().parent
_TOKEN = '<script id="catalog" type="application/json">[]</script>'
_FILES = ("desk.css", "desk.js", "orrery.webp", "orrery.mp4", "strip.webp", "take-a.webp", "take-b.webp")
_IMAGES = {".webp", ".jpg", ".jpeg", ".png", ".avif"}
_MOVIES = {".mp4", ".webm"}


def _asset(root, entry, extensions):
    """Ignore unavailable media and never link to outside the selected root."""
    if not isinstance(entry, str) or not entry or "\\" in entry or ":" in entry:
        return None
    rel = Path(entry)
    if rel.is_absolute() or ".." in rel.parts:
        return None
    try:
        target = (root / rel).resolve(strict=True)
        target.relative_to(root)
        if target.suffix.lower() in extensions and target.is_file():
            return target
    except (ValueError, OSError, RuntimeError):
        pass
    return None


def _url(path, destination):
    if not path:
        return None
    try:
        rel = Path(os.path.relpath(path, destination)).as_posix()
    except ValueError:  # A user may index a checkout on a different Windows drive.
        return path.as_uri()
    return quote(rel, safe="/-_.~")


def _make_card(row, root, destination):
    number = row["number"]
    if type(number) is not int or not 0 < number < 10**9:
        raise ValueError("Invalid style number")
    card = {"number": number}
    for key in ("id", "name", "family", "mood", "scale", "camera", "movement", "light", "colour", "look"):
        card[key] = str(row.get(key) or "")[:240]
    for key in ("palette", "tags", "near", "subjects"):
        values = row.get(key) or []
        card[key] = [str(v)[:120] for v in values[:100]] if isinstance(values, list) else []
    card["source"] = bool(row.get("source"))
    card["second"] = bool(row.get("second"))
    for key, extensions in (("still", _IMAGES), ("preview", _MOVIES), ("recipe", {".json"})):
        asset = _asset(root, row.get(key), extensions)
        card[key] = _url(asset, destination)
        if key != "recipe" or not asset:
            continue
        try:
            if asset.stat().st_size > 512 * 1024:
                continue
            recipe = json.loads(asset.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeError, ValueError, RecursionError):
            continue
        if isinstance(recipe, dict) and recipe.get("number") == number:
            for field in ("mechanism", "transfer", "risk"):
                text = recipe.get(field)
                if isinstance(text, str):
                    card[field] = text[:1200]
    return card


def build(catalog: dict, destination: Path, source: Path) -> Path:
    """Write the static UI into destination. Media stays in the source checkout."""
    root = Path(source).resolve(strict=True)
    destination = Path(destination).resolve()
    if not root.is_dir():
        raise ValueError("Source must be a directory")
    if destination == _UI:
        raise ValueError("Use a separate output directory, not the template folder")
    destination.mkdir(parents=True, exist_ok=True)
    cards = [_make_card(row, root, destination) for row in catalog["styles"]]
    # Escaping '<' prevents hostile metadata from closing the inert JSON element.
    payload = json.dumps(cards, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
    html = (_UI / "index.html").read_text(encoding="utf-8")
    if html.count(_TOKEN) != 1:
        raise ValueError("Expected a single Shotfoil catalog placeholder")
    html = html.replace(_TOKEN, _TOKEN.replace("[]", payload))
    for filename in (*_FILES, "index.html"):
        target = destination / filename
        if target.is_symlink() or (target.exists() and target.stat().st_nlink > 1):
            raise ValueError(f"Refusing to overwrite a linked file: {filename}")
        if filename == "index.html":
            target.write_bytes(html.encode("utf-8"))
        elif (_UI / filename).is_file():
            target.write_bytes((_UI / filename).read_bytes())
    return destination / "index.html"
