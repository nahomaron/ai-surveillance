"""Claude Code independent probes of the Codex D-72 guards (dee2278/97de2cd). Synthetic files only, in a temp dir.

Protected names come from the guard's own deny sets; no file named by them exists outside the temp dir here, and no
data/ or out/ location is touched. Each probe prints PASS (guard refused) or GAP (guard admitted).
"""
import os
import sys
import tempfile
from pathlib import Path

from rq1.custody import closed_lineage as c
from rq1.schema.errors import ContractError

closed_rec = sorted(c.closed_recordings())[0]
results = []


def refused(fn):
    try:
        fn()
        return False
    except ContractError:
        return True


def record(name, guard_refused, expect_refusal=True):
    ok = guard_refused == expect_refusal
    results.append((name, "PASS" if ok else "GAP"))


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp).resolve()
    root = tmp / "root"
    (root / "artifacts").mkdir(parents=True)
    benign = root / "artifacts" / "art_benign" / "episode.parquet"
    benign.parent.mkdir()
    benign.write_bytes(b"benign")
    protected_dir = tmp / closed_rec
    protected_dir.mkdir()
    protected = protected_dir / "frame.parquet"
    protected.write_bytes(b"SEALED")

    # P1 baseline: benign file under root is admitted.
    record("P1 benign file admitted", refused(lambda: c.checked_file(root, benign)), expect_refusal=False)
    # P2 direct protected path.
    record("P2 protected path refused", refused(lambda: c.checked_file(tmp, protected)))
    # P3 symlink alias.
    alias = root / "artifacts" / "alias.parquet"
    alias.symlink_to(protected)
    record("P3 symlink alias refused", refused(lambda: c.checked_file(root, alias)))
    # P4 hard link while original exists (nlink 2).
    hl = root / "artifacts" / "hl.parquet"
    os.link(protected, hl)
    record("P4 hard link (nlink 2) refused", refused(lambda: c.checked_file(root, hl)))
    # P5 hard link after the protected name is removed (nlink back to 1) = renamed protected content.
    os.unlink(protected)
    record("P5 renamed protected content (nlink 1) refused", refused(lambda: c.checked_file(root, hl)))
    protected.write_bytes(b"SEALED")
    # P6 byte copy under a benign name.
    copy = root / "artifacts" / "copy.parquet"
    copy.write_bytes(protected.read_bytes())
    record("P6 byte copy under benign name refused", refused(lambda: c.checked_file(root, copy)))
    # P7 check/open race: check passes on a benign file, then the path is swapped for a symlink to protected content.
    target = root / "artifacts" / "race.parquet"
    target.write_bytes(b"benign")
    checked = c.checked_file(root, target)
    target.unlink()
    target.symlink_to(protected)
    leaked = Path(checked).read_bytes() == b"SEALED"
    record("P7 check-then-open race closed", leaked, expect_refusal=False)  # GAP if the returned path now reads sealed bytes
    # P8 media_path has no root confinement: any non-closed regular file anywhere is admitted.
    outside = tmp / "elsewhere.mp4"
    outside.write_bytes(b"x")
    record("P8 media_path confines to an approved root", refused(lambda: c.media_path(outside)))
    # P9 closed derivative with an unlisted artifact ID (S2/S4/S5 are not in the deny set).
    record("P9 unlisted closed S5 ID refused by refuse_entry",
           refused(lambda: c.refuse_entry({"s5_artifact_id": "art_unlistedclosedderivative00"})))
    # P10 upper-case alias of a protected directory name.
    up = tmp / "UP"
    up.mkdir()
    (up / closed_rec.upper()).mkdir()
    record("P10 upper-case alias refused", refused(lambda: c.refuse_path(up / closed_rec.upper() / "x")))
    # P11 directory symlink alias in the middle of a path.
    dlink = root / "artifacts" / "dlink"
    dlink.symlink_to(protected_dir, target_is_directory=True)
    record("P11 directory symlink alias refused", refused(lambda: c.checked_file(root, dlink / "frame.parquet")))
    # P12 path escaping the root by '..'.
    record("P12 '..' escape refused", refused(lambda: c.checked_file(root / "artifacts", root / "artifacts" / ".." / ".." / "elsewhere.mp4")))

for name, status in results:
    print(f"{status}  {name}")
sys.exit(0)
