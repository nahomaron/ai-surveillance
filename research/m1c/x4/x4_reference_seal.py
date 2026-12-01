"""M1c X4 Stage 2 reference seal (X4 execution-gate correction C, 30 Nov 2026).

Binds a rendered clip's scientific reference artifacts to their generation: the scene spec, the renderer provenance, the
landmark file and every reference mask, each by SHA-256. `render_batch.sh` writes the seal immediately after Blender
finishes (`at_render`). E1_1001 was rendered before this step existed; its seal is written from the authorised artifacts
as they stand and is labelled `post_hoc`.

The seal alone is not trusted: whoever can substitute a mask can rewrite the seal. The SHA-256 of each clip's seal file
is therefore committed in `x4_reference_seals.json` (a tracked file under the clean-tree requirement) before any
detector run, and the gate (`x4_s2_validate.check_reference`) requires seal file = committed digest, and every sealed
file = its recorded hash, before any estimate.

  PYTHONPATH=src .venv/bin/python research/m1c/x4/x4_reference_seal.py at_render out/m1c/render/clips/E1_1014
  PYTHONPATH=src .venv/bin/python research/m1c/x4/x4_reference_seal.py record out/m1c/render/clips/E1_1014 ...

`record` adds each clip's seal digest to `x4_reference_seals.json`; it never overwrites a different existing digest.
Nothing here reads, defines or changes reference eligibility, the measurement constructs or the visibility rules.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RECORD = ROOT / "research/m1c/x4/x4_reference_seals.json"
SEAL_VERSION = "x4-reference-seal-v1"
SEAL_FILE = "provenance/reference_seal.json"
FIXED = ("sim/scene_spec.json", "provenance/render_cycles.json", "reference/landmarks.json")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for block in iter(lambda: f.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


def files_digest(files: dict) -> str:
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()


def sealed_files(clip_dir: Path) -> list[str]:
    """Everything sealed: the fixed files and every file under reference/masks (whatever is present; the gate compares
    the set with the declared timeline)."""
    import os
    clip_dir = Path(clip_dir)
    masks = sorted(str((Path(d) / f).relative_to(clip_dir)) for d, _, fs in os.walk(clip_dir / "reference/masks", followlinks=True) for f in fs)
    return list(FIXED) + masks


def make_seal(clip_dir: Path, when: str) -> dict:
    if when not in ("at_render", "post_hoc"):
        raise ValueError(when)
    clip_dir = Path(clip_dir)
    files = {rel: sha256_file(clip_dir / rel) for rel in sealed_files(clip_dir)}
    return {"seal_version": SEAL_VERSION, "clip": clip_dir.name, "sealed": when, "files": files, "files_sha256": files_digest(files)}


def write_seal(clip_dir: Path, when: str) -> str:
    p = Path(clip_dir) / SEAL_FILE
    if p.exists():
        raise SystemExit(f"{p} exists; a seal is written once")
    raw = (json.dumps(make_seal(clip_dir, when), sort_keys=True, indent=1) + "\n").encode()
    p.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def record(clip_dir: Path, path: Path = RECORD) -> str:
    clip_dir = Path(clip_dir)
    digest = sha256_file(clip_dir / SEAL_FILE)
    rec = json.loads(path.read_text()) if path.exists() else {"note": "SHA-256 of each clip's provenance/reference_seal.json, committed before detector inference (X4 gate correction C).", "seals": {}}
    old = rec["seals"].get(clip_dir.name)
    if old is not None and old != digest:
        raise SystemExit(f"{clip_dir.name}: recorded seal {old} differs from {digest}; not overwritten")
    rec["seals"][clip_dir.name] = digest
    path.write_text(json.dumps(rec, sort_keys=True, indent=1) + "\n")
    return digest


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("at_render", "post_hoc", "record"):
        sys.exit("usage: x4_reference_seal.py {at_render|post_hoc|record} <clip dir> ...")
    for d in sys.argv[2:]:
        h = record(Path(d)) if sys.argv[1] == "record" else write_seal(Path(d), sys.argv[1])
        print(json.dumps({"clip": Path(d).name, "action": sys.argv[1], "seal_sha256": h}))
