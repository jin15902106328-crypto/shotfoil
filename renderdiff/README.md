# FramePeak by Shotfoil

**Unzip the source and open [renderdiff/index.html](index.html) locally, or open the standalone FramePeak.html.** Choose **Find the changed frames** to compare two three-second renders. Drag the divider over the moon, switch to **Difference**, then step past the end of the spike. The [control pair](demo/README.md) is embedded; no installation, analytics, remote assets, or account is needed.

**简体中文：** 在电脑上用浏览器打开单文件版 FramePeak.html，或解压源码包后打开 [renderdiff/index.html](index.html)，点右上角切换中文。试试内置示例：同一个镜头里，一道本应被月球挡住的星环跑到了前面。拖分隔线、按左右键或打开「差值图」看变化。示例的实际变化位于从零计数的第 36–40 帧。也可以拖入自己的两条视频，选择共同的恒定帧率，再点「分析两版」。全程在本地处理，不上传。像素不同不代表穿帮，需要自己判断。

## Compare your own work

1. Drop two local video files together, or use the A and B slots. Use the **same framing and constant rate** (24, 25, 30, 50, or 60 fps). Select the actual rate. Try H.264 MP4 in a recent desktop Chromium browser with H.264 support. Both tracks are muted.
2. Set **B offset** in whole frames, then choose **Analyze pair**. A positive offset reads B later: +2 compares A0 with B2. A negative offset of −2 starts at A2 with B0. Only the common duration is compared. Changing alignment clears earlier results.
3. Click a peak or the chart to seek both clips. Drag the wipe. Left/right arrows step one frame; on the chart they step one sample. Space plays or pauses when focus is not on another control. **Difference** shows absolute RGB deltas amplified four times, not the strength used for scoring.
4. **JSON** downloads the frame indices, scores, peak list, dimensions, durations, and alignment settings. The report does not contain filenames, full paths, or video data. **Cancel** or Esc stops an analysis without emitting a partial report. **Reset** releases both clips.

## How to read the trace

Frames start at zero. At most 720 positions are sampled. Up to 720 overlapping frames, every frame is sampled. For a longer overlap of N frames, the stride is `ceil((N−1)/719)`, including a final sample at the end. **Skipped frames can hide a short change entirely.**

At each sample, the app seeks a quarter-frame inside the target and checks decoded frame timestamps when the browser exposes them. A stale frame triggers retries. The fallback seeks within the frame more than once and requires two matching scores. Neither route detects the source fps or guarantees frame accuracy. Only matched constant-rate input is supported: do not use variable or fractional rates. Preview playback corrects drift; use paused stepping for close inspection.

The browser scales each frame to a common grid (long edge 160 pixels). With 8-bit RGB channels the score is:

```text
100 × sum of absolute channel differences / (255 × 3 × width × height)
```

The chart scales to the largest score in this comparison. Up to five positive local maxima, at least 0.25 s apart, are listed. A nonzero sample means some pixels differed on the comparison grid. Compression, scaling, grading, decoder color handling, or timing differences can all affect it. Zero does not prove source identity. This tool does not judge defects, compare audio, align by timecode, or correct camera or framing differences.

## Build and test

From the repository root, choose an unused output filename. The one-file version has the media, interface, and license embedded.

```sh
python3 renderdiff/build.py --out FramePeak.html
```

The builder uses only Python 3.10+ standard-library modules. [Reproducing the demo](demo/README.md#reproduce-the-pair) is optional. To replace the embedded media with your freshly built local fixture, run `python3 renderdiff/build.py --embed rebuilt-pair`; this intentionally rewrites `renderdiff/demo.js`.

For the optional [acceptance tests](../tests/renderdiff_smoke.py), use Python Playwright, an H.264-capable Chromium, and FFmpeg with libx264. The tests generate synthetic videos and inspect the real offline interface:

```sh
python3 tests/renderdiff_smoke.py FramePeak.html --chromium /path/to/chromium
```

FramePeak and the original demo use the [Shotfoil MIT license](../LICENSE). The C++ Styles library and other third-party media are not required or bundled in FramePeak.
