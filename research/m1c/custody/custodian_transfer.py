"""Codex D-70 transfer. Only the Research Owner operates the production CLI."""
import argparse
from collections import Counter
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import plistlib
import shutil
import signal
import stat
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
# Tracked records identify these mixed locations outside the first manifest.
KNOWN_MIXED = ("out/s0_sdg", "out/colab/reporting_test")
IMAGE_NAME = "RQ1_CLOSED_ARCHIVE.sparsebundle"
DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
FILE = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK


def require(condition, message):
    if not condition:
        raise ValueError(message)


def path_parts(value):
    require(isinstance(value, str) and not any(ord(c) < 32 for c in value), "Invalid path")
    parts = PurePosixPath(value).parts
    require(parts and "/".join(parts) == value and ".." not in parts and parts[0] != "/",
            f"Noncanonical relative path: {value!r}")
    return parts


def manifest_rows(manifest):
    rows = manifest["rows"]
    require(isinstance(rows, list) and rows, "Empty manifest")
    seen = set()
    for row in rows:
        path = row["path"]
        parts = path_parts(path)
        require(len(parts) > 1 and parts[0] in {"data", "out"}, f"Outside custody roots: {path}")
        require(path not in seen, f"Duplicate manifest path: {path}")
        for field in ("files", "bytes"):
            require(type(row[field]) is int and row[field] >= 0, f"Invalid {field}: {path}")
        seen.add(path)
    folded = {p.casefold() for p in seen}
    require(len(folded) == len(seen), "Case-colliding manifest paths")
    for path in seen:
        require(not any(a.as_posix().casefold() in folded for a in PurePosixPath(path).parents),
                f"Overlapping manifest path: {path}")
    digest = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    require(manifest["rows_sha256"] == digest, "Manifest digest mismatch")
    require(manifest["entries"] == len(rows), "Manifest entry count mismatch")
    for field in ("files", "bytes"):
        require(manifest[field] == sum(row[field] for row in rows), f"Manifest {field} total mismatch")
    return rows


@contextmanager
def directory(root, parts=()):
    """Open each component without following symlinks or crossing source filesystems."""
    fd = os.open(root, DIRECTORY)
    device = os.fstat(fd).st_dev
    try:
        for part in parts:
            child = os.open(part, DIRECTORY, dir_fd=fd)
            os.close(fd)
            fd = child
            require(os.fstat(fd).st_dev == device, "Nested mount in custody path")
        yield fd
    finally:
        os.close(fd)


def signature(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_nlink)


def process_file(fd, name, expected, output=None):
    with os.fdopen(os.open(name, FILE, dir_fd=fd), "rb") as source:
        require(signature(os.fstat(source.fileno())) == signature(expected), f"File changed: {name}")
        digest = hashlib.sha256()
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
            if output is not None:
                output.write(block)
        require(signature(os.fstat(source.fileno())) == signature(expected), f"File changed: {name}")
        return digest.hexdigest()


def scan(root, rows=None, allow_missing=False):
    """Hash regular files, record directories and links, and reject escaping namespaces."""
    records, identities, links = {}, {}, Counter()

    def walk(fd, name, path, device):
        info = os.stat(name, dir_fd=fd, follow_symlinks=False)
        require(info.st_dev == device, f"Nested mount: {path}")
        identities[path] = signature(info)
        mode = stat.S_IMODE(info.st_mode)
        if stat.S_ISDIR(info.st_mode):
            records[path] = {"type": "directory", "mode": mode}
            child = os.open(name, DIRECTORY, dir_fd=fd)
            try:
                require(signature(os.fstat(child)) == signature(info), f"Directory changed: {path}")
                for entry in sorted(os.listdir(child)):
                    next_path = path + "/" + entry if path else entry
                    path_parts(next_path)
                    walk(child, entry, next_path, device)
                require(signature(os.fstat(child)) == signature(info), f"Directory changed: {path}")
            finally:
                os.close(child)
        elif stat.S_ISREG(info.st_mode):
            records[path] = {"type": "file", "mode": mode, "size": info.st_size,
                             "mtime_ns": info.st_mtime_ns, "sha256": process_file(fd, name, info)}
            links[(info.st_dev, info.st_ino)] += 1
        elif stat.S_ISLNK(info.st_mode):
            target = os.readlink(name, dir_fd=fd)
            records[path] = {"type": "link", "size": info.st_size, "target": target}
        else:
            raise ValueError(f"Unsupported filesystem object: {path}")

    if rows is None:
        with directory(root) as fd:
            for name in sorted(os.listdir(fd)):
                path_parts(name)
                walk(fd, name, name, os.fstat(fd).st_dev)
    else:
        for row in rows:
            path = row["path"]
            parts = path_parts(path)
            try:
                with directory(root, parts[:-1]) as fd:
                    os.stat(parts[-1], dir_fd=fd, follow_symlinks=False)
                    walk(fd, parts[-1], path, os.fstat(fd).st_dev)
            except FileNotFoundError:
                if not allow_missing or path in records:
                    raise
    for path, record in records.items():
        if record["type"] == "file":
            identity = identities[path]
            require(links[identity[:2]] == identity[-1], f"Hard link outside the selected paths: {path}")
    folded = {path.casefold() for path in records}
    require(len(folded) == len(records), "Case-colliding custody objects")
    return records, identities


