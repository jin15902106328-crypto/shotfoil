"""Compile a reviewed C++ shot and encode its RGB24 output with FFmpeg.

This file is self-contained: an extracted project can keep it without the CLI.
Only source files are compiled; no build scripts or command strings are loaded.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def compiler() -> str | None:
    cxx = os.environ.get("CXX")
    if cxx:
        return shutil.which(cxx)
    return shutil.which("clang++") or shutil.which("g++") or shutil.which("c++")


def options(parser):
    parser.add_argument("--out", type=Path, required=True, help="new .mp4 path (never overwritten)")
    parser.add_argument("--width", type=int, default=960, help="multiple of 32, 64–4096; 16:9")
    parser.add_argument("--start", type=int, default=0, help="first frame, numbered from zero")
    parser.add_argument("--frames", type=int, help="frames to render (default: through frame 143)")


def fresh(path: Path):
    if path.exists() or path.is_symlink():
        raise ValueError(f"{path} already exists. Choose a new path.")


def _arguments(take: str, w: int, h: int, first: int, count: int) -> list[str]:
    # In the 16 second applications, a few renderers have a different ABI.
    if take == "time-first":
        return [str(first), str(count), str(w)]
    base = [str(w), str(h), str(first), str(count)]
    if take == "variant-two":
        return base + ["2"]
    if take == "plain":
        return base
    if take not in ("a", "b", "c", "d"):
        raise ValueError("Unsupported take. Check shotfoil.json.")
    return [take] + base


def _encode(exe: Path, arguments: list[str], folder: Path, tmp: Path,
            width: int, height: int, frames: int):
    env = os.environ.copy()
    for name in ("STUDY_CONTROL", "ANGLE", "POSE"):
        env.pop(name, None)
    encode = [
        "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
        "-framerate", "24", "-i", "pipe:0", "-an",
        "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-c:v", "libx264", "-threads", "3", "-preset", "medium", "-crf", "17",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-movflags", "+faststart", str(tmp)
    ]
    with subprocess.Popen([str(exe)] + arguments, cwd=folder, env=env,
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE) as draw:
        try:
            encoded = subprocess.run(encode, stdin=draw.stdout, check=False)
        finally:
            draw.stdout.close()
        if draw.wait() or encoded.returncode:
            raise ValueError("Render or encode failed. No movie was saved.")
    info = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,nb_frames,r_frame_rate",
        "-of", "json", str(tmp)
    ])
    streams = json.loads(info)["streams"]
    expected = {"width": width, "height": height, "nb_frames": str(frames), "r_frame_rate": "24/1"}
    if len(streams) != 1 or any(streams[0].get(k) != v for k, v in expected.items()):
        raise ValueError("The encoded movie failed its dimensions, rate or frame-count check.")


def render(folder: Path, take: str, args):
    """Run only after the caller has established that the C++ is trusted."""
    dst = args.out.expanduser().absolute()
    fresh(dst)
    if dst.suffix.lower() != ".mp4":
        raise ValueError("Choose a .mp4 output.")
    width, first = args.width, args.start
    count = args.frames if args.frames is not None else 144 - first
    if width % 32 or not 64 <= width <= 4096:
        raise ValueError("Width must be a multiple of 32 between 64 and 4096.")
    if not (0 <= first < 144 and 1 <= count <= 144 - first):
        raise ValueError("The shot spans frames 0–143. Adjust --start or --frames.")
    height = width * 9 // 16
    arguments = _arguments(take, width, height, first, count)
    cxx = compiler()
    if not cxx or not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise ValueError("Install a C++20 compiler, FFmpeg (libx264) and ffprobe. Check CXX.")
    if os.name == "nt":
        raise ValueError("For rendering use Linux, macOS or WSL2, not native Windows.")
    sources = sorted(folder.glob("*.cpp"))
    if not sources or any(p.is_symlink() or not p.is_file() for p in sources):
        raise ValueError("Expected ordinary .cpp files in the project src directory.")
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="shotfoil-") as work:
        exe = Path(work) / "render"
        cmd = [cxx, "-std=c++20", "-O3", "-fno-math-errno", "-ffp-contract=fast",
               "-Wno-narrowing", *(str(p.absolute()) for p in sources), "-o", str(exe)]
        subprocess.run(cmd, cwd=folder, check=True)
        movie = Path(work) / "movie.mp4"
        _encode(exe, arguments, folder, movie, width, height, count)
        # Exclusive creation also protects against a path appearing during a long render.
        with movie.open("rb") as incoming, dst.open("xb") as output:
            try:
                shutil.copyfileobj(incoming, output)
                output.flush()
            except BaseException:
                dst.unlink(missing_ok=True)
                raise
    unit = "frame" if count == 1 else "frames"
    print(f"{dst} · {width}×{height} · {count} {unit} @ 24 fps")


def main():
    parser = argparse.ArgumentParser(description="Render the C++ in this project. Review src/ first.")
    options(parser)
    parser.add_argument("--trust-source", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    folder = Path(__file__).resolve().parent
    try:
        data = json.loads((folder / "shotfoil.json").read_text(encoding="utf-8"))
        render(folder / "src", data["take"], args)
    except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Render: {exc}\n")


if __name__ == "__main__":
    main()
