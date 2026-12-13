#!/usr/bin/env python3
"""Black-box smoke test for a clean Shotfoil checkout, using the actual CLI.

  python3 tests/smoke.py
  python3 tests/smoke.py --render
  python3 tests/smoke.py --source /path/to/630-style-checkout
  python3 tests/smoke.py --source /path/to/630-style-checkout --render --trust-source

The last command compiles and runs third-party C++. Only use a checkout that
you have reviewed and trust. All work products live in a temporary directory.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
# Shared units, including a non-default take and a five-file build, then
# standalone builds. This is sampling; it does not render all 630 movies.
SAMPLES = (1, 50, 277, 500, 510, 630)
STORY = "潮水退去，一盏灯浮出海面。"


def check(ok, message):
    if not ok:
        raise AssertionError(message)


def run(argv, cwd, *, reject=False):
    result = subprocess.run(
        list(map(str, argv)), cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True,
        env={**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"},
        text=True, encoding="utf-8", errors="replace", timeout=300,
    )
    text = result.stdout + result.stderr
    check((result.returncode != 0) == reject and "Traceback (" not in text,
          f"Unexpected status {result.returncode}: {argv}\n{text[-2000:]}")
    return text


def inspect_movie(movie, frames):
    """Count and decode frames; reject a frozen stream or an incorrect timeline."""
    data = run(["ffprobe", "-v", "error", "-count_frames",
                "-show_streams", "-of", "json", movie], movie.parent)
    streams = json.loads(data)["streams"]
    check(len(streams) == 1, "Expected exactly one silent video stream")
    stream = streams[0]
    props = ("codec_name", "pix_fmt", "width", "height", "avg_frame_rate", "nb_read_frames")
    actual = tuple(stream.get(k) for k in props)
    check(actual == ("h264", "yuv420p", 320, 180, "24/1", str(frames)),
          f"Unexpected media properties: {actual}")
    result = run(["ffmpeg", "-v", "error", "-nostdin", "-xerror", "-i", movie,
                  "-map", "0:v:0", "-threads", "1", "-f", "framemd5", "-"], movie.parent)
    hashes = [line.rsplit(",", 1)[-1].strip() for line in result.splitlines()
              if line and not line.startswith("#")]
    check(len(hashes) == frames and len(set(hashes)) > 1,
          f"{movie.name}: corrupt or static video")
    print(f"PASS  {movie.name}: {frames} decoded H.264 frames at 320x180, 24 fps", flush=True)
    return hashes


def full_inventory(source, catalog):
    report = json.loads(catalog.read_bytes())
    check(not report.get("issues"), "Unexpected catalog issues")
    rows = report["styles"]
    check(len(rows) == 630 and {r["number"] for r in rows} == set(range(1, 631)),
          "Expected complete reference edition, #1 through #630")
    check(len({r["id"] for r in rows}) == 630, "Duplicate stable IDs")
    check(len({r["source"] for r in rows}) == 255, "Unexpected shared-source mapping")
    result = {}
    for row in rows:
        n = row["number"]
        path = (source / row["recipe"]).resolve(strict=True)
        check(source in path.parents and path.name == f"{n}.json", f"#{n}: invalid recipe path")
        doc = json.loads(path.read_bytes())
        check((n, row["id"], row["name"]) == (doc["number"], doc["id"], doc["style"]),
              f"#{n}: recipe mismatch")
        group = doc["id"][:-1]
        folder = doc["id"] if doc.get("extension") else group
        unit = (source / row["source"]).resolve(strict=True)
        check(source in unit.parents and unit.name == folder, f"#{n}: wrong source")
        if doc.get("extension"):
            unit = (unit / "src" / group).resolve(strict=True)
        check(source in unit.parents and any(unit.glob("*.cpp")), f"#{n}: missing C++")
        for field in ("main", "start"):
            filename, line = doc["entry"][field].rsplit(":", 1)
            target = (unit / filename).resolve(strict=True)
            check(target.parent == unit and 1 <= int(line) <= len(target.read_bytes().splitlines()),
                  f"#{n}: invalid {field} location")
        still = (source / row["still"]).resolve(strict=True)
        check(source in still.parents and still.name == f"{n}.webp", f"#{n}: wrong still")
        with still.open("rb") as f:
            head = f.read(12)
        check(head[:4] == b"RIFF" and head[8:] == b"WEBP" and
              int.from_bytes(head[4:8], "little") + 8 == still.stat().st_size,
              f"#{n}: invalid WebP container")
        result[n] = doc
    print("PASS  630 recipe/ID/source/still/entry mappings (255 C++ build directories)")
    return result


def test(args, tmp):
    # Avoid changing an existing index or accidentally relying on local caches.
    app = tmp / "Shotfoil 临时目录"
    app.mkdir()
    for name in ("rushes", "examples", "explorer"):
        shutil.copytree(ROOT / name, app / name, ignore=shutil.ignore_patterns("__pycache__"))
    for name in ("rushes.py", "README.md", "LICENSE", "LICENSE.petergpt", "NOTICE.md", "index.html"):
        if (ROOT / name).is_file():
            shutil.copyfile(ROOT / name, app / name)
    work = tmp / "working directory"
    work.mkdir()

    def cli(*params, reject=False):
        return run([sys.executable, "-B", app / "rushes.py", *params], work, reject=reject)

    def study(key):
        project = work / f"study {key}"
        cli("extract", key, project)
        check((project / "render.py").is_file() and any((project / "src").glob("*.cpp")),
              "Missing editable project")
        sentinel = project / "preserve.txt"
        sentinel.write_bytes(b"preserve")
        cli("extract", key, project, reject=True)
        check(sentinel.read_bytes() == b"preserve", "Overwrote existing project")
        return project

    def movie(key, frame, length, *, project=None):
        out = work / f"{key}.mp4"
        params = ["--width", "320", "--start", str(frame), "--frames", str(length), "--out", out]
        if project is None:
            cli("render", key, *params, *([] if key == "demo" else ["--trust-source"]))
        else:
            run([sys.executable, "-B", project / "render.py", *params], work)
        return inspect_movie(out, length)

    cli("--help")
    cli("doctor")
    cli("browse", "--help")
    check(cli("show", "demo").strip(), "Empty demo description")
    check(STORY in cli("plan", "demo", "--story", STORY), "Lost the user's brief")
    plan = json.loads(cli("plan", "demo", "--story", STORY, "--seconds", "10",
                          "--aspect", "9:16", "--json"))
    cuts = [(b["start"], b["end"]) for b in plan["beats"]]
    check(plan["aspect"] == "9:16" and plan["fps"] == 24 and len(cuts) == 3 and
          [i for a, b in cuts for i in range(a, b + 1)] == list(range(240)),
          "Incorrect vertical shot plan or frame boundaries")
    demo = study("demo")
    collision = work / "existing.mp4"
    collision.write_bytes(b"preserve")
    cli("render", "demo", "--out", collision, reject=True)
    check(collision.read_bytes() == b"preserve", "Overwrote existing movie")
    print("PASS  clean demo CLI, Unicode brief, editable project, overwrite protection")
    if args.render:
        original = movie("demo", 0, 144)
        source = demo / "src" / "main.cpp"
        edited, count = re.subn(r"(MOON_RADIUS\s*=\s*)[\d.]+f", r"\g<1>0.115f",
                                source.read_text(encoding="utf-8"), count=1)
        check(count == 1, "Demo editable MOON_RADIUS parameter not found")
        source.write_text(edited, encoding="utf-8")
        revised = movie("edited", 0, 144, project=demo)
        check(original != revised, "Editing the example did not change its rendered frames")
        print("PASS  editable demo: changed C++ produced a different film")
    if not args.source:
        return

    source = args.source.expanduser().resolve(strict=True)
    cli("init", "--source", source)
    records = full_inventory(source, app / ".rushes/catalog.json")
    check(cli("browse", "510", "--print-only").strip().endswith("index.html#510"),
          "Broken local deep link")
    check(json.loads(cli("search", "night", "--json")), "No search results")
    hits = json.loads(cli("search", "数字雨", "--json"))
    check(hits and hits[0]["number"] == 510, "Chinese lookup did not match")
    check(cli("show", "#510") == cli("show", records[510]["id"]), "Unstable ID lookup")
    second = json.loads(cli("search", "--second", "--limit", "20", "--json"))
    check(len(second) == 16, "Expected all 16 alternate subjects")
    cli("show", "99999", reject=True)
    brief = work / "story 中文.md"
    cli("plan", "510", "--story", STORY, "--out", brief)
    cli("plan", "510", "--story", "no overwrite", "--out", brief, reject=True)
    check(STORY in brief.read_text(encoding="utf-8"), "Lost or overwrote the user's brief")
    refused = work / "not-authorized.mp4"
    reason = cli("render", "510", "--out", refused, reject=True)
    check("--trust-source" in reason and not refused.exists(), "Trust gate failed")
    print("PASS  external C++ render refused without --trust-source")
    for n in SAMPLES:
        record = records[n]
        check(record["style"] in cli("show", str(n)), f"#{n}: wrong CLI title")
        project = study(str(n))
        check(json.loads((project / "recipe.json").read_bytes())["id"] == record["id"],
              f"#{n}: wrong extracted project")
        if args.render and args.trust_source:
            start = max(0, min(140, record["recipe"]["frame"] - 2))
            if n == 510:
                movie(str(n), 0, 144)
                movie("study-510", start, 4, project=project)
            else:
                movie(str(n), start, 4)
    print("PASS  selected style lookup and editable extraction:", *SAMPLES)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="External 630-style reference checkout")
    parser.add_argument("--render", action="store_true", help="Compile and validate MP4s")
    parser.add_argument("--trust-source", action="store_true",
                        help="Also compile and run selected third-party C++ projects")
    args = parser.parse_args()
    if args.trust_source and not (args.source and args.render):
        parser.error("--trust-source needs --source and --render")
    with tempfile.TemporaryDirectory(prefix="shotfoil-") as folder:
        test(args, Path(folder))
