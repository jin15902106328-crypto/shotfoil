# Provenance and distribution

## FramePeak by Shotfoil

The [offline comparison tool](../renderdiff/README.md) is original Shotfoil code under the [Shotfoil MIT license](../LICENSE). The two embedded movies and poster are derived solely from Shotfoil’s own [Tidal Orrery scene](../examples/tidal-orrery/main.cpp). The comparison pair does not use the optional C++ 3D Styles library or third-party footage. [Rebuild the pair](../renderdiff/demo/README.md#reproduce-the-pair) or inspect its [checksums and test interval](../renderdiff/demo/truth.json).

## C++ 3D Styles

**Copyright (c) 2026 petergpt and contributors.** The original C++ 3D Styles library is a separate project. Its [MIT notice](https://github.com/petergpt/cpp-3d-styles/blob/839fc738a85513fc7bd14fb36076029e3d6ac89f/LICENSE) must accompany copies or substantial portions. Retain the full notice, not merely a link. The optional importer places the notice in the imported library’s root as `LICENSE`.

## What is covered

- The [pinned upstream grant](https://github.com/petergpt/cpp-3d-styles/blob/839fc738a85513fc7bd14fb36076029e3d6ac89f/README.md#licence) covers upstream software and documentation, including the viewer, agent skill, recipes and examples. The [film grant](https://github.com/petergpt/cpp-3d-styles/blob/839fc738a85513fc7bd14fb36076029e3d6ac89f/films/README.md#licence) includes the author’s original films, frames and soundtracks, including the 630 studies, 16 alternatives, original teaching clips and demo. This includes the specified original works in GitHub Releases.
- **Not covered:** third-party footage, audio, pictures or artwork, including Apple keynote images and audio even in comparison videos; trademarks and likeness rights. System fonts, operating-system frameworks, compilers, FFmpeg and codecs carry separate terms. [Twelve Steps from the Sea](https://github.com/petergpt/cpp-3d-styles/blob/839fc738a85513fc7bd14fb36076029e3d6ac89f/films/twelve-steps-from-the-sea/README.md#licence) uses local fonts; referencing a typeface at runtime is not permission to distribute its files. No font binaries or external tools are installed here.
- A user-provided checkout is a separate input. Its contents, local edits and extra assets are not cleared merely because they load successfully. Review their own terms before redistributing them. When exporting upstream code, recipe collections, images or other substantial portions, keep the upstream MIT notice with the exported files.

## What the optional download installs

The download is pinned to [petergpt/cpp-3d-styles at 839fc73](https://github.com/petergpt/cpp-3d-styles/tree/839fc738a85513fc7bd14fb36076029e3d6ac89f). It reads a source archive and retains only `skills/code-to-video-cpp/library/`, `viewer/data/scenes.json` and the root `LICENSE`. This is **630 recipes with stills and source, 16 alternative examples and two MP4 previews (#113 and #503)**, not 630 downloaded movies. The installer does not run the downloaded sources or scripts.

Verification covers 3,853 files (45,800,032 bytes). For each relative path in ascending order, append its UTF-8 bytes, one NUL byte and the raw 32-byte SHA-256 digest of the file. The SHA-256 of that concatenation is `9e00da7842a1dbdf6d47300efacb01ae8c5fda79e111d7a07c44b9b94cde6730`. The [full license](https://github.com/petergpt/cpp-3d-styles/blob/839fc738a85513fc7bd14fb36076029e3d6ac89f/LICENSE) has SHA-256 `a83f1e703e5aeb569f5007e82a9e0d1cbe546911ae983b3b42a5bf20ce06b351`.

## Why the revision matters

The [older fork base 2656b0e](https://github.com/petergpt/cpp-3d-styles/tree/2656b0e1982ed29365dfab64e54d35ec19e93262) had no repository-wide license. Its [film-specific notice](https://github.com/petergpt/cpp-3d-styles/blob/2656b0e1982ed29365dfab64e54d35ec19e93262/films/twelve-steps-from-the-sea/README.md#L53) covered only that film’s source. A [public fork](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service#5-license-grant-to-other-users) is not a blanket redistribution license.

Both complete Git trees were compared. Of 4,136 older files, 4,132 have identical paths and blob IDs in the licensed revision. The four different files are `AGENTS.md`, the root `README.md`, `docs/maintainers.md` and the film’s `README.md`; the importer uses none of these. The entire `skills/code-to-video-cpp` subtree matches (Git tree `45146a673d496bf7f041e2e52e95b91defdf1e30`), as do the viewer and tools. All 3,870 skill files were separately compared against the pinned archive and upstream blob IDs. The redistribution basis is the later explicit grant, not the older subdirectory license.

**中文摘要：** 风格库版权归 petergpt 和贡献者。可按新版上游的 MIT 许可使用和分发原创代码、配方、画帧及影片，分发副本或实质部分时须保留完整许可。另行提供的素材、系统字体、第三方软件和 Apple 影像声音不在授权内。可选下载包含 630 个风格的源码和静帧、16 组替代示例及 2 条预览视频，不是 630 条成片。
