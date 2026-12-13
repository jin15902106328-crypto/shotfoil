"""Cut a single 24 fps plate using Shotfoil's editable, inclusive beat map."""
from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
import subprocess
import tempfile
import unicodedata

from .render import fresh

FPS = 24
ASPECTS = {"16:9": 16/9, "9:16": 9/16, "4:5": 4/5, "1:1": 1, "2.39:1": 2.39}
# Only accept a caller-selected local MP4. No playlists or external movie references.
_MOV = ["-protocol_whitelist", "file", "-f", "mov", "-enable_drefs", "0",
        "-use_absolute_path", "0"]
_FF = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror"]


def add_parser(commands):
    sub = commands.add_parser("cut", help="validate a JSON plan and export an edit or cut a local plate")
    sub.add_argument("plan", type=Path, help="editable JSON from plan --json")
    sub.add_argument("--out", type=Path, required=True, help="new edit directory")
    sub.add_argument("--plate", type=Path, help="also cut this local 24 fps MP4 into a silent movie")


def _unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate key in cut plan.")
    return data


def validate(data: dict) -> dict:
    """Preserve notes; return a new plan with explicit cut defaults."""
    if not isinstance(data, dict) or type(data.get("fps")) is not int or data["fps"] != FPS:
        raise ValueError("Use a 24 fps Shotfoil JSON plan.")
    seconds, beats = data.get("seconds"), data.get("beats")
    if type(seconds) is not int or not 3 <= seconds <= 120 or data.get("aspect") not in ASPECTS:
        raise ValueError("Expected 3–120 whole seconds and a supported plan aspect.")
    if not isinstance(beats, list) or not 1 <= len(beats) <= 60:
        raise ValueError("Provide 1–60 beats.")
    rows, cursor = [], 0
    for i, beat in enumerate(beats, 1):
        if not isinstance(beat, dict):
            raise ValueError(f"Beat {i}: expected a JSON object.")
        start, end = beat.get("start"), beat.get("end")
        if type(start) is not int or type(end) is not int or start != cursor or end < start:
            raise ValueError(f"Beat {i}: use inclusive integer frames starting at {cursor}.")
        source = beat.get("source_start", start)
        if type(source) is not int or source < 0 or source + end - start >= 120 * FPS:
            raise ValueError(f"Beat {i}: source range must fit frames 0–2879.")
        transition = beat.get("transition", "cut")
        if transition not in ("cut", "dip") or (i == 1 and transition == "dip"):
            raise ValueError(f"Beat {i}: use cut or dip; start with a cut.")
        overlay = beat.get("overlay", "")
        if (not isinstance(overlay, str) or len(overlay) > 80 or
                any(c in "<>{}\\" or unicodedata.category(c) in {"Cc", "Cf", "Cs", "Zl", "Zp"}
                    for c in overlay)):
            raise ValueError(f"Beat {i}: use up to 80 plain characters, no markup or backslashes.")
        rows.append(dict(beat, source_start=source, transition=transition, overlay=overlay.strip()))
        cursor = end + 1
    if cursor != seconds * FPS:
        raise ValueError(f"Last inclusive frame must be {seconds * FPS - 1}.")
    for i, row in enumerate(rows):
        ramps = int(row["transition"] == "dip") + int(_out_dip(rows, i))
        if row["end"] - row["start"] < 3 * ramps:
            raise ValueError(f"Beat {i+1}: need at least {1 + 3 * ramps} frames for these dips.")
    return {**data, "beats": rows}


def _out_dip(rows, i):
    return i + 1 < len(rows) and rows[i+1]["transition"] == "dip"


def _stamp(frame, kind="edl"):
    seconds, sub = divmod(frame, FPS)
    clock = f"{seconds//3600:02}:{seconds//60%60:02}:{seconds%60:02}"
    if kind == "srt":
        return f"{clock},{(sub*1000 + 12)//FPS:03}"
    if kind == "ass":
        # A subtitle boundary must not slip onto the next video frame.
        return f"{clock[1:]}.{sub*100//FPS:02}"
    return f"{clock}:{sub:02}"


def _sidecars(rows):
    edl = ["TITLE: SHOTFOIL", "FCM: NON-DROP FRAME", ""]
    captions = []
    for i, row in enumerate(rows, 1):
        first, stop, src = row["start"], row["end"] + 1, row["source_start"]
        times = " ".join(_stamp(n) for n in (src, src + stop - first, first, stop))
        edl.append(f"{i:03}  PLATE    V     C        {times}")
        if row["transition"] == "dip":
            edl.append("* SHOTFOIL: DIP TO BLACK AT CUT; RECREATE ON CONFORM")
        edl.append("")
        if row["overlay"]:
            times = f"{_stamp(first, 'srt')} --> {_stamp(stop, 'srt')}"
            captions.append(f"{len(captions)+1}\n{times}\n{row['overlay']}\n\n")
    return "\n".join(edl), "".join(captions)


def _ass(rows, aspect):
    # Text stays in an isolated file, never on the command line or in a filter expression.
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {round(720 * ASPECTS[aspect])}
PlayResY: 720
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cut,sans-serif,44,&H00FFFFFF,&H00FFFFFF,&H30140E09,&H80000000,0,0,0,0,100,100,0,0,3,6,0,2,32,32,64,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    return header + "".join(
        f"Dialogue: 0,{_stamp(r['start'], 'ass')},{_stamp(r['end']+1, 'ass')},"
        f"Cut,,0,0,0,,{r['overlay']}\n" for r in rows if r["overlay"]
    )


