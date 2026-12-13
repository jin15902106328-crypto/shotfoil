# FramePeak by Shotfoil

**Compare two videos offline.** FramePeak samples both clips and ranks the largest visual differences. Click a peak to see that moment in both videos. Your videos stay on your computer.

**[Download FramePeak.html (2.32 MiB)](https://github.com/lateyoungcrypto/shotfoil/releases/download/v0.2.0/FramePeak.html)** · **[15-second demo (MP4)](https://raw.githubusercontent.com/lateyoungcrypto/shotfoil/main/docs/FramePeak-by-Shotfoil-15s.mp4)** · [简体中文](README.zh-CN.md) · [How it works](renderdiff/README.md)

Open the file in desktop Chrome or Edge with H.264 support. No installation or account needed.

[![15-second FramePeak demo: the split view shows a copper ring crossing the moon in B. The graph peaks at frame 40.](docs/FramePeak-by-Shotfoil.webp)](https://raw.githubusercontent.com/lateyoungcrypto/shotfoil/main/docs/FramePeak-by-Shotfoil-15s.mp4)

- **Try the built-in pair.** Choose **Find the changed frames**. For five frames, a copper ring passes in front of the moon instead of behind it. Drag the divider across the moon, then turn on **Difference** to isolate the ring.
- **Check your own edit.** Drop in two videos with matching framing and the same constant frame rate. **Set the frame rate manually** (24, 25, 30, 50 or 60 fps), then click **Analyze pair**. FramePeak defaults to 24 fps and does not detect the rate.

FramePeak samples up to 720 positions, so it can miss brief changes in longer clips. Peaks show pixel differences, not necessarily mistakes. [Five-frame test](renderdiff/demo/README.md) · [Source ZIP](https://github.com/lateyoungcrypto/shotfoil/archive/refs/heads/main.zip) (open `renderdiff/index.html` after extraction)

## Make a shot

[Tidal Orrery MP4](explorer/orrery.mp4) · [C++ scene](examples/tidal-orrery/main.cpp) · [Agent skill](skills/shotfoil/SKILL.md) · [Release notes](docs/RELEASE_NOTES.md)

**Find a look, write a shot brief, then open the C++ and change the shot.** Shotfoil pairs a local style browser with an editable renderer. Start with the original six-second scene below, or connect the 630-style [C++ 3D Styles](https://github.com/petergpt/cpp-3d-styles) library.

[![Two renders of Tidal Orrery. The left moon has radius 0.185; the right moon has radius 0.115. More of the far ring is visible on the right.](docs/eclipse-ab.webp)](explorer/orrery.mp4)

*Tidal Orrery* · Same camera and timing. Only `MOON_RADIUS` changed. Watch the blue arc disappear behind the moon.

## Try it without a toolchain

[Download the source ZIP](https://github.com/lateyoungcrypto/shotfoil/archive/refs/heads/main.zip), unzip it, and open **`explorer/index.html`** in a browser. The original scene works offline, no Python or compiler needed.

If you already have the **full offline ZIP** from [Releases](https://github.com/lateyoungcrypto/shotfoil/releases), open `OPEN.html` instead. Keep the hidden `.rushes/` directory alongside it for the 630-style catalog.

In the original demo, click **Compare** and drag across frame 36. Select **Make a brief** to describe a new shot, or **Commands** to see CLI examples.

![Shotfoil’s local style desk with the Tidal Orrery preview, shot details and frame strip](docs/explorer.png)

## Make your first cut in one command

From the folder containing `rushes.py`, recut the bundled movie with the [example plan](examples/eclipse-cut.json). No compiler, library download or browser export needed. Use Python 3.10+, ffprobe and FFmpeg with `libx264` and the `ass` filter for captions. No pip packages are required.

```sh
python3 rushes.py cut examples/eclipse-cut.json --plate explorer/orrery.mp4 --out take-01
```

Open **`take-01/cut.mp4`**. Look for “HIGH WATER”, a dip to black at 2 seconds, then “EBB”. The six-second edit is silent. Use a new output folder for each run.

### Try your own timing

In `explorer/index.html`, choose **Edit timing**. Select **6 s** and **16:9**, check **Reverse source order**, and set the second transition to **Dip to black**. Click **Download plan.json**. Save the latest download as `plan.json` next to `rushes.py`, not inside `explorer/`. Run this in the same folder as `rushes.py`:

```sh
python3 rushes.py cut plan.json --plate explorer/orrery.mp4 --out edit-01
```

Play `edit-01/cut.mp4`. Without `--plate explorer/orrery.mp4`, Python alone exports the plan, edit list and subtitles, not a movie. [Motion guide](docs/MOTION.md)

## Render a second take from C++

For this step, use Linux, macOS or WSL2 and add a C++20 compiler (`g++` or `clang++`) to the tools above.

```sh
python3 rushes.py doctor
python3 rushes.py render demo --out take-a.mp4
python3 rushes.py extract demo study-demo
```

In `study-demo/src/main.cpp`, change one line:

```diff
-constexpr float MOON_RADIUS = 0.185f;
+constexpr float MOON_RADIUS = 0.115f;
```

```sh
python3 study-demo/render.py --out take-b.mp4
```

Compare the two files at **1.5 seconds** (frame 36). Each default render is a silent 960 × 540 H.264 MP4, 144 frames at 24 fps. Try `--width 320 --frames 3` for a quick pipeline check. Choose fresh output names on each run.

## Explore the full catalog

```sh
python3 rushes.py install
python3 rushes.py browse
```

Skip this download if you have the full offline ZIP. Otherwise, `install` downloads a [pinned upstream snapshot](https://github.com/petergpt/cpp-3d-styles/tree/839fc738a85513fc7bd14fb36076029e3d6ac89f) from GitHub (about 53 MB) and verifies the selected files with SHA-256. **Already have a local copy?** Substitute `python3 rushes.py init --source "/path/to/cpp-3d-styles"` for `install` and point it at your checkout.

The pinned library has **630 recipes, 630 stills and C++ for all 630 styles**. Some styles share source files. There are 16 alternate examples and **two** pre-rendered MP4 previews (113 and 503). For other styles, render a clip yourself.

| Try | What to look for |
| --- | --- |
| `python3 rushes.py browse 503` | Click Play to inspect the reflections on a wet street. |
| `python3 rushes.py extract 9 alt-glass --second` | Extract an alternate glass study without changing your library. |
| `python3 rushes.py search "water" --limit 4` | Compare different interpretations of one subject. |

For a proposal in portrait format, try a three-beat rewrite of style 510:

```sh
python3 rushes.py search "digital rain"
python3 rushes.py show 510
python3 rushes.py plan 510 --seconds 12 --aspect 9:16 \
  --story "Digits fall into the bay → A glass manta turns → Its wake scrambles the last row" --out bay.md
python3 rushes.py extract 510 study-510
```

Open `bay.md` for three timed beats, framing notes and a starting point in the code. The 12-second vertical plan guides your edits. It does **not** change the six-second 16:9 renderer. Try other indexed IDs, or list alternate studies with `python3 rushes.py search --second`.

**Review imported C++ before running it.** A render compiles and executes native code with your permissions. There is no sandbox. For a reviewed, trusted copy, run `python3 study-510/render.py --out my-edit.mp4`. To render straight from a trusted library, use `python3 rushes.py render 510 --trust-source --out original.mp4`.

## Credits

[Shotfoil license](LICENSE) · [File provenance](docs/PROVENANCE.md) · [Test coverage and reproduction](docs/VERIFY.md)

Shotfoil is an independent companion to **C++ 3D Styles**, © 2026 petergpt and contributors. The optional catalog belongs to that project; *Tidal Orrery* is original to Shotfoil. Keep the [upstream MIT notice](LICENSE.petergpt) with redistributed upstream material and check the [scope and exclusions](https://github.com/petergpt/cpp-3d-styles/blob/839fc738a85513fc7bd14fb36076029e3d6ac89f/README.md#licence).
