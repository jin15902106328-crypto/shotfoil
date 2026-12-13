#!/usr/bin/env python3
"""Rebuild the FramePeak control pair using Shotfoil's own C++ scene.

From the repository root, pass --source examples/tidal-orrery/main.cpp
and --out a NEW directory. Requires Python 3.10+, a C++20 compiler,
ffmpeg with libx264/libwebp and ffprobe. No catalog or network is used.
"""
import argparse
import json
import os
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path
from hashlib import sha256

def adapt(src):
    """Selectively disable the far copper ring's depth test on one screen pass."""
    if sha256(src.read_bytes()).hexdigest() != "b40a4f7293f68f6900917afc8ab05e54d55e2e6fc72a3f145bca6605e6d44775":
        raise ValueError("Expected the unmodified Shotfoil Tidal Orrery source")
    code = src.read_text(encoding="utf-8")
    changes = [
      ("    void ring(int band) {", "    void ring(int band, bool leak = false) {"),
      ("if(z<0 && sq(px)+sq(py)<sq(MOON_RADIUS)) continue;",
       "if(z<0 && sq(px)+sq(py)<sq(MOON_RADIUS) && !leak) continue;"),
      ("if(z<0 && sq(u)+sq(v)<sq(MOON_RADIUS)) continue;",
       "if(z<0 && sq(u)+sq(v)<sq(MOON_RADIUS) && !leak) continue;"),
      ("    bool write() {\n        night(); moon(); ring(1); ring(0); horizon();",
       """    bool write(bool leak) {
        night(); moon(); ring(1);
        std::vector<Color> pass, clean;
        if(leak) pass=sky;
        ring(0); horizon();
        if(leak) {
            clean.swap(sky); sky.swap(pass);
            ring(0, true); horizon();
        }"""),
      ("            int idx=j*w+i;",
       """            // Only break the camera pass. Keep the reflected sky untouched.
            if(leak && j==sea && i==0) sky.swap(clean);
            int idx=j*w+i;"""),
      ("if(!Plate(w,h,f).write())", "if(!Plate(w,h,f).write(argv[1][0]=='b' && f>=36 && f<41))")
    ]
    for original, edited in changes:
        if code.count(original)!=1:
            raise ValueError("The reference scene has changed")
        code = code.replace(original,edited)
    return code


W, H, FPS, COUNT = 640, 360, 24, 72
FIRST, STOP = 36, 41
FRAME_BYTES = W * H * 3


def probe(movie):
    """Validate decoded frame timestamps, not just the header average."""
    cmd = ["ffprobe", "-v", "error", "-of", "json", "-show_entries",
           "stream=width,height,codec_name,pix_fmt,time_base,avg_frame_rate,nb_frames:"
           "frame=best_effort_timestamp", str(movie)]
    data = json.loads(subprocess.check_output(cmd))
    stream, = data["streams"]
    actual = tuple(stream[k] for k in ("width", "height", "codec_name", "pix_fmt",
                                       "avg_frame_rate", "nb_frames"))
    if actual != (W, H, "h264", "yuv420p", "24/1", str(COUNT)):
        raise ValueError(f"Unexpected stream: {actual}")
    tick = Fraction(stream["time_base"])
    pts = [int(f["best_effort_timestamp"]) * tick for f in data["frames"]]
    if pts != [Fraction(i, FPS) for i in range(COUNT)]:
        raise ValueError("Unexpected frame timestamps")