def check_links(records):
    parents = {p.as_posix() for name in records for p in PurePosixPath(name).parents}
    for path, record in records.items():
        if record["type"] != "link":
            continue
        target = record["target"]
        require(target and not target.startswith("/"), f"Absolute link requires custodian resolution: {path}")
        # Resolve components in order so a link/directory traversal cannot be hidden by '..'.
        current = list(PurePosixPath(path).parts[:-1])
        components = target.split("/")
        for index, component in enumerate(components):
            if component == "..":
                require(current, f"Link escapes archive: {path}")
                current.pop()
            elif component not in {"", "."}:
                current.append(component)
                if index < len(components) - 1:
                    record_at_component = records.get("/".join(current))
                    # Structural parents are created in the archive and are real directories.
                    require(("/".join(current) in parents if record_at_component is None
                             else record_at_component["type"] == "directory"),
                            f"Link traverses a non-directory: {path}")
        target_record = records.get("/".join(current))
        require(target_record is not None and target_record["type"] == "file",
                f"Link must resolve to a manifested regular file: {path}")


def check_coverage(rows, records):
    """Bind the inventory to every committed row and its independent file and byte totals."""
    counts = {row["path"]: [0, 0] for row in rows}
    for path, record in records.items():
        owner = next((part.as_posix() for part in (PurePosixPath(path), *PurePosixPath(path).parents)
                      if part.as_posix() in counts), None)
        require(owner is not None, f"Unexpected archive path: {path}")
        if record["type"] != "directory":
            counts[owner][0] += 1
            counts[owner][1] += record["size"]
    for row in rows:
        path = row["path"]
        require(path in records and counts[path] == [row["files"], row["bytes"]],
                f"Missing row or manifest count/size mismatch: {path}")


def copy_inventory(source, destination, records):
    destination.mkdir(mode=0o700)
    for path, record in sorted(records.items()):
        output = destination / path
        output.parent.mkdir(parents=True, exist_ok=True)
        kind = record["type"]
        if kind == "directory":
            output.mkdir(exist_ok=True)
        elif kind == "link":
            output.symlink_to(record["target"])
        else:
            parts = path_parts(path)
            with directory(source, parts[:-1]) as fd, output.open("xb") as stream:
                info = os.stat(parts[-1], dir_fd=fd, follow_symlinks=False)
                require(stat.S_ISREG(info.st_mode), f"Source is no longer regular: {path}")
                require(process_file(fd, parts[-1], info, stream) == record["sha256"], f"Source changed: {path}")
            output.chmod(record["mode"])
            os.utime(output, ns=(record["mtime_ns"], record["mtime_ns"]))
    for path, record in sorted(records.items(), reverse=True):
        if record["type"] == "directory":
            (destination / path).chmod(record["mode"])


def verify_tree(root, rows, expected):
    records, _ = scan(root)
    structural = {a.as_posix() for row in rows for a in PurePosixPath(row["path"]).parents} - {"."}
    for path in structural:
        require(records.pop(path, {}).get("type") == "directory", f"Invalid archive parent: {path}")
    check_coverage(rows, records)
    check_links(records)
    require(records == expected, "Archive or restored tree differs from approved inventory")


