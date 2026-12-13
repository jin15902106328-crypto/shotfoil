#!/usr/bin/env python3
"""Optional acceptance gate: actual local browser → plan.json → Shotfoil cut.

Development dependencies: Python Playwright and Chromium with H.264 playback;
FFmpeg with libx264 and libass, ffprobe. No server or network access required.
Run: python3 tests/browser_smoke.py [--chromium /path/to/chromium]
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PLATE = ROOT / "explorer" / "orrery.mp4"
TITLE = "潮汐 01 / First light"


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def shell(*args):
    return subprocess.check_output([str(s) for s in args], cwd=ROOT,
                                   stdin=subprocess.DEVNULL, timeout=180)


def viewport(page):
    check(page.evaluate("document.documentElement.scrollWidth <= innerWidth"),
          "Page scrolls horizontally")
    if page.locator("dialog[open]").count():
        check(page.locator("dialog[open]").evaluate("d => d.scrollWidth <= d.clientWidth + 1"),
              "Editor scrolls horizontally")


def save_plan(page, path):
    with page.expect_download() as pending:
        page.locator("#exportCut").click()
    file = pending.value
    check(file.suggested_filename == "plan.json", "Unexpected download filename")
    file.save_as(path)
    return json.loads(path.read_bytes())


def edit(page, path, vertical):
    page.locator("#editCut").click()
    viewport(page)
    page.locator("#caption0").fill("<invalid>")
    check(page.locator("#exportCut").is_disabled(), "Should reject markup in captions")
    page.locator("#caption0").fill(TITLE)
    page.locator("#caption2").fill("End")
    page.locator("#transition1").select_option("dip")
    page.locator("#cutSeconds").select_option("10" if vertical else "6")
    page.locator("#cutAspect").select_option("9:16" if vertical else "16:9")
    a, b = (48, 168) if vertical else (24, 96)
    for index, value in ((1, a), (2, b)):
        page.locator(f"#boundary{index}").fill(str(value))
    viewport(page)
    command = page.locator(".cutNote code").inner_text()
    plate = "" if vertical else " --plate explorer/orrery.mp4"
    check(command == f"python3 rushes.py cut plan.json{plate} --out edit-01",
          f"Unexpected editor command: {command}")
    note = page.locator(".cutNote p").first.inner_text()
    check("plan.json" in note and "rushes.py" in note, "Missing download location")
    if not vertical:
        for name in ("README.md", "README.zh-CN.md"):
            check(command in (ROOT / name).read_text(encoding="utf-8"), f"Command missing from {name}")
    data = save_plan(page, path)
    repeat = path.with_suffix(".repeat.json")
    save_plan(page, repeat)
    check(path.read_bytes() == repeat.read_bytes(), "A repeated export was not byte-identical")
    total = 240 if vertical else 144
    check(data["fps"] == 24 and data["seconds"] * 24 == total, "Incorrect timebase")
    check(data["aspect"] == ("9:16" if vertical else "16:9"), "Wrong aspect")
    beats = data["beats"]
    check([(r["start"], r["end"]) for r in beats] == [(0, a-1), (a, b-1), (b, total-1)],
          "Wrong beat positions")
    check(beats[0]["overlay"] == TITLE and beats[1]["transition"] == "dip",
          "Timing controls did not survive the download")
    page.keyboard.press("Escape")
    return data


def cut(plan, *, vertical=False):
    out = plan.parent / (plan.stem + "-edit")
    command = [sys.executable, "-B", ROOT / "rushes.py", "cut", plan, "--out", out]
    if not vertical:
        command.extend(["--plate", PLATE])
    shell(*command)
    compiled = json.loads((out / "plan.json").read_bytes())
    check(compiled["beats"] == json.loads(plan.read_bytes())["beats"], "CLI changed beat data")
    edl = (out / "cut.edl").read_text(encoding="utf-8")
    srt = (out / "captions.srt").read_text(encoding="utf-8")
    check("DIP" in edl and TITLE in srt and "End" in srt, "Sidecars lost transition or captions")
    film = out / "cut.mp4"
    if vertical:
        check(not film.exists(), "A plan without a vertical plate must not invent a movie")
        return
    info = json.loads(shell("ffprobe", "-v", "error", "-of", "json",
                            "-count_frames", "-show_streams", film))["streams"]
    fields = ("width", "height", "avg_frame_rate", "nb_read_frames", "codec_name")
    check(len(info) == 1 and tuple(info[0][k] for k in fields) == (960, 540, "24/1", "144", "h264"),
          "Incorrect dimensions, cadence or frame count")
    # Confirm the transition actually darkened frame 24, not just the metadata.
    luma = shell("ffmpeg", "-v", "error", "-xerror", "-i", film, "-vf",
                 "scale=1:1,format=gray", "-threads", "1", "-f", "rawvideo", "-")
    check(len(luma) == 144 and luma[24] < 4 and min(luma[20], luma[28]) > luma[24] + 5,
          "Expected a visible dip to black at frame 24")


def exercise(browser, work, width, height, reduce, *, catalog=None, shots=None):
    context = browser.new_context(
        viewport={"width": width, "height": height},
        reduced_motion="reduce" if reduce else "no-preference",
        locale="zh-CN" if width < 500 else "en-US",
        accept_downloads=True, offline=True,
    )
    page = context.new_page()
    page.set_default_timeout(12000)
    faults = []
    page.on("pageerror", lambda error: faults.append(str(error)))
    page.on("request", lambda req: faults.append(req.url)
            if not req.url.startswith(("file:", "blob:", "data:")) else None)
    name = f"{width}-{'reduce' if reduce else 'normal'}"
    if catalog:
        name += "-catalog"
    plan = work / (name + ".json")
    url = catalog.as_uri()+"#510" if catalog else (ROOT / "explorer/index.html").as_uri()
    page.goto(url)
    page.locator("h1").wait_for(state="visible")
    viewport(page)
    if reduce:
        check(page.evaluate("getComputedStyle(document.querySelector('.monitor')).animationName") == "none",
              "Entry animation still active with reduced motion")
    if catalog:
        page.wait_for_function("document.querySelector('#scene').textContent.includes('510')")
        page.wait_for_function("document.querySelector('#screen img')?.naturalWidth > 0")
    else:
        page.wait_for_function("document.querySelector('#screen video')?.readyState >= 2")
        video = page.locator("#screen video")
        check(video.evaluate("v => v.paused && !v.autoplay"), "Unexpected autoplay")
        page.locator("#timeline").wait_for(state="visible")
        check(page.locator("#frames button").count() == 7, "Incomplete strip")
        page.locator("#frames button").nth(3).click()
        page.wait_for_function("Math.abs(document.querySelector('#screen video').currentTime - 3) < .01")
        page.locator("#compare").click()
        page.wait_for_function("""Array.from(document.querySelectorAll('#screen img'))
            .filter(i=>i.naturalWidth > 0).length === 2""")
        page.locator("#wipe").fill("31")
        check(page.locator("#screen").evaluate("el => el.style.getPropertyValue('--wipe')") == "31%",
              "Compare wipe did not move")
        viewport(page)
        page.locator("#compare").click()
    if shots:
        page.screenshot(path=shots / (name + ".png"), animations="disabled")
    vertical = width < 500 or catalog is not None
    exported = edit(page, plan, vertical)
    if catalog:
        check(exported["style"] == 510 and exported["id"] == "128b", "Wrong imported style identity")
    if shots:
        page.locator("#editCut").click()
        page.screenshot(path=shots / (name + "-editor.png"), animations="disabled")
    context.close()
    check(not faults, f"Browser errors or network dependencies: {faults}")
    if vertical or not reduce:
        cut(plan, vertical=vertical)
    print(f"PASS  {name}: responsive controls, repeatable JSON, "
          f"{'edit sidecars' if vertical else 'demo plan' if reduce else 'decoded movie + dip'}",
          flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium", help="Optional system Chromium executable")
    parser.add_argument("--catalog", type=Path, help="An already built local explorer index.html")
    parser.add_argument("--shots", type=Path, help="Optional NEW directory for screenshots")
    args = parser.parse_args()
    if args.shots:
        args.shots.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(prefix="shotfoil-ui-") as temp, sync_playwright() as p:
        browser = p.chromium.launch(executable_path=args.chromium, headless=True)
        try:
            for w, h, reduced in ((1440, 960, False), (1440, 960, True),
                                  (390, 844, True), (320, 740, True)):
                exercise(browser, Path(temp), w, h, reduced, shots=args.shots)
            if args.catalog:
                exercise(browser, Path(temp), 390, 844, True,
                         catalog=args.catalog.resolve(strict=True), shots=args.shots)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
