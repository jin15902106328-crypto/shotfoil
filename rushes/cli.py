"""Shotfoil CLI. The built-in example is available before any import."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import webbrowser

from . import __version__, catalog, installer, motion, planner, project, render
from .project import DEMO, ROOT

STATE = ROOT / ".rushes"
INDEX = STATE / "catalog.json"
SITE = STATE / "explorer"
FACETS = ("family", "mood", "scale", "camera", "movement", "light", "colour")
ZH = {
    "夜景": "night", "雨": "rain", "霓虹": "neon", "海": "sea", "金色": "gold",
    "蓝色": "blue", "水下": "underwater", "水墨": "ink", "纸": "paper", "天空": "sky",
    "数字雨": "digital rain", "鲸": "whale", "逆光": "backlit", "微距": "macro",
    "跟拍": "follow", "环绕": "orbit", "俯拍": "overhead", "手持": "handheld",
    "城市": "city", "建筑": "architecture", "太空": "space", "玻璃": "glass",
    "反射": "reflected", "倒影": "reflection", "日落": "sunset", "火": "fire",
    "碰撞": "collision", "变形": "transformation", "追逐": "pursuit",
}


def dumps(data):
    return json.dumps(data, indent=2, ensure_ascii=False)


def _check_state():
    for folder in (STATE, SITE, INDEX):
        if folder.is_symlink() or (hasattr(folder, "is_junction") and folder.is_junction()):
            raise ValueError(f"Linked state path: {folder}. Use a clean checkout.")


def _build(source: Path):
    from explorer.build import build

    _check_state()
    source = source.expanduser().resolve(strict=True)
    report = catalog.scan(source)
    STATE.mkdir(exist_ok=True)
    try:
        rel = os.path.relpath(source, STATE)
    except ValueError:  # different Windows drives
        rel = str(source)
    report["root"] = Path(rel).as_posix()
    report["missing_numbers"] = sorted(set(range(1, 631)) - {r["number"] for r in report["styles"]})
    # Stage at the same level as the final site, preserving its relative media URLs.
    with tempfile.TemporaryDirectory(dir=STATE, prefix="build-") as staging:
        stage = Path(staging)
        build(report, stage, source)
        if not (stage / "index.html").is_file():
            raise ValueError("Explorer build did not produce an index.")
        if SITE.exists():
            # Only the generated explorer is replaced. The library is never modified.
            if not (SITE / ".shotfoil-generated").is_file():
                raise ValueError(f"Unexpected files at {SITE}. Move them before rebuilding.")
            if source.is_relative_to(SITE):
                raise ValueError("Keep the selected library outside the generated explorer.")
        (stage / ".shotfoil-generated").touch()
        with tempfile.TemporaryDirectory(dir=STATE, prefix="swap-") as temp:
            temp = Path(temp)
            new_index = temp / "catalog.json"
            new_index.write_text(dumps(report) + "\n", encoding="utf-8")
            if SITE.exists():
                SITE.rename(temp / "old")
            try:
                stage.rename(SITE)
                new_index.replace(INDEX)
            except BaseException:
                if SITE.exists():
                    SITE.rename(stage)
                if (temp / "old").exists():
                    (temp / "old").rename(SITE)
                raise
    counts = report["counts"]
    print(f"Indexed {counts['recipes']} recipes · {counts['source']} with C++ · "
          f"{counts['still']} stills · {counts['preview']} previews · {counts['second']} alternates")
    if report["missing_numbers"]:
        print(f"Partial reference set: {len(report['missing_numbers'])} numbered styles absent.")
    if report["issues"]:
        print(f"{len(report['issues'])} issue(s); see {INDEX}")
        print("\n".join(report["issues"][:5]))
    print(f"Open {SITE / 'index.html'} or run: python3 rushes.py browse")


def _data():
    _check_state()
    if not INDEX.is_file():
        raise ValueError("No library indexed. Run python3 rushes.py install or init --source PATH.")
    info = json.loads(INDEX.read_bytes())
    if not isinstance(info, dict) or info.get("schema") != 1 or not isinstance(info.get("styles"), list):
        raise ValueError("Rebuild the local index with install or init --source PATH.")
    root = (STATE / info["root"]).resolve()
    if not root.is_dir():
        raise ValueError("Indexed library moved. Run init --source PATH again.")
    return root, info


def lookup(key):
    keyword = key.strip().casefold().lstrip("#")
    if keyword == "demo":
        return ROOT, DEMO
    root, data = _data()
    for row in data["styles"]:
        if keyword in (str(row["number"]), row["id"]):
            return root, row
    raise ValueError(f"No indexed style matching {planner.clean(key)}. Try search.")


def _search(args):
    rows = _data()[1]["styles"]
    phrase = " ".join(ZH.get(word, word) for word in args.words).casefold()
    words = phrase.split()
    results = []
    for row in rows:
        name = row["name"].casefold()
        values = [str(row["number"]), row["id"], name, row.get("look", ""),
                  *row["tags"], *row.get("subjects", []), *(row[k] for k in FACETS)]
        full = " ".join(values).casefold()
        if all(w in full for w in words) and (not args.second or row["second"]):
            score = 6 * (phrase == name) + 2 * (phrase in name) + sum(w in name for w in words)
            results.append((-score, row["number"], row))
    matches = [item[-1] for item in sorted(results)[:args.limit]]
    if args.json:
        print(dumps(matches))
    elif not matches:
        print("No matches. Use a shorter query or try another facet.")
    else:
        for row in matches:
            print(f"#{row['number']} · {row['id']} · {row['name']} · {row['camera']} / {row['light']}")
        print(f"{len(matches)} of {len(results)} matches")


def _show(args, root, row):
    detail = project.detail(root, row)
    if args.json:
        print(dumps({"style": row, "detail": detail}))
        return
    header = "Original" if row["id"] == "demo" else f"#{row['number']}"
    print(f"{header} · {row['id']} · {row['name']}")
    print(" / ".join(row[k] for k in FACETS if row[k]))
    print(planner.clean(detail.get("mechanism", "")))
    for k in ("source", "still", "preview", "second"):
        print(k.title() + ": " + (row.get(k) or "not indexed"))
    if row["near"]:
        print("Nearby IDs: " + ", ".join(row["near"][:6]))
    if row["gaps"]:
        print("Missing: " + ", ".join(row["gaps"]))


def _write_plan(args, root, row):
    data = planner.plan(row, project.detail(root, row), args.story, args.seconds, args.aspect)
    text = dumps(data) if args.json else planner.markdown(data)
    if args.out:
        path = args.out.expanduser()
        render.fresh(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8") as out:
            out.write(text + "\n")
        print(path)
    else:
        print(text)


def _doctor():
    print(f"Shotfoil {__version__} · Python {sys.version.split()[0]}")
    print("C++ compiler:", render.compiler() or "not found")
    for name in ("ffmpeg", "ffprobe"):
        print(name + ":", shutil.which(name) or "not found")
    if shutil.which("ffmpeg"):
        encoders = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True)
        print("libx264:", "available" if b" libx264 " in encoders.stdout else "not found")
    if INDEX.is_file():
        _, data = _data()
        print("Indexed:", data["counts"], "issues:", len(data["issues"]))
    else:
        print("Built-in demo ready. Optional library: python3 rushes.py install")


def _dispatch(args):
    cmd = args.command
    if cmd == "install":
        _check_state()
        print(f"Verifying the C++ 3D Styles library at {installer.REVISION[:8]} (first run: ~53 MB)…", flush=True)
        _build(installer.install(STATE / "library"))
    elif cmd == "init":
        _build(args.source)
    elif cmd == "browse":
        _check_state()
        page = (SITE if INDEX.is_file() else ROOT / "explorer") / "index.html"
        if not page.is_file():
            raise ValueError("Missing explorer. Rerun install or init --source PATH.")
        url = page.as_uri()
        if args.key:
            _, row = lookup(args.key)
            url += "#" + str(row["number"])
        print(url, flush=True)
        if not args.print_only and not webbrowser.open(url):
            print("No browser opened. Paste the URL above into your browser.")
    elif cmd == "cut":
        motion.run(args)
    elif cmd == "doctor":
        _doctor()
    elif cmd == "search":
        _search(args)
    else:
        root, row = lookup(args.key)
        if cmd == "show":
            _show(args, root, row)
        elif cmd == "plan":
            _write_plan(args, root, row)
        elif cmd == "extract":
            print(project.extract(root, row, args.destination, args.second))
        elif cmd == "render":
            if row["id"] != "demo" and not args.trust_source:
                raise ValueError("Rendering runs external C++. Review the source, then pass --trust-source.")
            source, take = project.source_info(root, row, args.second)
            with tempfile.TemporaryDirectory(prefix="shotfoil-src-") as tmp:
                folder = Path(tmp) / "src"
                project.copy_code(folder, source)
                render.render(folder, take, args)


def _parser():
    p = argparse.ArgumentParser(prog="rushes.py", description="Shotfoil · Direct a C++ study, one edit at a time.")
    p.add_argument("--version", action="version", version=f"Shotfoil {__version__}")
    commands = p.add_subparsers(dest="command", required=True)
    commands.add_parser("install", help="fetch & verify the pinned 630-style library; no code runs")
    local = commands.add_parser("init", help="index an existing local library")
    local.add_argument("--source", required=True, type=Path)
    browse = commands.add_parser("browse", help="open the local visual explorer")
    browse.add_argument("key", nargs="?", help="optional style number, ID or demo")
    browse.add_argument("--print-only", action="store_true", help="print URL without launching a browser")
    motion.add_parser(commands)
    commands.add_parser("doctor", help="check local tools and catalog")
    search = commands.add_parser("search", help="rank styles by name, labels, subjects and camera")
    search.add_argument("words", nargs="*")
    search.add_argument("--limit", type=int, default=12)
    search.add_argument("--second", action="store_true", help="only styles with a second application")
    search.add_argument("--json", action="store_true")
    for name, help_text in (("show", "inspect one style and its files"),
                            ("plan", "turn a story into a frame-accurate edit sheet"),
                            ("extract", "create a new editable C++ project"),
                            ("render", "compile C++ and encode a silent H.264 MP4")):
        sub = commands.add_parser(name, help=help_text)
        sub.add_argument("key", help="style number, stable ID or demo")
        if name in ("show", "plan"):
            sub.add_argument("--json", action="store_true")
        if name == "plan":
            sub.add_argument("--story", required=True)
            sub.add_argument("--seconds", type=int, default=6)
            sub.add_argument("--aspect", choices=["16:9", "9:16", "4:5", "1:1", "2.39:1"], default="16:9")
            sub.add_argument("--out", type=Path, help="write a new file instead of stdout")
        if name in ("extract", "render"):
            sub.add_argument("--second", action="store_true", help="select the second application")
        if name == "extract":
            sub.add_argument("destination", type=Path, help="new project directory")
        if name == "render":
            render.options(sub)
            sub.add_argument("--trust-source", action="store_true", help="allow compilation and execution of external C++")
    return p


def main():
    parser = _parser()
    args = parser.parse_args()
    if args.command == "search" and not 1 <= args.limit <= 10000:
        parser.error("Choose --limit between 1 and 10000.")
    try:
        _dispatch(args)
    except (OSError, ValueError, KeyError, TypeError, RecursionError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Shotfoil: {exc}\n")