def remove_verified(root, rows, expected):
    records, ids = scan(root, rows, allow_missing=True)
    require(all(expected.get(p) == r for p, r in records.items()), "Workspace changed; removal stopped")
    # Never recursively remove a tree. Newly introduced entries make rmdir fail.
    for path in sorted(records, key=lambda p: (p.count("/"), p), reverse=True):
        parts = path_parts(path)
        with directory(root, parts[:-1]) as fd:
            entry = parts[-1]
            info = os.stat(entry, dir_fd=fd, follow_symlinks=False)
            before = ids[path]
            if records[path]["type"] == "directory":
                require(signature(info)[:3] == before[:3], f"Directory replaced: {path}")
                os.rmdir(entry, dir_fd=fd)
            else:
                # Removing one hard link changes ctime and nlink of its remaining aliases.
                now = signature(info)
                require(now[:5] == before[:5] and (now[5:] == before[5:] or before[-1] > 1),
                        f"Object changed: {path}")
                os.unlink(entry, dir_fd=fd)
    require(not scan(root, rows, allow_missing=True)[0], "Workspace still contains manifest paths")
    return len(records)


def hdi(*args, output=False):
    return subprocess.run(["/usr/bin/hdiutil", *map(str, args)], check=True,
                          stdout=subprocess.PIPE if output else None).stdout


def attachments(image):
    entries = plistlib.loads(hdi("info", "-plist", output=True))["images"]
    return [item for item in entries if item.get("image-path") and Path(item["image-path"]).resolve() == image]


def attached(image):
    return bool(attachments(image))


def require_encrypted(image):
    info = plistlib.loads(hdi("isencrypted", "-plist", image, output=True))
    require(info.get("encrypted") is True and info.get("uuid"), "Expected an identifiable encrypted disk image")
    return info["uuid"]


@contextmanager
def mounted(image, readonly=False):
    require(not attached(image), "Archive is already attached")
    mount = Path(tempfile.mkdtemp(prefix="rq1-custody-")).resolve()
    try:
        options = ["-readonly"] if readonly else []
        hdi("attach", "-nobrowse", "-noautoopen", "-mountpoint", mount, *options, image)
        points = {Path(entity["mount-point"]).resolve() for image_info in attachments(image)
                  for entity in image_info["system-entities"] if "mount-point" in entity}
        require(points == {mount} and os.path.ismount(mount), "Archive mount could not be verified")
        if readonly:
            require(os.statvfs(mount).f_flag & os.ST_RDONLY, "Archive remount is writable")
        yield mount
    finally:
        if os.path.ismount(mount):
            hdi("detach", mount)
        require(not attached(image), f"Archive still attached; detach manually: {mount}")
        mount.rmdir()


def write_json(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, sort_keys=True)
        stream.flush()
        os.fsync(stream.fileno())


