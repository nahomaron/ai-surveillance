"""Codex D-70 checks. Every byte comes from disposable synthetic fixtures."""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "research/m1c/custody"))
import custodian_transfer as ct


def manifest(rows):
    return {"rows": rows, "entries": len(rows), "files": sum(r["files"] for r in rows),
            "bytes": sum(r["bytes"] for r in rows),
            "rows_sha256": hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()}


def row(path, files=1, size=3):
    return {"path": path, "files": files, "bytes": size}


@pytest.fixture
def backends(tmp_path, monkeypatch):
    workspace = tmp_path / "workspace"
    archive = tmp_path / "archive"
    tree = workspace / "data/group"
    tree.mkdir(parents=True)
    archive.mkdir()
    (tree / "a").write_bytes(b"AAA")
    (tree / "b").write_bytes(b"BBB")
    (tree / "empty").mkdir()
    (workspace / "out").mkdir()
    (workspace / "out/link").symlink_to("../data/group/a")
    image = archive / ct.IMAGE_NAME
    events = []

    @contextmanager
    def mounted(p, readonly=False):
        events.append(("mount", readonly))
        yield p
        events.append(("detach", readonly))

    monkeypatch.setattr(ct, "mounted", mounted)
    monkeypatch.setattr(ct, "require_encrypted", lambda _: None)
    monkeypatch.setattr(ct, "attached", lambda _: False)
    monkeypatch.setattr(ct, "hdi", lambda *args: Path(args[-1]).mkdir())
    monkeypatch.setattr("builtins.input", lambda _: "MOVE")
    rows = [row("data/group", 2, 6), row("out/link", size=len("../data/group/a"))]
    return SimpleNamespace(ws=workspace, img=image, tree=tree, m=manifest(rows), events=events)


def test_copy_restore_readonly_remount_then_remove(backends):
    f = backends
    assert ct.transfer(f.ws, f.m, f.img) == 5
    assert f.events == [("mount", False), ("detach", False), ("mount", True), ("detach", True)]
    assert (f.img / "workspace/out/link").read_bytes() == b"AAA"
    assert (f.img / "workspace/data/group/empty").is_dir()
    assert not f.tree.exists()
    assert not (f.img / "restore_check").exists()


@pytest.mark.parametrize("path", ["/tmp/x", "out", "out/../../outside", "out//x", "out/./x", "out/x\n", "docs/x"])
def test_manifest_refuses_unsafe_path(path):
    with pytest.raises(ValueError):
        ct.manifest_rows(manifest([row(path)]))


@pytest.mark.parametrize("other", ["out/x", "out/x/nested", "out/X"])
def test_manifest_refuses_overlap(other):
    with pytest.raises(ValueError):
        ct.manifest_rows(manifest([row("out/x"), row(other)]))


def test_fresh_missing_row_keeps_originals(backends):
    f = backends
    (f.ws / "out/link").unlink()
    with pytest.raises(FileNotFoundError):
        ct.transfer(f.ws, f.m, f.img)
    assert (f.tree / "a").exists() and not f.img.exists()


def test_escaping_parent_symlink_is_not_walked(backends):
    f = backends
    other = f.ws.parent / "external"
    (f.ws / "data").rename(other)
    (f.ws / "data").symlink_to(other)
    with pytest.raises(OSError):
        ct.transfer(f.ws, f.m, f.img)
    assert (other / "group/a").read_bytes() == b"AAA" and not f.img.exists()


@pytest.mark.parametrize("link_type", ["symlink", "hardlink"])
def test_external_dependency_stops_preparation(backends, link_type):
    f = backends
    external = f.ws.parent / "other"
    external.write_bytes(b"AAA")
    if link_type == "symlink":
        link = f.ws / "out/link"
        link.unlink()
        link.symlink_to("../other")
        f.m = manifest([f.m["rows"][0], row("out/link", size=len("../other"))])
    else:
        (f.tree / "a").unlink()
        (f.tree / "a").hardlink_to(external)
    with pytest.raises(ValueError, match="must resolve|Hard link outside"):
        ct.transfer(f.ws, f.m, f.img)
    assert external.read_bytes() == b"AAA" and not f.img.exists()


@pytest.mark.parametrize("fault", ["checksum", "extra", "restoration", "detach"])
def test_verification_or_detach_failure_prevents_removal(backends, monkeypatch, fault):
    f = backends
    copy = ct.copy_inventory
    mounted = ct.mounted

    def copy_fault(source, destination, records):
        copy(source, destination, records)
        if fault == "checksum" and destination.name == "workspace":
            (destination / "data/group/a").write_bytes(b"OUT")
        if fault == "extra" and destination.name == "workspace":
            (destination / "extra").touch()
        if fault == "restoration" and destination.name == "restore_check":
            raise OSError("synthetic restore failure")

    @contextmanager
    def detach_fault(*args, **kwargs):
        with mounted(*args, **kwargs) as disk:
            yield disk
        if fault == "detach" and kwargs.get("readonly"):
            raise OSError("synthetic detach failure")

    monkeypatch.setattr(ct, "copy_inventory", copy_fault)
    monkeypatch.setattr(ct, "mounted", detach_fault)
    with pytest.raises((ValueError, OSError)):
        ct.transfer(f.ws, f.m, f.img)
    assert (f.tree / "a").read_bytes() == b"AAA"
    assert (f.ws / "out/link").is_symlink()


def test_completed_archive_resumes_after_interrupted_removal(backends, monkeypatch):
    f = backends
    remove = ct.remove_verified

    def interrupt(*args):
        (f.tree / "a").unlink()
        raise KeyboardInterrupt

    monkeypatch.setattr(ct, "remove_verified", interrupt)
    with pytest.raises(KeyboardInterrupt):
        ct.transfer(f.ws, f.m, f.img)
    assert (f.tree / "b").exists()
    monkeypatch.setattr(ct, "remove_verified", remove)
    assert ct.transfer(f.ws, f.m, f.img) == 4
    assert (f.img / "workspace/out/link").read_bytes() == b"AAA"
    assert not f.tree.exists()


def test_retry_requires_complete_intact_archive(backends, monkeypatch):
    f = backends
    f.img.mkdir()
    with pytest.raises(FileNotFoundError):
        ct.transfer(f.ws, f.m, f.img)
    assert (f.tree / "a").exists()


def test_known_mixed_location_must_be_reconciled_before_transfer(backends):
    f = backends
    (f.ws / "out/s0_sdg").mkdir()
    with pytest.raises(ValueError, match="Mixed location requires custodian reconciliation"):
        ct.require_mixed_coverage(f.ws, f.m["rows"])


def test_isolation_requires_the_same_image_and_a_completed_removal(backends):
    from verify_isolation import receipt_matches

    manifest = backends.m
    receipt = {"manifest_rows_sha256": manifest["rows_sha256"], "archive_uuid": "synthetic-image-a",
               "archive_detached": True, "research_owner_action": "move", "manifest_paths_remaining": 0}
    assert receipt_matches(receipt, manifest, "synthetic-image-a")
    assert not receipt_matches(receipt, manifest, "synthetic-image-b")
    assert not receipt_matches({**receipt, "research_owner_action": "retained"}, manifest, "synthetic-image-a")
    assert not receipt_matches({**receipt, "manifest_rows_sha256": "other"}, manifest, "synthetic-image-a")