def _probe(movie, aspect):
    if movie.suffix.lower() != ".mp4" or movie.is_symlink() or not movie.is_file():
        raise ValueError("Select an ordinary local MP4 file.")
    cmd = ["ffprobe", "-v", "error", *_MOV, "-i", str(movie.absolute()), "-select_streams", "v:0",
           "-of", "json", "-show_entries"]
    meta = "stream=width,height,avg_frame_rate,r_frame_rate,nb_frames,time_base,sample_aspect_ratio"
    streams = json.loads(subprocess.check_output([*cmd, meta])).get("streams", [])
    if not streams:
        raise ValueError("No video in plate.")
    s = streams[0]
    w, h, n = s["width"], s["height"], int(s.get("nb_frames", 0))
    if not (0 < w <= 4096 and 0 < h <= 4096 and w % 2 == h % 2 == 0 and
            abs(w - h * ASPECTS[aspect]) <= 2 and s.get("sample_aspect_ratio", "1:1") in ("1:1", "N/A")):
        raise ValueError("Plate must match the plan aspect, with even dimensions up to 4096 and square pixels.")
    if not 1 <= n <= FPS * 120 or s["avg_frame_rate"] != "24/1" or s["r_frame_rate"] != "24/1":
        raise ValueError("Expected a constant 24 fps MP4 up to 120 s.")
    pts = json.loads(subprocess.check_output([*cmd, "frame=best_effort_timestamp"])).get("frames", [])
    tick = Fraction(s["time_base"]) * FPS
    if len(pts) != n or any((int(f["best_effort_timestamp"]) -
                             int(pts[0]["best_effort_timestamp"])) * tick != i for i, f in enumerate(pts)):
        raise ValueError("Plate timestamps are not a complete constant-rate sequence.")
    return w, h, n


def _movie(plate, plan, folder):
    rows, aspect = plan["beats"], plan["aspect"]
    w, h, n = _probe(plate, aspect)
    for i, r in enumerate(rows, 1):
        if r["source_start"] + r["end"] - r["start"] >= n:
            raise ValueError(f"Beat {i} exceeds the {n}-frame plate. Edit source_start or shorten the beat.")
    filters = []
    if any(r["overlay"] for r in rows):
        (folder / "text.ass").write_text(_ass(rows, aspect), encoding="utf-8")
        filters = ["-vf", "ass=text.ass"]
    write = [*_FF, "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{w}x{h}", "-framerate", "24",
             "-i", "pipe:0", "-an", *filters, "-c:v", "libx264", "-threads", "3", "-crf", "17",
             "-movflags", "+faststart", "cut.mp4"]
    # Stream one beat at a time so out-of-order source ranges don't buffer the entire cut in RAM.
    with subprocess.Popen(write, cwd=folder, stdin=subprocess.PIPE) as writer:
        try:
            for i, r in enumerate(rows):
                start, count = r["source_start"], r["end"] + 1 - r["start"]
                fx = [f"trim=start_frame={start}:end_frame={start+count}", "setpts=PTS-STARTPTS"]
                if r["transition"] == "dip":
                    fx.append("fade=in:0:3")
                if _out_dip(rows, i):
                    fx.append(f"fade=out:{count-3}:3")
                read = [*_FF, *_MOV, "-noautorotate", "-i", str(plate.absolute()), "-map", "0:v:0",
                        "-an", "-sn", "-vf", ",".join(fx), "-frames:v", str(count),
                        "-pix_fmt", "yuv420p", "-threads", "1", "-f", "rawvideo", "pipe:1"]
                subprocess.run(read, stdout=writer.stdin, check=True)
        finally:
            writer.stdin.close()
        if writer.wait():
            raise ValueError("Cut failed. Check FFmpeg/libx264 and, for captions, the ass filter.")
    (folder / "text.ass").unlink(missing_ok=True)
    if _probe(folder / "cut.mp4", aspect) != (w, h, FPS * plan["seconds"]):
        raise ValueError("Cut failed the dimension, rate or frame count check.")


def run(args):
    src, dst = args.plan.expanduser(), args.out.expanduser().absolute()
    fresh(dst)
    if src.is_symlink() or not src.is_file() or src.stat().st_size > 1024 * 1024:
        raise ValueError("Select a regular JSON plan up to 1 MiB.")
    plan = validate(json.loads(src.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique))
    edl, srt = _sidecars(plan["beats"])
    text = json.dumps(plan, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent, prefix=".shotfoil-cut-") as work:
        folder = Path(work) / "edit"
        folder.mkdir()
        for name, body in (("plan.json", text), ("cut.edl", edl), ("captions.srt", srt)):
            (folder / name).write_text(body, encoding="utf-8", newline="\n")
        if args.plate:
            _movie(args.plate.expanduser(), plan, folder)
        fresh(dst)
        folder.rename(dst)
    print(f"{dst} · {len(plan['beats'])} beats · {plan['seconds'] * FPS} frames @ 24 fps"
          + (" · silent cut.mp4" if args.plate else " · edit files only"))
