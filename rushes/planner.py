"""Translate an editorial brief into a timing sheet, without a hosted model."""

from __future__ import annotations

import re
import unicodedata


def clean(text) -> str:
    if not isinstance(text, str):
        return ""
    return "".join(ch for ch in text if unicodedata.category(ch) not in {"Cc", "Cs", "Cf"}).strip()


def _value(data, key, fallback=""):
    return clean(data.get(key)) or fallback


def plan(row: dict, detail: dict, story: str, seconds: int, aspect: str) -> dict:
    if not 3 <= seconds <= 120:
        raise ValueError("Choose a plan length of 3–120 seconds.")
    story = "\n".join(clean(line) for line in story.splitlines()).strip()
    if not story:
        raise ValueError("Provide a nonempty story.")
    if len(story) > 5000:
        raise ValueError("Keep the story under 5,000 characters.")
    recipe, entry = detail.get("recipe", {}), detail.get("entry", {})
    if not isinstance(entry, dict) or not isinstance(recipe, dict):
        raise ValueError("Invalid recipe details.")
    # A written plan may span multiple shots. Do not stretch the 144-frame example.
    total = seconds * 24
    change = row.get("movement", "")
    cut1, cut2 = {
        "Impact": (.18, .55), "Collision": (.18, .55), "Rupture": (.18, .55),
        "Reveal": (.31, .77), "Growth": (.31, .77), "Unfold": (.31, .77),
        "Flight": (.12, .79), "Pursuit": (.12, .79),
    }.get(change, (.22, .69))
    edges = [0, round(cut1 * total), round(cut2 * total), total]
    # Prefer user-written beats to generic filler; never parse them as shell commands.
    lines = [p.strip() for p in re.split(r"\n+|\s*→\s*|(?<=[。！？.!?])\s*", story) if p.strip()]
    if len(lines) > 3:
        lines = [lines[0], " ".join(lines[1:-1]), lines[-1]]
    elif len(lines) == 2:
        lines = [lines[0], f"Bridge the change with {change.lower() or 'continuous motion'}.", lines[1]]
    elif len(lines) <= 1:
        lines = ["Show the initial state before the change.", story,
                 "Hold the changed state; leave time to read its consequence."]
    guidance = [
        "Establish scale", "Carry the action", "Prove the change",
    ]
    technique = [
        _value(recipe, "form", _value(detail, "mechanism")),
        _value(recipe, "timing"),
        _value(recipe, "optics", _value(recipe, "surface")),
    ]
    check_frame = recipe.get("frame")
    if type(check_frame) is not int or not 0 <= check_frame < 144:
        check_frame = None
    return {
        "style": row["number"], "id": row["id"], "name": row["name"],
        "story": story, "seconds": seconds, "aspect": aspect, "fps": 24,
        "framing": {
            "9:16": "Stage the action in depth. Keep both endpoints inside the narrow frame; recompose, do not crop.",
            "4:5": "Compress lateral travel and reserve headroom for the change.",
            "1:1": "Use diagonals to clear the silhouette from the center at the cut.",
            "2.39:1": "Separate the initial and final states across the width. Keep the eye line continuous.",
            "16:9": "Preserve screen direction. Leave space ahead of the subject at the turn.",
        }[aspect],
        "camera": row["camera"], "light": row["light"], "palette": row["palette"],
        "beats": [
            {"label": guidance[i], "start": edges[i], "end": edges[i+1] - 1,
             "action": lines[i], "reference": technique[i]} for i in range(3)
        ],
        "keep": _value(entry, "keep", _value(detail, "mechanism")),
        "replace": _value(entry, "change", _value(detail, "transfer")),
        "edit": _value(entry, "start", _value(recipe, "source")),
        "inspect": check_frame,
        "check": _value(recipe, "check", _value(detail, "risk")),
    }


def markdown(data: dict) -> str:
    d = data
    lines = [f"# {d['name']} · {d['style']} / {d['id']}", "",
             f"{d['seconds']}s · {d['aspect']} · {d['fps']} fps · {d['camera']} · {d['light']}",
             "", d["story"], "", d["framing"], "", "Palette: " + " ".join(d["palette"]),
             "", "## Edit map", "",
             "Keep: " + d["keep"], "", "Adapt: " + d["replace"],
             "", "Open: " + d["edit"], "", "## Beats · inclusive frames"]
    for beat in d["beats"]:
        lines.extend(["", f"### {beat['start']:03d}–{beat['end']:03d} · {beat['label']}",
                      "", beat["action"], "", "Reference technique: " + beat["reference"]])
    lines += ["", "## Reference check", ""]
    if d["inspect"] is not None:
        lines.append(f"Inspect frame {d['inspect']} in the original six-second reference, not the new timeline.")
    lines.extend([d["check"], "", "This is an edit plan. The render command runs the current 16:9 C++, "
                  "not the story or the aspect ratio above."])
    if d["id"] != "demo":
        lines.extend(["", "Reference: [C++ 3D Styles](https://github.com/petergpt/cpp-3d-styles), "
                      "© 2026 petergpt and contributors. Retain the MIT notice when redistributing."])
    return "\n".join(lines)
