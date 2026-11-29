"""Codex D-70 custodian-only check of known local locations and macOS image state."""
import argparse
import json
from pathlib import Path
import sys

from custodian_transfer import HERE, KNOWN_MIXED, attached, manifest_rows, registered_worktrees, require_encrypted

sys.path.insert(0, str(HERE.parent))
from custody_inventory import inventory


def exists(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return False
    return True


def receipt_matches(receipt, manifest, archive_uuid):
    return (receipt.get("manifest_rows_sha256") == manifest["rows_sha256"]
            and receipt.get("archive_uuid") == archive_uuid
            and receipt.get("archive_detached") is True
            and receipt.get("research_owner_action") == "move"
            and receipt.get("manifest_paths_remaining") == 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("archive_image", type=Path)
    parser.add_argument("custodian_receipt", type=Path)
    args = parser.parse_args()
    workspace = args.workspace.resolve(strict=True)
    image = args.archive_image.resolve(strict=True)
    manifest = json.loads((HERE / "transfer_manifest.json").read_text(encoding="utf-8"))
    rows = manifest_rows(manifest)
    receipt = json.loads(args.custodian_receipt.read_text(encoding="utf-8"))
    worktrees = registered_worktrees()
    issues = []
    if not receipt_matches(receipt, manifest, require_encrypted(image)):
        issues.append("Removal receipt does not match the archive and approved manifest")
    for tree in sorted({workspace, *worktrees}):
        for name in ("data", "out"):
            entry = tree / name
            resolved = entry.resolve()
            if exists(entry) and resolved not in {tree / name, workspace / name}:
                issues.append(f"Unexpected worktree root: {entry}")
    if not issues:
        for tree in sorted({workspace, *worktrees}):
            left = [row["path"] for row in rows if exists(tree / row["path"])]
            left.extend(p for p in KNOWN_MIXED if exists(tree / p) and p not in left)
            if left:
                issues.append(f"{len(left)} manifest or known mixed locations remain at {tree}")
            inv = inventory(tree, include_aliases=False)
            counts = (sum(v.get("closed", {}).get("files", 0) for v in inv["raw_by_name"].values())
                      + sum(v.get("closed_artifact_dirs", 0) for v in inv["derived_artifacts"].values())
                      + sum(v["files"] for v in inv["mixed_archives"].values())
                      + sum(v["files"] for v in inv["historical_test_locations"].values()))
            if counts:
                issues.append(f"Known lineage remains in the names-only inventory at {tree}")
    if attached(image):
        issues.append("Archive is attached")
    if any(p in image.parents for p in {workspace, *worktrees}):
        issues.append("Archive is inside a development checkout")
    print(json.dumps({"known_local_isolation_checks_passed": not issues, "issues": issues,
                      "manifest_rows_sha256": manifest["rows_sha256"],
                      "scope": "Registered Git worktrees, known paths and local disk-image metadata"}))
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
