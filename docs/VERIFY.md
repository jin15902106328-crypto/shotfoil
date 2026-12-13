# Reproduce the release checks

## FramePeak 0.2.0

Run the [browser gate](../renderdiff/README.md#build-and-test) on the standalone HTML or `renderdiff/index.html`. It compares the [original control pair](../renderdiff/demo/README.md), identical clips, renamed copies, independent synthetic changes, and mismatched inputs. It also checks local-only requests, seeks, playback, cancellation, report contents, and desktop and mobile-sized layouts in Chromium. A narrow viewport is not a native phone test.

## C++ library and original renderer

The library and the original demo have different coverage. A generated plan is not a movie, and the presence of C++ is not a successful encode.

| Check | Coverage in the pinned edition |
| :-- | :-- |
| Recipe, stable ID, C++ source, still and two edit points | 630 primary styles, 255 shared or standalone build directories |
| Editable project extraction | 630 primary styles plus 16 alternative subjects |
| Locally available upstream preview files | 2 MP4s: #113 and #503 |
| Independent frame diagnostic | One nonuniform RGB frame at each recipe's check frame for all 630, not a full film test |
| Sample MP4s | Six primary studies and all 16 alternatives sampled; #510 also rendered for the full 144 frames |
| Original example | Both moon radii rendered and compared at 24 fps; a three-beat edit was cut from the demo plate |

The independent Linux diagnostic used GCC 14.2 at 160×90. An initial unoptimized pass succeeded for 610 styles. The remaining 20 were retried at `-O3`, including the 16 styles in the four portability groups below. That combined result does not establish playback, visual fidelity, or complete film renders for all 630. No macOS or native Windows verification is implied.

## Run locally

From the checkout root with Python 3.10 or newer:

```sh
python3 -m unittest discover -s tests -v
python3 tests/smoke.py
```

For the pinned library, use an already prepared offline edition or run `python3 rushes.py install`. This optional command downloads a source archive and verifies the selected bytes. Then, in a POSIX shell:

```sh
RUSHES_REFERENCE=.rushes/library python3 -m unittest discover -s tests -v
python3 tests/smoke.py --source .rushes/library
```

The unit tests use temporary directories. With the reference enabled they check every mapping and **extract every project**, without executing imported C++. The separate smoke test calls the public CLI from a different working directory, including Unicode paths, collision checks, the trust gate, and a complete inventory pass. Rendering is optional:

```sh
python3 tests/smoke.py --render
```

For **reviewed and trusted** native code only, add the optional sample gate:

```sh
python3 tests/smoke.py --source .rushes/library --render --trust-source
```

This compiles and runs #1, #50, #277, #500, #510 and #630. It checks H.264, dimensions, rate, decoded frame count and motion. The diagnostics are sample-based, not a substitute for watching the final edit.

## Optional browser and editing checks

The product does not require Playwright. To exercise the offline UI in a development environment with Python Playwright, a Chromium build that can play H.264, FFmpeg with libass/libx264, and ffprobe, run the following. The catalog argument is optional. Browser checks include desktop and two mobile sizes, reduced motion, repeatable edits, the plan filename and matching quickstart command, a captioned cut, and a measured dip to black. The optional motion tests also check decoded limited-range Rec. 709 values for five RGB bars from the renderer.

```sh
python3 tests/browser_smoke.py --chromium /path/to/chromium --catalog .rushes/explorer/index.html
SHOTFOIL_TEST_CUT=1 python3 -m unittest discover -s tests -p test_motion.py -v
```

## What changes in extracted code

Only exact upstream header hashes are eligible for the compatibility edits in [portability.py](../rushes/portability.py). Both extraction and a direct render operate on new copies. The indexes and the installed library are never patched. The CLI reports each changed filename; an extracted study records it in `NOTICE.md`.

| Source group | Compatibility adjustment |
| :-- | :-- |
| 14 | Give a local lambda a literal default matching the original constant. |
| 17 | Use vector-size syntax shared by GCC and Clang and explicit element-wise comparisons. |
| 71 | Import floating-point overloads needed by unqualified math calls. |
| 102 | Include the C string operations used by the simulation. |

## Build the ZIPs

Run from a clean Git checkout with all release files tracked. The offline bundle command requires the pinned library to be installed already and **does not download it**. It refuses modified library data. It does not include another checkout or private viewer state.

```sh
python3 tools/bundle.py --out dist/shotfoil-source.zip
python3 tools/bundle.py --offline --out dist/shotfoil-offline.zip
```

The command prints the archive SHA-256. Each archive has a per-file `SHA256SUMS` list. After extracting the archive, run `sha256sum -c SHA256SUMS` from its root on Linux. Keep the upstream notice with copies of the library.
