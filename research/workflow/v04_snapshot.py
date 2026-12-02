"""D-77 R8 items 3, 4 and 8: write `fixtures/ui/v04_snapshot.json` from the dad3eae UI.

Runs the scripted world of `tests/workflow/v04_support.py` on the FX-14e fixture, with deterministic record IDs, and
records: every action form's fields (names, allowed values, required-ness, defaults), the HTTP status of each route per
role, the normalised report log and the four exports (301 CSV/JSON, regulator CSV/JSON at a fixed as_of).

Refuses to write unless `src/` is byte-identical to dad3eae (the snapshot must come from the old UI). Run it twice: the
second run checks that the result is reproducible.

    PYTHONPATH=src tools/offline_tests.sh .venv/bin/python research/workflow/v04_snapshot.py [--check]
"""
from __future__ import annotations

import argparse
import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "dad3eae"
OUT = ROOT / "fixtures" / "ui" / "v04_snapshot.json"
sys.path.insert(0, str(ROOT / "tests" / "workflow"))


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def build() -> str:
    conf = _load("wf_conftest", ROOT / "tests" / "workflow" / "conftest.py")
    sup = _load("v04_support", ROOT / "tests" / "workflow" / "v04_support.py")
    from rq1.fixtures import review_video
    with tempfile.TemporaryDirectory() as tmp, sup.deterministic_ids():
        video = review_video.write(Path(tmp) / "fixture.mp4")
        app = conf.WfApp(Path(tmp) / "wf", video, conf.load_fixture("FX-14e"), display_tz=None)  # dad3eae: no time-zone option
        try:
            world = sup.run_world(app, when_text=lambda utc_text: utc_text)  # dad3eae: the box takes UTC
        finally:
            app.close()
    world["source"] = {"ui_commit": BASE, "fixture": "FX-14e", "as_of": sup.AS_OF,
                       "note": "written by research/workflow/v04_snapshot.py from the dad3eae UI (D-77 R8 items 3, 4, 8)"}
    return sup.dumps(world)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="only compare with the committed snapshot")
    args = ap.parse_args()
    diff = subprocess.run(["git", "diff", "--quiet", BASE, "--", "src"], cwd=ROOT)
    if diff.returncode != 0:
        raise SystemExit(f"STOP: src/ differs from {BASE}; the snapshot must come from the dad3eae UI")
    text = build()
    if args.check:
        same = OUT.read_text(encoding="utf-8") == text
        print("identical" if same else "DIFFERENT")
        raise SystemExit(0 if same else 1)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({len(text)} bytes)")


if __name__ == "__main__":
    main()
