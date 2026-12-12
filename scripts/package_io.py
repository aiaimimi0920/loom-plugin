"""Shared source validation, staging and deterministic archives."""

import codecs
import fnmatch
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import zipfile


ROOT = Path(__file__).resolve().parents[1]
LOCAL_ONLY = (
    ".*", "node_modules", "__pycache__", "target", "out", "build", "coverage", "*.pyc",
    "*.key", "*.pem", "*.pfx", "*.p12", "*.jks", "publisher-key*.json", "*credentials*.json",
    "*signing-key*.json", "*.zip", "*.zip.sha256", "*.exe", "*.dll",
)


def fail(message):
    raise ValueError(message)


def regular_tree(root, source=False):
    if not root.is_dir() or ROOT not in root.resolve().parents:
        fail(f"Not a local package directory: {root}")
    files = []
    seen = set()
    for folder, dirs, names in os.walk(root, followlinks=False, onerror=lambda err: fail(str(err))):
        for name in dirs + names:
            path = Path(folder, name)
            if source and any(fnmatch.fnmatchcase(name.casefold(), pattern) for pattern in LOCAL_ONLY):
                fail(f"Local-only file in package source: {path}")
            attrs = path.lstat()
            if path.is_symlink() or getattr(attrs, "st_file_attributes", 0) & 0x400:
                fail(f"Package link is not allowed: {path}")
            if name in names:
                if not stat.S_ISREG(attrs.st_mode):
                    fail(f"Not a regular package file: {path}")
                relative = path.relative_to(root).as_posix()
                if relative.casefold() in seen:
                    fail(f"Case-insensitive path collision: {relative}")
                seen.add(relative.casefold())
                files.append(relative)
    return sorted(files, key=str.casefold)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def stage(source, dest, art=False):
    if source.resolve() != source:
        fail(f"Package source is not a plain directory: {source}")
    files = regular_tree(source, source=True)
    if files:
        # Also honor user/package-specific Git ignore rules (including ignored untracked secrets).
        result = subprocess.run(["git", "check-ignore", "--no-index", "-z", "--stdin"], cwd=source,
                                input=b"".join(os.fsencode(name) + b"\0" for name in files), capture_output=True)
        if result.returncode not in (0, 1) or result.stdout:
            fail("Source contains Git-ignored files or git check-ignore failed")
    for name in files:
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if art and name.startswith("runtime/") and name.endswith(".ps1"):
            # Only the distributed scripts need Windows PowerShell 5.1's encoding marker.
            text = (source / name).read_bytes().decode("utf-8")
            if text.startswith("\ufeff"):
                fail(f"Source file must be UTF-8 without BOM: {name}")
            target.write_bytes(codecs.BOM_UTF8 + text.encode("utf-8"))
        else:
            shutil.copyfile(source / name, target)


def archive(source, target):
    with zipfile.ZipFile(target, "x") as archive_file:
        for name in regular_tree(source):
            entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            # Use explicit DOS regular-file attributes on every platform.
            # zipfile's implicit Unix permissions under a Windows origin fail
            # AssetLibrary's check for a consistent ZIP creator/attribute pair.
            entry.create_system = 0
            entry.external_attr = 0x20
            with archive_file.open(entry, "w") as out, (source / name).open("rb") as src:
                shutil.copyfileobj(src, out)
    digest = sha(target)
    target.with_suffix(".zip.sha256").write_text(f"{digest}  {target.name}\n", encoding="ascii", newline="\n")
