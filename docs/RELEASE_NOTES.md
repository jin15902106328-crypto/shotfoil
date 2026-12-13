# Shotfoil 0.2.0

[Quickstart](../README.md) · [中文快速上手](../README.zh-CN.md) · [Six-second example](../explorer/orrery.mp4)

## FramePeak by Shotfoil

Open `renderdiff/index.html` in the extracted source or use the standalone `FramePeak.html`. Select **Find the changed frames** for a three-second, five-frame [control experiment](../renderdiff/demo/README.md). Drop two clips to compare your own versions. A synchronized wipe, difference view, timeline, ranked peaks and a filename-free JSON report run locally without a server or upload.

For H.264 MP4, use a desktop Chromium build with that codec. Match the framing and constant frame rate (24, 25, 30, 50 or 60 fps). A whole-frame offset can compensate for a different start. Only the overlap is sampled, at most 720 positions. This can miss brief changes. Color conversion and encoding can affect scores. No audio comparison or automatic defect judgment. [Controls, method and tests](../renderdiff/README.md)

**中文版：** 在浏览器打开单文件 FramePeak.html 或解压后的 `renderdiff/index.html`，试找金色星环遮挡关系变化的 5 帧。再拖入两版同构图、相同恒定帧率的本地视频，同步定位、拖动对比、查看差值图。不上传素材，JSON 报告不含文件名。长片抽样可能漏检，是否穿帮由人判断。

## Earlier: Shotfoil 0.1.1

**New in 0.1.1:** Recut the bundled movie in one command without compiling or downloading a plan. The English and Chinese editor now show where to save `plan.json` and use the same output directory as the quickstart. The renderer and export formats are unchanged.

With Python 3.10+, ffprobe and FFmpeg (`libx264` and `ass`), run this beside `rushes.py`:

```sh
python3 rushes.py cut examples/eclipse-cut.json --plate explorer/orrery.mp4 --out take-01
```

Open `take-01/cut.mp4` and watch for the dip to black at 2 seconds. To see how a C++ change affects the shot, compare the two moon radii at frame 36 in the explorer.

### Choose the right download

- Source ZIP: open `explorer/index.html` for the original demo. Run `python3 rushes.py install` to add the pinned catalog, or `python3 rushes.py init --source PATH` to index a compatible local checkout.
- Full offline ZIP: unzip the whole folder, including the hidden `.rushes/` directory, and open `OPEN.html`. This package includes the pre-indexed library. Both packages require a separate toolchain for C++ rendering.

### What you can do

- Open the bilingual explorer locally, narrow a search and prepare a shot brief.
- Connect a local C++ 3D Styles checkout, or install the pinned catalog from GitHub. Search by visual clues, inspect a numbered style, then extract an editable study.
- Run the included renderer from the study directory, even away from the Shotfoil checkout. Choose a frame range for motion tests. For example, `python3 rushes.py render demo --start 54 --frames 24 --out check.mp4` renders one second.
- Turn a matching JSON plan and a local 24 fps plate into a silent edit. Without a plate, export an editable plan, straight-cut EDL and subtitle file. Text burn-in needs FFmpeg’s `ass` filter and a local font with the required glyphs. See the [motion guide](MOTION.md) for format limits.
- Check an encoded movie's dimensions, frame count and frame rate before it is saved. Existing outputs are not overwritten.

### Scope

The default shot is six seconds at 24 fps, 16:9, with no soundtrack. Planning choices describe the intended shot; they do not retime a renderer or turn a story into an implemented scene. The CLI requires Python 3.10+. Rendering targets Linux, macOS and WSL2 with a C++20 compiler, FFmpeg with libx264 and ffprobe. Native Windows rendering is not supported.

The optional upstream [snapshot](https://github.com/petergpt/cpp-3d-styles/tree/839fc738a85513fc7bd14fb36076029e3d6ac89f) contains 630 recipe entries, 630 stills, C++ source for each style, 16 alternate examples and 2 MP4 previews. Index coverage does not certify every film on every machine. Shotfoil does not fetch the separate all-film download, the upstream narrative film or its original agent tools. The [upstream repository](https://github.com/petergpt/cpp-3d-styles) remains the source for those.

Some upstream headers need small portability fixes. Shotfoil applies changes only to matching header copies by SHA-256, leaving the original library intact. Check the extracted study's `NOTICE.md` for details.

Read the source before running imported studies. The installer checks the selected upstream files against a pinned digest. This verifies content identity, not code safety. Local imports may differ. Rendered studies are **not sandboxed**.

### Original 0.1.0 verification

On Linux with Python 3.12.16, GCC 14.2.0 and FFmpeg 7.1.6, both original demo takes produced 144 frames at 960 × 540, 24 fps. The single-second range check produced 24 frames. A three-beat cut of the supplied plate with a dip on beat two yielded a black frame at index 32. Local indexing and a cached library verification found 630 entries without missing source or stills. These checks do not establish macOS or Windows compatibility. See [coverage and reproduction](VERIFY.md) for the separate style diagnostics.

### 中文摘要

0.1.1 可以直接用上方命令重剪内置样片，无需先导出剪辑单。编辑器和快速上手文档已统一自定义剪辑的输出目录。630 个编号均可索引，但仅两条随库提供 MP4 预览。索引成功不代表所有环境逐片渲染通过。计划中的时长和画幅不会自动改写渲染代码。执行任何导入的 C++ 前请先审阅，程序不提供沙箱。

**Upstream:** C++ 3D Styles, © 2026 petergpt and contributors. [MIT notice](../LICENSE.petergpt) · [Scope](https://github.com/petergpt/cpp-3d-styles/blob/839fc738a85513fc7bd14fb36076029e3d6ac89f/README.md#licence).