def compare(first, second, threshold):
    """Count different pixels in RGB24, with and without a noise threshold."""
    rows = []
    with first.open("rb") as left, second.open("rb") as right:
        for frame in range(COUNT):
            a, b = left.read(FRAME_BYTES), right.read(FRAME_BYTES)
            if not len(a) == len(b) == FRAME_BYTES:
                raise ValueError("Short frame")
            if a == b:
                continue
            x0, y0, x1, y1 = W, H, -1, -1
            n, outside, total = 0, 0, 0
            for j in range(0, FRAME_BYTES, 3):
                if a[j:j+3] == b[j:j+3]:
                    continue
                total += 1
                d = max(abs(a[k] - b[k]) for k in (j, j+1, j+2))
                y, x = divmod(j//3, W)
                if not (240 <= x < 400 and 48 <= y < 145):
                    outside = max(outside, d)
                if d >= threshold:
                    n += 1
                    x0, x1 = min(x0, x), max(x1, x)
                    y0, y1 = min(y0, y), max(y1, y)
            if n == 0:
                raise ValueError(f"No strong signal in changed frame {frame}")
            rows.append({"index": frame, "pts": f"{frame}/{FPS}",
                         "pixels_any": total, "pixels_at_threshold": n,
                         "threshold_bbox_xyxy_inclusive": [x0, y0, x1, y1],
                         "maximum_channel_delta_outside_padded_region": outside})
        if left.read(1) or right.read(1):
            raise ValueError("Unexpected trailing frames")
    if [row["index"] for row in rows] != list(range(FIRST, STOP)):
        raise ValueError("Change outside the planted interval, or missing frame")
    return {"threshold": threshold, "identical_count": COUNT - len(rows), "changed": rows}


def encode(raw, movie):
    # Independent I frames across the change and on recovery; narrow slices
    # keep intra prediction local. The decoded comparison is authoritative.
    subprocess.run([
        "ffmpeg", "-nostdin", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-framerate", str(FPS), "-i", str(raw), "-an",
        "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-c:v", "libx264", "-threads", "2", "-preset", "medium", "-qp", "32",
        "-g", "36", "-bf", "0", "-x264-params",
        "scenecut=0:rc-lookahead=0:sync-lookahead=0:cabac=0:trellis=0:subme=5:psy=0:slice-max-mbs=8",
        "-force_key_frames", "expr:between(n,36,41)", "-colorspace", "bt709",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart",
        str(movie)], check=True)
    probe(movie)


def report(scratch, output):
    raw = compare(scratch / "a.rgb", scratch / "b.rgb", 1)
    if any(row["maximum_channel_delta_outside_padded_region"] for row in raw["changed"]):
        raise ValueError("Injected C++ change escaped the moon region")
    for name in ("before", "after"):
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(output / (name + ".mp4")),
                        "-pix_fmt", "rgb24", "-f", "rawvideo", str(scratch / (name + ".decoded"))],
                       check=True)
    dec = compare(scratch / "before.decoded", scratch / "after.decoded", 24)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(output / "after.mp4"),
                    "-vf", r"select=eq(n\,37)", "-frames:v", "1", "-c:v", "libwebp",
                    "-quality", "95", str(output / "poster.webp")], check=True)
    files = ["before.mp4", "after.mp4", "poster.webp"]
    evidence = {
        "name": "Tidal Orrery / camera-pass depth order",
        "fixture": "Far copper ring incorrectly visible in front of the moon; reflection unchanged.",
        "indexing": "zero-based; times follow frame start; stop is exclusive",
        "width": W, "height": H, "fps": FPS, "frames": COUNT, "audio": False,
        "first_frame": FIRST, "last_frame_inclusive": STOP-1,
        "start_seconds": "36/24", "stop_seconds_exclusive": "41/24",
        "duration_seconds": "5/24", "poster": "after.mp4 frame 37",
        "padded_region_xyxy_inclusive": [240,48,399,144],
        "metric": "Max absolute RGB channel delta per pixel (8-bit).",
        "raw_rgb24": raw, "decoded_rgb24": dec,
        "sha256": {name: sha256((output / name).read_bytes()).hexdigest() for name in files}}
    (output / "truth.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("examples/tidal-orrery/main.cpp"))
    parser.add_argument("--out", type=Path, required=True, help="new folder, never overwritten")
    args = parser.parse_args()
    output = args.out.absolute()
    patched = adapt(args.source)
    if output.exists() or output.is_symlink():
        parser.error("Choose a fresh output directory.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        scratch = Path(tmp)
        dest = scratch / "demo"
        dest.mkdir()
        src, exe = scratch / "control.cpp", scratch / "control"
        src.write_text(patched, encoding="utf-8")
        subprocess.run([os.environ.get("CXX", "g++"), "-std=c++20", "-O3",
                        "-fno-math-errno", "-ffp-contract=fast", str(src), "-o", str(exe)], check=True)
        for take, name in (("a","before"), ("b","after")):
            raw = scratch / (take + ".rgb")
            with raw.open("xb") as out:
                subprocess.run([str(exe), take, str(W), str(H), "0", str(COUNT)], stdout=out, check=True)
            encode(raw, dest / (name + ".mp4"))
        report(scratch, dest)
        if output.exists() or output.is_symlink():
            raise FileExistsError(output)
        dest.rename(output)
    print(f"{output}: exactly frames {FIRST} through {STOP-1} changed; see truth.json")


if __name__ == "__main__":
    main()
