# Shotfoil 0.1.0

[Quickstart](../README.md) · [中文快速上手](../README.zh-CN.md) · [Six-second example](../explorer/orrery.mp4)

**Start with one shot.** Render *Tidal Orrery*, change the moon radius in an editable copy, and compare frame 36. The example, preview and C++ source work without a separate style download.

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

### Quickstart verification

On Linux with Python 3.12.16, GCC 14.2.0 and FFmpeg 7.1.6, both original demo takes produced 144 frames at 960 × 540, 24 fps. The single-second range check produced 24 frames. A three-beat cut of the supplied plate with a dip on beat two yielded a black frame at index 32. Local indexing and a cached library verification found 630 entries without missing source or stills. These checks do not establish macOS or Windows compatibility. See [coverage and reproduction](VERIFY.md) for the separate style diagnostics.

### 中文摘要

先用原创的《潮汐星仪》验证两次渲染的差别，再选择接入本地库或安装固定版本的上游库。630 个编号均可索引，但仅两条随库提供 MP4 预览。索引成功不代表所有环境逐片渲染通过。计划中的时长和画幅不会自动改写渲染代码。执行任何导入的 C++ 前请先审阅，程序不提供沙箱。

**Upstream:** C++ 3D Styles, © 2026 petergpt and contributors. [MIT notice](../LICENSE.petergpt) · [Scope](https://github.com/petergpt/cpp-3d-styles/blob/839fc738a85513fc7bd14fb36076029e3d6ac89f/README.md#licence).
