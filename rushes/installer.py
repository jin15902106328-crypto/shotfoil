"""Optional import of pinned, MIT-licensed C++ 3D Styles data. No code execution."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
import stat
import tempfile
from urllib.request import Request, urlopen
import zipfile


REVISION = "839fc738a85513fc7bd14fb36076029e3d6ac89f"
URL = f"https://codeload.github.com/petergpt/cpp-3d-styles/zip/{REVISION}"
# Hash the selected files, not GitHub's changeable ZIP compression. Each sorted
# relative path is followed by NUL and the 32 raw SHA-256 bytes of the file.
DATA_SHA256 = "9e00da7842a1dbdf6d47300efacb01ae8c5fda79e111d7a07c44b9b94cde6730"
_COUNT, _SIZE = 3853, 45_800_032
_MAX_DOWNLOAD = 64 * 1024 * 1024
_LIB = "skills/code-to-video-cpp/library/"
_EXTRA = {"LICENSE", "viewer/data/scenes.json"}


def _download(output):
    request = Request(URL, headers={"User-Agent": "Shotfoil-library-installer/1"})
    size = 0
    with urlopen(request, timeout=60) as response:
        if response.geturl() != URL:
            raise ValueError("Unexpected redirect downloading the pinned library.")
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > _MAX_DOWNLOAD:
                raise ValueError("Library archive exceeds its size limit.")
            output.write(chunk)
    output.seek(0)


def _entries(archive):
    """Select only required data. Never use extractall or trust archive paths."""
    prefix = f"cpp-3d-styles-{REVISION}/"
    files, seen = {}, set()
    if len(archive.infolist()) > 10_000:
        raise ValueError("Too many archive entries.")
    for info in archive.infolist():
        name = info.filename
        parts = name.rstrip("/").split("/")
        key = name.rstrip("/").casefold()
        kind = stat.S_IFMT(info.external_attr >> 16)
        if (name != info.orig_filename or not name.startswith(prefix)
                or not re.fullmatch(r"[A-Za-z0-9_./-]+", name)
                or any(p in ("", ".", "..") for p in parts) or "//" in name
                or kind not in (0, stat.S_IFDIR if info.is_dir() else stat.S_IFREG)
                or key in seen or info.flag_bits & 1):
            raise ValueError("Unsafe, duplicate or linked archive entry.")
        seen.add(key)
        rel = name[len(prefix):]
        if info.is_dir() or not (rel.startswith(_LIB) or rel in _EXTRA):
            continue
        if info.file_size > 4 * 1024 * 1024:
            raise ValueError("Oversized library entry.")
        files[rel] = info
    if len(files) != _COUNT or sum(i.file_size for i in files.values()) != _SIZE:
        raise ValueError("Incomplete or unexpected library contents.")
    return files


def _check(files, read):
    digest = hashlib.sha256()
    for name in sorted(files):
        digest.update(name.encode("utf-8") + b"\0")
        digest.update(hashlib.sha256(read(files[name])).digest())
    if digest.hexdigest() != DATA_SHA256:
        raise ValueError("Library SHA-256 mismatch. No files were replaced.")


def _unpack(stream, stage):
    with zipfile.ZipFile(stream) as archive:
        files = _entries(archive)
        _check(files, archive.read)  # verify every name and byte before any write
        for name, entry in files.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as output:
                output.write(archive.read(entry))


def _linked(path):
    return path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction())


def _verify_existing(root):
    if _linked(root) or not root.is_dir():
        raise ValueError("The library destination must be an ordinary directory.")
    files, folders, pending = {}, set(), [root]
    size = 0
    while pending:
        parent = pending.pop()
        for path in parent.iterdir():
            name = path.relative_to(root).as_posix()
            if _linked(path):
                raise ValueError("Linked library content is not allowed.")
            if path.is_dir():
                folders.add(name)
                pending.append(path)
            elif path.is_file() and (name.startswith(_LIB) or name in _EXTRA):
                size += path.stat().st_size
                files[name] = path
            else:
                raise ValueError("Unexpected content at the library destination.")
            if len(files) > _COUNT or size > _SIZE or len(folders) > 1000:
                raise ValueError("Unexpected size at the library destination.")
    expected = {p.as_posix() for path in files for p in Path(path).parents if p != Path(".")}
    if len(files) != _COUNT or size != _SIZE or folders != expected:
        raise ValueError("Existing destination is not the verified library; choose another path.")
    _check(files, Path.read_bytes)


def install(destination: Path) -> Path:
    """Return a verified checkout root for catalog.scan; never replace local edits."""
    root = Path(destination).expanduser().absolute()
    if ".." in root.parts or any(_linked(p) for p in (root, *root.parents)):
        raise ValueError("Choose a direct, non-linked library destination.")
    if root.exists():
        _verify_existing(root)
        return root
    root.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root.parent, prefix=".library-") as temp:
        stage = Path(temp) / "data"
        stage.mkdir()
        try:
            with tempfile.TemporaryFile(dir=temp) as stream:
                _download(stream)
                _unpack(stream, stage)
        except (OSError, zipfile.BadZipFile, EOFError) as exc:
            raise ValueError(f"Could not fetch the pinned C++ library: {exc}") from exc
        _verify_existing(stage)
        if os.path.lexists(root):
            raise FileExistsError("Library destination appeared during import; refusing to overwrite.")
        stage.rename(root)
    return root
