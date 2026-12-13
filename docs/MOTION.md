# Cut a plate with an editable beat sheet

A **plate** is the existing movie you want to recut. The included six-second example opens on the middle two seconds, dips to black, returns to the first two seconds and ends on the last two. It uses the original Tidal Orrery example and needs no library download.

From the folder containing `rushes.py`, use Python 3.10+, ffprobe and FFmpeg with `libx264` and the `ass` filter for captions. The plate is already rendered:

```sh
python3 rushes.py cut examples/eclipse-cut.json --plate explorer/orrery.mp4 --out take-01
```

Open `take-01/cut.mp4` and watch the dip at 2 seconds. In `take-01/plan.json`, change the second beat’s `transition` from `dip` to `cut`, or edit the captions. Use the original plate again so the text and compression are applied only once:

```sh
python3 rushes.py cut take-01/plan.json --plate explorer/orrery.mp4 --out take-02
```

## Start from your own story

```sh
python3 rushes.py plan demo --story "Arrival → Eclipse → Return" --json --out story.json
python3 rushes.py cut story.json --out edit-map
```

Without `--plate`, validation and export use Python alone. The normalized copy in `edit-map/plan.json` preserves direction notes and exposes editable defaults. A fresh plan plays straight through; change the source ranges, transition or overlay to see a difference. The story does not generate new footage.

| Field | Rule at 24 fps |
| --- | --- |
| `seconds` | Whole seconds, 3–120. Use 6 for the complete demo. |
| `aspect` | `16:9`, `9:16`, `4:5`, `1:1` or `2.39:1`. The demo renders at 16:9. |
| `beats` | 1–60 entries. `start` and `end` are **inclusive**, zero-based integer timeline frames. Cover all frames in order, without gaps or overlaps. |
| `source_start` | First decoded frame in the plate; defaults to `start`. The same number of frames plays at normal speed. Source ranges can repeat. |
| `transition` | Incoming `cut` (default) or `dip`. First beat starts with a cut. Each dip uses a three-frame ramp on each side, with black on the incoming cut frame. Allow ≥4 frames on each side, ≥7 for a beat between two dips. Duration stays fixed. |
| `overlay` | Plain single-line caption for the entire beat. Empty hides it. Up to 80 characters; no controls, angle or curly brackets, or backslashes. Captions sit above the transition. |

The first source frame is zero even if you rendered a range with `--start`. For example, if you render frames 48–95, the plate contains frames 0–47. The cutter rejects a missing source range rather than silently freezing, stretching or looping a shot.

## What transfers

- **plan.json** is the editable Shotfoil record, including transitions and captions.
- **cut.edl** contains a CMX-style, 24 fps non-drop, single-track **straight-cut** list. Relink reel `PLATE` to the source movie with starting timecode `00:00:00:00`. EDL out-points are exclusive: frames 0–23 become `00:00:00:00` through `00:00:01:00`. Recreate dips from the comments if conforming elsewhere.
- **captions.srt** holds only nonempty overlays, timed to the nearest millisecond. Import separately with a clean plate; do not double-caption the rendered cut.
- **cut.mp4**, only with `--plate`, is a silent H.264 render with the transitions and captions baked in. Audio is not copied. No native editing-project or third-party application compatibility is assumed.

Supply a regular local, constant 24 fps MP4 up to 120 seconds with square pixels, matching unrotated aspect and even dimensions up to 4096 per side. Rendering needs FFmpeg with libx264 and ffprobe, plus the FFmpeg `ass` filter and suitable local fonts when captions are present. Font appearance can differ by computer. The planner and editor never execute instructions from the JSON. Existing output directories are not replaced.

To rerun the compiler → render → edit test on Linux, macOS or WSL:

```sh
SHOTFOIL_TEST_CUT=1 python3 -m unittest discover -s tests -p test_motion.py -v
```
