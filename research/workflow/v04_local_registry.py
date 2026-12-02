"""Run a `rq1` command with the store registry at `out/v04_ux/registry_local.json` (D-77 STEP 7).

In the `ai-surveillance--v03` worktree, `out/review` and `out/demo_render` are symlinks into the `v02-demo` worktree, and the
default registry `out/review/registry.json` is v02-demo's. This wrapper keeps V-04 rehearsal stores and their registry
entries inside `out/v04_ux/`, which is a real folder of this worktree. It changes nothing else.

    PYTHONPATH=src tools/offline_tests.sh .venv/bin/python research/workflow/v04_local_registry.py rq1.workflow demo --source render \
        --root out/demo_render/detector_gd_final --store out/v04_ux/<store> --seed 2026112901
    PYTHONPATH=src .venv/bin/python research/workflow/v04_local_registry.py rq1.review init --store out/v04_ux/<store> --owner owner_demo
    PYTHONPATH=src .venv/bin/python research/workflow/v04_local_registry.py rq1.review demo-users --store out/v04_ux/<store>
    PYTHONPATH=src tools/offline_tests.sh .venv/bin/python research/workflow/v04_local_registry.py rq1.review serve \
        --store out/v04_ux/<store> --port 8765 --display-tz America/New_York
"""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

from rq1.review import registry as REG

LOCAL = Path("out/v04_ux/registry_local.json").resolve()
if any(p.is_symlink() for p in (LOCAL.parent, *LOCAL.parent.parents)):
    raise SystemExit(f"STOP: {LOCAL.parent} is reached through a symlink; it must be a real folder of this worktree")
REG.StoreRegistry.default = classmethod(lambda cls: cls(LOCAL))

if __name__ == "__main__":
    module = sys.argv.pop(1)
    sys.argv[0] = module
    runpy.run_module(module, run_name="__main__", alter_sys=True)
