"""P0 shared constants and the staged-input guard (no model imports, so the main suite can test them)."""
from __future__ import annotations

from pathlib import Path

# rq1.perception.s2.THRESHOLDS (D-45 item 0). rq1.perception.s2 needs rfc8785, which .venv-det lacks;
# tests/measure/test_p0.py pins equality.
S2_THRESHOLDS = {"person": 0.20, "forklift": 0.05}
PRIVILEGED = ("reference", "sim")


def guard(p) -> Path:
    """Refuse any path (as given or resolved) with a simulator-derived component."""
    p = Path(p)
    for part in list(p.absolute().parts) + list(p.resolve().parts):
        if part in PRIVILEGED:
            raise PermissionError(f"P0 inference may not read simulator-derived material: {p}")
    return p