def transfer(workspace, manifest, image):
    rows = manifest_rows(manifest)
    if not image.exists():
        before, _ = scan(workspace, rows)
        check_coverage(rows, before)
        check_links(before)
        required = 2 * manifest["bytes"] + 2 * 1024**3
        require(shutil.disk_usage(image.parent).free >= required, f"Need at least {required} free bytes")
        size_gib = max(64, (required + 1024**3 - 1) // 1024**3 + 2)
        hdi("create", "-size", f"{size_gib}g", "-type", "SPARSEBUNDLE", "-fs", "Case-sensitive APFS",
            "-encryption", "AES-256", "-volname", "RQ1_CLOSED_ARCHIVE", image)
        require_encrypted(image)
        with mounted(image) as disk:
            copy_inventory(workspace, disk / "workspace", before)
            verify_tree(disk / "workspace", rows, before)
            copy_inventory(disk / "workspace", disk / "restore_check", before)
            verify_tree(disk / "restore_check", rows, before)
            shutil.rmtree(disk / "restore_check")
            after, _ = scan(workspace, rows)
            require(before == after, "Workspace changed during archive preparation")
            write_json(disk / "complete.json", {"manifest": manifest, "inventory": before})
    require_encrypted(image)
    with mounted(image, readonly=True) as disk:
        with os.fdopen(os.open(disk / "complete.json", FILE), encoding="utf-8") as stream:
            receipt = json.load(stream)
        require(receipt["manifest"] == manifest, "Archive was prepared for a different manifest")
        expected = receipt["inventory"]
        check_coverage(rows, expected)
        verify_tree(disk / "workspace", rows, expected)
        present, _ = scan(workspace, rows, allow_missing=True)
        require(all(expected.get(p) == r for p, r in present.items()), "Workspace changed since preparation")
    require(not attached(image), "Archive isolation failed")
    if input("Archive verified after read-only remount and detached. Type MOVE to remove matching originals: ") != "MOVE":
        return None
    require(not attached(image), "Archive reattached before removal")
    removed = remove_verified(workspace, rows, expected)
    require(not attached(image), "Archive reattached during removal")
    return removed


def require_mixed_coverage(workspace, rows):
    paths = {row["path"] for row in rows}
    for item in KNOWN_MIXED:
        parts = path_parts(item)
        try:
            with directory(workspace, parts[:-1]) as fd:
                os.stat(parts[-1], dir_fd=fd, follow_symlinks=False)
        except FileNotFoundError:
            continue
        require(item in paths, f"Mixed location requires custodian reconciliation and manifest review: {item}")


def registered_worktrees():
    listing = subprocess.run(["git", "-C", str(HERE), "worktree", "list", "--porcelain", "-z"],
                             check=True, capture_output=True).stdout
    return [Path(os.fsdecode(line[9:])).resolve() for line in listing.split(b"\0") if line.startswith(b"worktree ")]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive_dir", type=Path, help="Existing owner-controlled storage outside every development checkout")
    parser.add_argument("--workspace", type=Path, required=True, help="Physical workspace containing data and out")
    args = parser.parse_args()
    require(sys.stdin.isatty() and sys.stdout.isatty(), "Use a private interactive Terminal")
    os.umask(0o077)
    workspace = args.workspace.resolve(strict=True)
    archive = args.archive_dir.resolve(strict=True)
    require(archive != workspace and workspace not in archive.parents, "Archive is inside the workspace")
    require(all(t != archive and t not in archive.parents for t in registered_worktrees()),
            "Archive is inside a Git worktree")
    require(archive.stat().st_uid == os.getuid() and archive.stat().st_mode & 0o077 == 0,
            "Archive directory must be private and owned by the custodian")
    image = archive / IMAGE_NAME
    require(not image.is_symlink(), "Archive image must not be a symlink")
    manifest = json.loads((HERE / "transfer_manifest.json").read_text(encoding="utf-8"))
    require_mixed_coverage(workspace, manifest_rows(manifest))
    print(f"Workspace: {workspace}\nProtected archive: {image}")
    require(input("Confirm exclusive workspace access and protected storage. Type PREPARE: ") == "PREPARE",
            "Preparation cancelled")
    with os.fdopen(os.open(archive / ".rq1-custody.lock", FILE | os.O_CREAT, 0o600)) as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        removed = transfer(workspace, manifest, image)
        image_uuid = require_encrypted(image)
        require(not attached(image), "Archive is attached; no isolation receipt issued")
        fd, receipt_name = tempfile.mkstemp(prefix="d70-receipt-", suffix=".json", dir=archive)
        with os.fdopen(fd, "w", encoding="utf-8") as receipt:
            json.dump({"manifest_rows_sha256": manifest["rows_sha256"], "manifest_entries": manifest["entries"],
                       "archived_files": manifest["files"], "archive_uuid": image_uuid, "archive_detached": True,
                       "removed_filesystem_objects_this_run": removed,
                       "manifest_paths_remaining": None if removed is None else 0,
                       "research_owner_action": "retained" if removed is None else "move"}, receipt, indent=2)
    print(f"Custodian receipt: {receipt_name}")
    if removed is not None:
        print(f"Removed {removed} verified filesystem objects this run. Image detached.")
    else:
        print("Archive detached. Originals retained.")


def stop(signum, _frame):
    raise KeyboardInterrupt(f"Interrupted by signal {signum}")


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGHUP, stop)
    try:
        main()
    except (Exception, KeyboardInterrupt) as exc:
        sys.exit(f"Custody halted: {exc}. See CODEX_CUSTODY.md before retrying.")
