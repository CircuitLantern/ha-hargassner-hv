# SPDX-License-Identifier: Apache-2.0
"""Offline artifact identity checks; never import deployed component code."""

import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "fingerprint_installation", Path(__file__).resolve().parents[1] / "tools/fingerprint_installation.py",
)
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


@pytest.fixture
def component(tmp_path):
    root = tmp_path / "custom_components/hargassner_hv"
    (root / "hvclient").mkdir(parents=True)
    for name in ("manifest.json", "hvclient/__init__.py", "hvclient/client.py"):
        (root / name).write_text("raise RuntimeError('must not import')\n")
    return root


def test_fingerprint_deterministic_without_importing_or_writing(component):
    before = {p: p.read_bytes() for p in component.rglob("*") if p.is_file()}
    first = tool.fingerprint(component)
    assert first == tool.fingerprint(component)
    assert before == {p: p.read_bytes() for p in component.rglob("*") if p.is_file()}
    assert first["files"]["hvclient/client.py"] == hashlib.sha256(
        before[component / "hvclient/client.py"],
    ).hexdigest()


def test_only_interpreter_caches_are_ignored(component):
    before = tool.fingerprint(component)
    (component / "__pycache__").mkdir()
    (component / "__pycache__/old.pyc").write_bytes(b"compiled")
    (component / "old.pyo").write_bytes(b"compiled")
    assert tool.fingerprint(component) == before
    (component / "extra.py").write_text("# unexpected source")
    assert tool.compare(before, tool.fingerprint(component))["extra"] == ["extra.py"]


def test_comparison_reports_changed_missing_and_extra(component):
    before = tool.fingerprint(component)
    (component / "hvclient/client.py").write_text("# changed")
    (component / "manifest.json").unlink()
    (component / "unexpected.json").write_text("{}")
    files = dict(before["files"])
    files.pop("manifest.json")
    files["hvclient/client.py"] = "0" * 64
    files["unexpected.json"] = "1" * 64
    result = tool.compare(before, {"files": files, "payload_sha256": "unverified"})
    assert result["matches"] is False
    assert result["missing"] == ["manifest.json"]
    assert result["changed"] == ["hvclient/client.py"]
    assert result["extra"] == ["unexpected.json"]


@pytest.mark.parametrize("target", ["file", "directory", "cache"])
def test_symlinks_refused_even_in_cache(component, target):
    path = component / ("__pycache__" if target == "cache" else "link")
    path.symlink_to(component / "hvclient" if target == "directory" else component / "manifest.json")
    with pytest.raises(ValueError, match="Symlinks"):
        tool.fingerprint(component)


def test_missing_required_and_oversized_files(component, monkeypatch):
    monkeypatch.setattr(tool, "MAX_FILE_BYTES", 1)
    with pytest.raises(ValueError, match="oversized"):
        tool.fingerprint(component)
    (component / "hvclient/client.py").unlink()
    monkeypatch.setattr(tool, "MAX_FILE_BYTES", 4096)
    with pytest.raises(ValueError, match="bundled SDK"):
        tool.fingerprint(component)


def test_saved_fingerprint_validates_inventory_digest(component, tmp_path):
    path = tmp_path / "fingerprint.json"
    result = tool.fingerprint(component)
    path.write_text(json.dumps(result))
    assert tool.load(path) == result
    result["files"]["hvclient/client.py"] = "0" * 64
    path.write_text(json.dumps(result))
    with pytest.raises(ValueError, match="checksum"):
        tool.load(path)


@pytest.mark.parametrize("name", ["../private", "/private", "__pycache__/file.pyc"])
def test_bad_inventory_paths(component, tmp_path, name):
    result = tool.fingerprint(component)
    result["files"][name] = "0" * 64
    path = tmp_path / "fingerprint.json"
    path.write_text(json.dumps(result))
    with pytest.raises(ValueError, match="entry"):
        tool.load(path)


def test_reference_uses_commit_not_working_tree(component):
    root = component.parents[1]

    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args], stderr=subprocess.DEVNULL)

    git("init")
    git("add", ".")
    git("-c", "user.name=Synthetic", "-c", "user.email=synthetic@example.invalid",
        "-c", "commit.gpgsign=false", "commit", "-m", "synthetic")
    expected = tool.fingerprint(component)
    (component / "hvclient/client.py").write_text("# uncommitted change")
    result = tool.reference("HEAD", root)
    assert result["files"] == expected["files"]
    assert result["payload_sha256"] == expected["payload_sha256"]
    assert tool.compare(result, tool.fingerprint(component))["changed"] == ["hvclient/client.py"]
    with pytest.raises(ValueError, match="revision"):
        tool.reference("--help", root)


def test_cli_difference_and_private_error_output(component, tmp_path):
    import sys

    script = Path(tool.__file__)
    expected = tmp_path / "expected.json"
    installed = tmp_path / "installed.json"
    expected.write_text(json.dumps(tool.fingerprint(component)))
    (component / "hvclient/client.py").write_text("# changed")
    installed.write_text(json.dumps(tool.fingerprint(component)))
    result = subprocess.run(
        [sys.executable, "-B", str(script), "compare", str(expected), str(installed)],
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 1
    assert json.loads(result.stdout)["changed"] == ["hvclient/client.py"]
    result = subprocess.run(
        [sys.executable, "-B", str(script), "scan", str(tmp_path / "private-host-secret")],
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 2
    assert result.stdout == ""
    assert "private-host-secret" not in result.stderr
    assert "Traceback" not in result.stderr
