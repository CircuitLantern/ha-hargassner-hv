#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fingerprint component files without importing code, contacting HA, or writing files."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = "custom_components/hargassner_hv"
MAX_FILE_BYTES = 4 * 1024 * 1024
MAX_FILES = 1000


def payload_path(relative: str) -> bool:
    """Ignore interpreter caches only; unexpected source/data files matter."""
    path = Path(relative)
    return "__pycache__" not in path.parts and path.suffix not in {".pyc", ".pyo"}


def fingerprint(component: Path) -> dict:
    if component.is_symlink() or not component.is_dir():
        raise ValueError("Component must be a real directory")
    files = {}
    for path in sorted(component.rglob("*")):
        if path.is_symlink():
            raise ValueError("Symlinks are not accepted")
        relative = path.relative_to(component).as_posix()
        if not payload_path(relative) or path.is_dir():
            continue
        info = path.stat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_FILE_BYTES:
            raise ValueError("Invalid or oversized component file")
        files[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
        if len(files) > MAX_FILES:
            raise ValueError("Too many component files")
    return document(files)


def document(files: dict[str, str]) -> dict:
    required = {"manifest.json", "hvclient/__init__.py", "hvclient/client.py"}
    if not required <= files.keys():
        raise ValueError("Component must contain manifest and bundled SDK")
    canonical = json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    return {"schema": 1, "files": files,
            "payload_sha256": hashlib.sha256(canonical).hexdigest()}


def reference(revision: str, root: Path = ROOT) -> dict:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,199}", revision):
        raise ValueError("Invalid source revision")

    def git(*args: str) -> bytes:
        return subprocess.check_output(
            ["git", "-C", str(root), *args], stderr=subprocess.DEVNULL,
        )

    commit = git("rev-parse", "--verify", f"{revision}^{{commit}}").decode().strip()
    files = {}
    for entry in git("ls-tree", "-rz", commit, "--", COMPONENT).split(b"\0"):
        if not entry:
            continue
        header, path = entry.split(b"\t", 1)
        mode, kind, blob = header.split()
        if mode not in {b"100644", b"100755"} or kind != b"blob":
            raise ValueError("Source contains a non-regular payload")
        relative = path.decode().removeprefix(COMPONENT + "/")
        if payload_path(relative):
            content = git("cat-file", "blob", blob.decode())
            if len(content) > MAX_FILE_BYTES or len(files) >= MAX_FILES:
                raise ValueError("Source payload exceeds limits")
            files[relative] = hashlib.sha256(content).hexdigest()
    return {**document(files), "source_commit": commit}


def load(path: Path) -> dict:
    if path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError("Fingerprint exceeds input limit")
    value = json.loads(path.read_text())
    if not isinstance(value, dict) or value.get("schema") != 1:
        raise ValueError("Invalid fingerprint schema")
    files = value.get("files")
    if not isinstance(files, dict) or len(files) > MAX_FILES:
        raise ValueError("Invalid file inventory")
    for name, digest in files.items():
        if (not isinstance(name, str) or not name or Path(name).is_absolute()
                or ".." in Path(name).parts or not payload_path(name)
                or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest)):
            raise ValueError("Invalid fingerprint entry")
    checked = document(files)
    if value.get("payload_sha256") != checked["payload_sha256"]:
        raise ValueError("Fingerprint inventory checksum differs")
    return checked


def compare(expected: dict, installed: dict) -> dict:
    before, after = expected["files"], installed["files"]
    missing = sorted(before.keys() - after.keys())
    extra = sorted(after.keys() - before.keys())
    changed = sorted(name for name in before.keys() & after.keys()
                     if before[name] != after[name])
    return {"matches": not (missing or extra or changed), "missing": missing,
            "extra": extra, "changed": changed,
            "expected_payload_sha256": expected["payload_sha256"],
            "installed_payload_sha256": installed["payload_sha256"]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    scan = commands.add_parser("scan", help="run on HA or a private deployed-file copy")
    scan.add_argument("component", type=Path)
    source = commands.add_parser("reference", help="hash committed files, not the working tree")
    source.add_argument("revision")
    check = commands.add_parser("compare")
    check.add_argument("expected", type=Path)
    check.add_argument("installed", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "scan":
            result = fingerprint(args.component)
        elif args.command == "reference":
            result = reference(args.revision)
        else:
            result = compare(load(args.expected), load(args.installed))
    except (OSError, ValueError, subprocess.SubprocessError):
        parser.exit(2, "Fingerprint failed: invalid, inaccessible, or unsupported input.\n")
    print(json.dumps(result, sort_keys=True, indent=2))
    return 1 if result.get("matches") is False else 0


if __name__ == "__main__":
    raise SystemExit(main())
