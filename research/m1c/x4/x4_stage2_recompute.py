"""Independent reconstruction of X4 Stage 2 metrics from the frame-keyed CSV (X4-03).

  python3 research/m1c/x4/x4_stage2_recompute.py research/m1c/x4/stage2/<population>
    -> prints the comparison; exit status 1 on any mismatch

Standard library only, and none of the evaluator's code: it reads `x4_stage2_frames.csv.gz`, checks its SHA-256 against
the results file, recomputes per (source, method, view, quantity) the eligible count, the available count, RMSE, median
and 95th-percentile absolute error (linear interpolation between order statistics), mean absolute error and signed bias,
and the intersection-support RMSE of every reported method pair, and compares each with `x4_stage2_results.json`.
Bootstrap intervals are not recomputed here (they depend on the evaluator's random stream); the per-clip paired values
they resample are checked.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import math
import sys
from pathlib import Path

QUANTITIES = ("person_pos", "forklift_pos", "clearance", "person_speed", "forklift_speed")


def _f(v):
    return None if v == "" else float(v)


def _err(r, q):
    if q.endswith("_pos"):
        return _f(r[f"{q}_err_m"])
    if q == "clearance":
        return _f(r["clearance_err_m"])
    return _f(r[f"{q}_err_mps"])


def _elig(r, q):
    if q == "clearance":
        return r["person_eligible"] == "1" and r["forklift_eligible"] == "1"
    return r[f"{q.split('_')[0]}_eligible"] == "1"


def _pct(vals, p):
    s = sorted(vals)
    h = (len(s) - 1) * p / 100
    lo = math.floor(h)
    return s[lo] if lo + 1 >= len(s) else s[lo] + (h - lo) * (s[lo + 1] - s[lo])


def stats(vals, eligible, signed):
    out = {"eligible": eligible, "n": len(vals)}
    if vals:
        a = [abs(v) for v in vals]
        out.update(rmse=math.sqrt(sum(v * v for v in vals) / len(vals)), median_abs=_pct(a, 50), p95_abs=_pct(a, 95), mae=sum(a) / len(a),
                   bias=(sum(vals) / len(vals)) if signed else None)
    return out


def recompute(rows):
    cells, by = {}, {}
    for r in rows:
        by.setdefault((r["source"], r["method"], r["view"]), []).append(r)
    for (s, m, v), rs in by.items():
        for q in QUANTITIES:
            el = [r for r in rs if _elig(r, q)]
            if not el:
                continue
            cells[f"{s}|{m}|{v}|{q}"] = stats([e for e in (_err(r, q) for r in el) if e is not None], len(el), not q.endswith("_pos"))
    return cells


def recompute_paired(rows, a, b):
    idx = {(r["clip"], r["source"], r["method"], r["view"], r["frame"]): r for r in rows}
    out = {}
    for (clip, s, m, v, k), ra in idx.items():
        if m != a:
            continue
        rb = idx.get((clip, s, b, v, k))
        if rb is None:
            continue
        for q in QUANTITIES:
            if not _elig(ra, q):
                continue
            ea, eb = _err(ra, q), _err(rb, q)
            cell = out.setdefault(f"{s}|{v}|{q}", {})
            if ea is not None and eb is not None:
                cell.setdefault(clip, []).append((ea, eb))
    res = {}
    for key, groups in out.items():
        flat = [p for g in groups.values() for p in g]
        if not flat:  # zero common support: n = 0, RMSE unavailable
            res[key] = {"n": 0, "rmse_a": None, "rmse_b": None, "per_clip": {}}
            continue
        ra_ = math.sqrt(sum(p[0] ** 2 for p in flat) / len(flat))
        rb_ = math.sqrt(sum(p[1] ** 2 for p in flat) / len(flat))
        res[key] = {"n": len(flat), "rmse_a": ra_, "rmse_b": rb_,
                    "per_clip": {c: {"n": len(g), "rmse_a": math.sqrt(sum(p[0] ** 2 for p in g) / len(g)),
                                     "rmse_b": math.sqrt(sum(p[1] ** 2 for p in g) / len(g))} for c, g in groups.items()}}
    return res


def close(a, b, tol=1e-9):
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def main(folder: Path) -> int:
    res = json.loads((folder / "x4_stage2_results.json").read_text())
    raw = gzip.decompress((folder / res["frames_csv"]["file"]).read_bytes())
    problems = []
    if hashlib.sha256(raw).hexdigest() != res["frames_csv"]["sha256_uncompressed"]:
        problems.append("frames CSV SHA-256 differs from the results record")
    rows = list(csv.DictReader(io.StringIO(raw.decode())))
    if len(rows) != res["frames_csv"]["rows"]:
        problems.append(f"row count {len(rows)} != {res['frames_csv']['rows']}")
    mine, checked = recompute(rows), 0
    for key, cell in res["metrics"].items():
        c = mine.get(key)
        if c is None:
            problems.append(f"{key}: no rows")
            continue
        for f in ("eligible", "n", "rmse", "median_abs", "p95_abs", "mae", "bias"):
            checked += 1
            if not close(c.get(f), cell.get(f)):
                problems.append(f"{key} {f}: recomputed {c.get(f)} vs reported {cell.get(f)}")
    if set(mine) != set(res["metrics"]):
        problems.append(f"cell sets differ: {sorted(set(mine) ^ set(res['metrics']))[:5]}")
    for pair, cells in res["paired"].items():
        a, b = pair.split(" vs ")
        mp = recompute_paired(rows, a, b)
        if set(mp) != set(cells):
            problems.append(f"{pair}: paired cell sets differ")
        for key, cell in cells.items():
            c = mp.get(key, {})
            for f in ("n", "rmse_a", "rmse_b"):
                checked += 1
                if not close(c.get(f), cell.get(f)):
                    problems.append(f"{pair} {key} {f}: recomputed {c.get(f)} vs reported {cell.get(f)}")
            for clip, pc in cell["per_clip"].items():
                for f in ("n", "rmse_a", "rmse_b"):
                    checked += 1
                    if not close(c.get("per_clip", {}).get(clip, {}).get(f), pc.get(f)):
                        problems.append(f"{pair} {key} {clip} {f} differs")
    print(json.dumps({"rows": len(rows), "values_checked": checked, "mismatches": len(problems), "first": problems[:10]}, indent=1))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
