"""M1c development allocation v1 (Claude Code, D-67 D9): role of every held or planned data lineage, with a lineage
conflict check. Existing reservations keep their designations. Nothing is reassigned, and no closed content is read.

  PYTHONPATH=src .venv/bin/python research/m1c/allocation.py   -> research/m1c/allocation_v1.json (exit 1 on any conflict)

Roles:
  closed                       D-66 lineage, permanent exclusion
  reserved_historical          v2 reporting set, SmartSpaces tier 1 (test_layout_holdout) and tier 2 (reserve): unchanged
  development_continuity       v2 tuning set: regression and continuity checks within its approved role only
  not_allocated                held, not used in M1c (with a reason)
  development_generated        new locally generated M1c scenes (development screen, expansion pool)
  reserved_generated           generator families withheld for a future confirmatory population (D-68). Never generated
                               or viewed before an approved preregistration.
Lineage keys: SDG run (= X0b leakage group), SmartSpaces layout, generated (layout family, seed).
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

from rq1.custody import closed_lineage as cl

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "research/m1c/allocation_v1.json"
GENERATOR = "rq1-m1c-parametric-v1"

# Generated lineage plan: layout families A and B for development, family C withheld whole for confirmation.
GENERATED = {
    "development_generated": {
        "E1": {"layout_families": ["A", "B"], "seeds": list(range(1001, 1013)), "expansion_seeds": list(range(1013, 1025))},
        "E2": {"layout_families": ["A", "B"], "seeds": list(range(2001, 2013)), "expansion_seeds": list(range(2013, 2025))},
    },
    "reserved_generated": {
        "E1": {"layout_families": ["C"], "seeds": list(range(9001, 9049))},
        "E2": {"layout_families": ["C"], "seeds": list(range(9101, 9149))},
    },
}


def sdg_rows() -> list[dict]:
    cams = json.loads((ROOT / "research/datasets/part3/t17_counts_sdg.json").read_text())["cameras"]
    sets = json.loads((ROOT / "research/m1b/v2_camera_sets.json").read_text())
    tuning = {c["rec_id"] for c in sets["tuning"]["cameras"]}
    reporting = {c["rec_id"] for c in sets["reporting"]["cameras"]}
    tuning_runs = {c["run"] for c in sets["tuning"]["cameras"]}
    reporting_runs = {c["run"] for c in sets["reporting"]["cameras"]}
    rows = []
    for c in cams:
        if c["run"] in cl.closed_runs():
            role, why = "closed", "D-66"
        elif c["rec_id"] in tuning:
            role, why = "development_continuity", "v2 tuning set (D-50/D-53)"
        elif c["rec_id"] in reporting:
            role, why = "reserved_historical", "v2 reporting set, held out from v2 tuning (D-65/D-66)"
        elif c["run"] in tuning_runs:
            role, why = "not_allocated", "tuning-run camera without oracle tracks"
        elif c["run"] in reporting_runs:
            role, why = "reserved_historical", "reporting-run camera without oracle tracks: follows its run"
        else:
            role, why = "not_allocated", "validation camera outside both v2 sets"
        rows.append({"source": "sdg", "rec_id": c["rec_id"], "lineage": f"sdg_run:{c['run']}", "role": role, "basis": why})
    return rows


def smartspaces_rows() -> list[dict]:
    a1 = json.loads((ROOT / "docs/preregistration/freeze_record_X0b-A1.json").read_text())
    rows = []
    for s in a1["scenes"]:
        role = "reserved_historical"
        rows.append({"source": "smartspaces", "scene": s["scene"], "cameras": s["cameras"], "lineage": f"ss_layout:{s['layout_id']}",
                     "role": role, "basis": f"X0b-A1 tier {s['tier']} {s['partition'][0]} (D-60)"})
    w000 = json.loads((ROOT / "research/datasets/part3/t17_counts_smartspaces.json").read_text())["cameras"]
    layout_000 = a1["x0b_checks"]["warehouse_000_map_sha256"]
    rows.append({"source": "smartspaces", "scene": "Warehouse_000", "cameras": len(w000), "lineage": f"ss_layout:{layout_000}",
                 "role": "not_allocated",
                 "basis": "X0b validation (M1a). Shares its layout with the tier-2 reserve scenes, so it is kept out of M1c "
                          "development to leave that reserve layout unexposed"})
    return rows


def generated_rows() -> list[dict]:
    rows = []
    for role, by_obj in GENERATED.items():
        for obj, plan in by_obj.items():
            for fam in plan["layout_families"]:
                for seed in plan["seeds"] + plan.get("expansion_seeds", []):
                    rows.append({"source": "generated", "objective": obj, "generator": GENERATOR, "layout_family": fam, "seed": seed,
                                 "lineage": f"gen_seed:{seed}", "layout_lineage": f"gen_layout:{fam}", "role": role,
                                 "expansion": seed in plan.get("expansion_seeds", [])})
    return rows


PROTECTED = {"closed", "reserved_historical", "reserved_generated"}
DEVELOPMENT = {"development_continuity", "development_generated"}


def conflicts(rows: list[dict]) -> list[dict]:
    """Lineage keys that are both used for development and protected, or protected under two different roles.
    A not_allocated row beside either is not a conflict (no use), so Warehouse_000 next to the tier-2 reserve layout and
    oracle-less cameras of a tuning run pass. Generated rows are checked on both their seed and their layout family."""
    by_key = defaultdict(set)
    for r in rows:
        by_key[r["lineage"]].add(r["role"])
        if "layout_lineage" in r:
            by_key[r["layout_lineage"]].add(r["role"])
    out = []
    for key, roles in sorted(by_key.items()):
        protected = roles & PROTECTED
        if (protected and roles & DEVELOPMENT) or len(protected) > 1:
            out.append({"lineage": key, "roles": sorted(roles)})
    return out


def allocation() -> dict:
    rows = sdg_rows() + smartspaces_rows() + generated_rows()
    summary = defaultdict(lambda: defaultdict(int))
    for r in rows:
        summary[r["source"]][r["role"]] += r.get("cameras", 1) if r["source"] == "smartspaces" else 1
    bad = conflicts(rows)
    dev_lineages = {r["lineage"] for r in rows if r["role"].startswith("development")}
    return {"version": "allocation-v1", "author": "Claude Code (D-67 D9)", "status": "proposal in force for development; "
            "reservations unchanged; any reassignment needs Owner approval",
            "generator": GENERATOR, "generated_plan": GENERATED,
            "summary": {k: dict(v) for k, v in summary.items()},
            "eligible_development_lineages": len(dev_lineages),
            "cross_role_conflicts": bad, "rows": rows}


if __name__ == "__main__":
    res = allocation()
    OUT.write_text(json.dumps(res, indent=1, sort_keys=True))
    print(json.dumps({k: res[k] for k in ("summary", "eligible_development_lineages", "cross_role_conflicts")}, indent=1))
    sys.exit(1 if res["cross_role_conflicts"] else 0)
