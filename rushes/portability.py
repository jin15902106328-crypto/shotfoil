"""Minimal, digest-guarded C++ portability changes for four upstream build units.

Applied only to NEW, extracted or temporary copies. Changes are announced and
listed in NOTICE.md. Never change a checkout or reinterpret a modified header.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

# The pinned originals are © 2026 petergpt and contributors; see LICENSE.petergpt.
_EDITS = {
    "press.hpp": ("89c60d0dce5636948baa1ec3b97f81ac006f2e45b6e65d0778faa39def0dc3d3", [
        # Avoid depending on a compiler accepting a captured local as a default.
        ("int start=0,int end=n)", "int start=0,int end=128)"),
    ]),
    "scoop.hpp": ("37fbb58999fd2b281075d47bf5078586e42fa7363c48cab89fe369512b7dc56b", [
        ("#pragma once", "#pragma once\n#include <math.h>"),
    ]),
    "bed.hpp": ("4add38fbff1a363c69f0ece9b53591bcd10f81626ebdabd259d7a2d6a3467412", [
        ("#pragma once", "#pragma once\n#include <cstring>"),
    ]),
    "bending.hpp": ("9bfb3ec872ed0f8d98b89833b2fae30f4bfed773315f4def97f827c19e39b395", [
        ("#pragma once", "#pragma once\n#include <cstring>"),
    ]),
    "facets.hpp": ("bbda313f6fc33941c77b991662fbd8754e730cc698c9ecb91177b50bade599e6", [
        ("ext_vector_type(4)", "vector_size(16)"),
        ("Quad best=0,idx=0,id=", "Quad best{},idx{},id="),
        ("__builtin_elementwise_max(dist,Quad(.000001f))",
         "(dist > .000001f ? dist : Quad{.000001f,.000001f,.000001f,.000001f})"),
        ("__builtin_elementwise_max(rate,best)", "(rate>best ? rate : best)"),
        ("id+=4;", "id+=4.f;"),
    ]),
    "vapour.hpp": ("6e2b2e5da45e8fbb7c38562f5413f619a37e45c0134d93af51c4b5f525bfc167", [
        ("ext_vector_type(4)", "vector_size(16)"),
        ("Cell(0)", "Cell{}"),
        ("cloud[i+nx*(j+ny*k)]={", "cloud[i+nx*(j+ny*k)]=Cell{"),
    ]),
}


def adapt(copy: Path) -> list[str]:
    changed = []
    for filename, (sha, replacements) in _EDITS.items():
        path = copy / filename
        if not path.is_file() or path.is_symlink():
            continue
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != sha:
            continue
        text = raw.decode("utf-8")
        for old, new in replacements:
            if text.count(old) != 1:
                raise ValueError(f"Unexpected portability target in {filename}.")
            text = text.replace(old, new)
        path.write_bytes(text.encode("utf-8"))
        changed.append(filename)
    return changed
