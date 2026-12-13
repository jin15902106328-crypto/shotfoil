# The five-frame ring test

In *Tidal Orrery*, the moon normally hides the far arc of a copper dust ring. For this controlled test, take B skips that depth check in the camera pass for five frames. The reflection still uses the clean sky. Both shots are original C++ renders; the fault is deliberately introduced, not evidence that an AI produced a bad edit.

**Try it first:** open the FramePeak demo at 24 fps and zero offset. Start the comparison. At the spike, use the arrows to step across the change, wipe between A and B, then toggle Difference. The comparison measures pixels. A person decides whether the new arc belongs there.

## Answer key

Both files: 640 × 360, 24 fps, 72 frames, 3.000 seconds, H.264, no audio. Frame numbers start at zero.

| Frames | Time interval in seconds | Ground truth |
| --- | --- | --- |
| 0–35 | [0, 1.500) | Identical |
| 36–40 | [1.500, 41/24) | Far copper ring becomes visible across the moon in B |
| 41–71 | [41/24, 3.000) | Identical |

The last changed frame **starts** at 40/24 ≈ 1.6667 seconds. The first clean frame starts at 41/24 ≈ 1.7083 seconds. The effect lasts 5/24 seconds, about 208 ms. The poster shows B at frame 37.

### What the files prove

- Before encoding, 4,615–4,701 pixels change in each affected frame, about 2% of the image. All changes fall within x = 258–387, y = 55–128, inclusive, from the upper left.
- In the supplied FFmpeg RGB24 decode, the other 67 frames are byte-for-byte equal. For the five differing frames, 3,626–3,723 pixels per frame differ by at least 24 levels in one or more 8-bit RGB channels. H.264 also causes small differences near the change. Outside x = 240–399 and y = 48–144 (the padded rectangle), the largest channel difference is 5.
- Those counts describe **this fixture**, not FramePeak’s scoring formula or its ranking. The viewer can use a smaller working image. A nearby peak, a different score or small decoder variations do not change the planted source interval. A change to lighting, timing or framing could produce a large score too.

See [truth.json](truth.json) for exact measurements, timestamps and SHA-256 digests. The two MP4s and the poster are embedded in the demo for offline use. The answer key is not required for comparison.

## Reproduce the pair

From the Shotfoil repository root, choose an unused output directory:

```sh
python3 renderdiff/demo/reproduce.py --out rebuilt-pair
```

Requirements: Python 3.10+, a C++20 compiler (`g++` by default, or set `CXX`), FFmpeg with libx264 and libwebp, ffprobe and about 220 MB of temporary disk space. Tested on Linux. No external download, style library or hosted service is needed.

The [script](reproduce.py) checks the identity of [Shotfoil’s C++ source](../../examples/tidal-orrery/main.cpp), modifies a temporary copy only, renders both variants, encodes the movies, checks the exact timestamps, decodes each frame and writes `before.mp4`, `after.mp4`, `poster.webp` and `truth.json`. Rebuilds on the same test machine matched all three media hashes. Different compilers or codec versions can yield different bytes. Compare the changed-frame interval before comparing hashes.

To check a negative control, compare two copies of the same movie with the same frame rate and zero offset.

**中文摘要：** 这是人工植入的遮挡错误。A、B 各 72 帧，只有从零计数的 36–40 帧不同，历时约 208 毫秒。B 中原本应被月球挡住的远端金色星环穿到了前面。工具定位画面变化，是否穿帮由人判断。
