"""CR-043 / AR-76: the D-66 closed SDG lineage is denied from names and registry records before any file is opened.

Synthetic test doubles only: every file created here is a temporary stand-in whose *name* carries a closed run ID. No
sealed file is read. Expected counts come from the committed registry records: 48 closed runs (freeze_record.json),
10 cameras per run = 480 recordings, of which the 471 v2 test cameras are a subset (9 cameras had no oracle tracks).
"""
import builtins
import json
import sys
from pathlib import Path

import pytest

from rq1.custody import closed_lineage as cl
from rq1.schema.errors import ContractError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/colab"))
sys.path.insert(0, str(ROOT / "research/datasets/part3"))
sys.path.insert(0, str(ROOT / "research/preregistration"))
# v02-review-ui port (D-71.4): this branch predates the Colab package and the v2 freeze record, so the checks that
# need them skip here; every script guard present on this branch is still tested.
try:
    from rq1_colab import access  # noqa: E402
except ImportError:
    access = None
_V2 = ROOT / "docs/preregistration/freeze_record_v2.json"

FREEZE = json.loads((ROOT / "docs/preregistration/freeze_record.json").read_text())["split"]
V2 = json.loads(_V2.read_text())["references"] if _V2.exists() else None
needs_colab = pytest.mark.skipif(access is None, reason="Colab package not on this branch")
needs_v2 = pytest.mark.skipif(V2 is None, reason="v2 freeze record not on this branch")
CLOSED_RUN = sorted(FREEZE["sdg_test_runs"])[0]
OPEN_RUN = sorted(FREEZE["sdg_validation_runs"])[0]
HASH = "a" * 20


def name(run, view="ceiling_00", kind="object_detection.jsonl"):
    return f"{HASH}_{run}.{view}.{kind}"


def test_registry_counts_and_disjointness():
    assert len(cl.closed_runs()) == 48
    assert len(cl.closed_recordings()) == 480
    assert not cl.closed_runs() & set(FREEZE["sdg_validation_runs"])
    if V2 is None:
        return
    v2_test = {r["rec_id"] for r in V2["test"]["per_camera"]}
    assert len(v2_test) == 471 and v2_test < cl.closed_recordings()
    assert not cl.closed_runs() & set(FREEZE["sdg_validation_runs"])
    for allowed in ("tuning", "reporting"):
        assert not {r["rec_id"] for r in V2[allowed]["per_camera"]} & cl.closed_recordings()


@needs_colab
def test_packaged_colab_lineage_equals_registry():
    packaged = json.loads((ROOT / "research/colab/rq1_colab/closed_sdg_lineage.json").read_text())
    assert set(packaged["runs"]) == cl.closed_runs()
    assert set(packaged["recordings"]) == cl.closed_recordings()


@needs_colab
@needs_v2
def test_the_nine_cameras_outside_v2_are_denied_everywhere():
    import t17_oracle
    nine = sorted(cl.closed_recordings() - {r["rec_id"] for r in V2["test"]["per_camera"]})
    assert len(nine) == 9
    for rec in nine:
        with pytest.raises(ValueError):
            access.refuse_camera({"rec_id": rec})
        with pytest.raises(ContractError):
            t17_oracle.refuse_closed({"rec_id": rec})
        with pytest.raises(ContractError):
            cl.refuse_entry({"rec_id": rec})


def test_names_paths_and_aliases(tmp_path):
    closed = tmp_path / name(CLOSED_RUN, kind="rgb.mp4")
    closed.write_bytes(b"synthetic double")
    alias = tmp_path / name(OPEN_RUN, kind="rgb.mp4")
    alias.symlink_to(closed)  # an allowed-looking name that resolves into the closed lineage
    plain = tmp_path / "innocuous.mp4"
    plain.symlink_to(closed)
    allowed = tmp_path / name(OPEN_RUN, view="eye_01", kind="rgb.mp4")
    allowed.write_bytes(b"synthetic double")
    for p in (closed, alias, plain):
        assert cl.is_closed_path(p)
        with pytest.raises(ContractError):
            cl.refuse_path(p)
        if access is not None:
            with pytest.raises(ValueError):
                access.refuse_path(p)
            with pytest.raises(ValueError):
                access.refuse_camera({"rec_id": "rec_unknown", "uri": p.name}, tmp_path)
    assert not cl.is_closed_path(allowed)
    if access is not None:
        access.refuse_path(allowed)
    assert cl.admitted([str(closed), str(alias), str(allowed)]) == ([str(allowed)], 2)
    assert cl.run_of_name("Warehouse_000.mp4") is None  # non-SDG names are outside this rule


@pytest.fixture
def no_closed_open(monkeypatch):
    """Replace open() so that any attempt to open a closed-lineage path fails the test."""
    opened, real = [], builtins.open

    def guarded(file, *args, **kwargs):
        if isinstance(file, (str, Path)) and cl.is_closed_path(file):
            raise AssertionError(f"closed-lineage file opened: {file}")
        opened.append(str(file))
        return real(file, *args, **kwargs)
    monkeypatch.setattr(builtins, "open", guarded)
    return opened


def members_with_only_closed(tmp_path) -> Path:
    shard = tmp_path / "members" / "nearmiss-artifacts-99999.tar"
    shard.mkdir(parents=True)
    (shard / name(CLOSED_RUN)).write_text("not parseable: a synthetic double\n")
    return tmp_path / "members"


@pytest.mark.parametrize("module", ["yaw_rate_distribution", "yaw_motion_check", "box_convention_evidence"])
def test_member_globs_skip_closed_files_before_open(module, tmp_path, monkeypatch, no_closed_open):
    import importlib
    mod = importlib.import_module(module)
    members = members_with_only_closed(tmp_path)
    missing = tmp_path / "no_smartspaces_truth.json"
    monkeypatch.setattr(sys, "argv", [module, str(tmp_path / "out.json"), str(members), str(missing)])
    with pytest.raises(FileNotFoundError):  # reaches the later SmartSpaces input: the SDG loop opened nothing
        mod.main()
    assert not any("members" in p for p in no_closed_open)


def test_validation_truth_tables_skip_closed_files(tmp_path, no_closed_open):
    import validation_truth_tables as vt
    members = members_with_only_closed(tmp_path)
    vt.sdg_paths(str(members), None)
    assert not any("members" in p for p in no_closed_open)


def test_rv2_scripts_refuse_closed_recordings_before_decode(tmp_path, monkeypatch, no_closed_open):
    import rv2_check
    rec = tmp_path / name(CLOSED_RUN, kind="rgb.mp4")
    rec.write_bytes(b"synthetic double")
    monkeypatch.setattr(rv2_check, "one", lambda rel: pytest.fail("decoded a closed recording"))
    monkeypatch.setattr(sys, "argv", ["rv2_check", "rv2", str(tmp_path), str(tmp_path / "o.json"), str(rec)])
    with pytest.raises(ContractError):
        rv2_check.main()


def test_fetch_members_refuses_a_plan_with_a_closed_member(tmp_path):
    import subprocess
    plan = {"source": "synthetic/none", "revision": "0", "shards": [
        {"shard": "nearmiss-artifacts-99999.tar", "members": [{"name": name(CLOSED_RUN), "size": 1, "data_offset": 0}]}]}
    (tmp_path / "plan.json").write_text(json.dumps(plan))
    proc = subprocess.run([sys.executable, "-I", str(ROOT / "research/datasets/part3/fetch_members.py"), str(tmp_path / "plan.json"),
                           str(tmp_path / "dest"), str(tmp_path / "log.json")], capture_output=True, text=True, timeout=60)
    assert proc.returncode != 0 and "D-66" in proc.stderr
    assert not (tmp_path / "dest").exists() and not (tmp_path / "log.json").exists()


def test_t17_resolves_annotation_path_against_input_root(tmp_path):
    import t17_oracle
    entries = tmp_path / "entries"
    entries.mkdir()
    closed = entries / name(CLOSED_RUN, kind="camera_params.jsonl")
    closed.write_text("synthetic")
    prefix = name(OPEN_RUN).split(".")[:2]
    prefix = ".".join(prefix)
    (entries / f"{prefix}.camera_params.jsonl").symlink_to(closed)
    ann = t17_oracle.Annotations(tmp_path)
    with pytest.raises(ContractError, match="D-66"):
        ann.lines({"annotation": {"dir": "entries"}, "prefix": prefix}, "camera_params.jsonl")


def test_mixed_tar_alias_is_denied_before_open(tmp_path):
    import sdg_truth_check
    archive = tmp_path / cl.MIXED_ARCHIVE
    archive.write_bytes(b"synthetic, never opened")
    alias = tmp_path / "different.tar"
    alias.symlink_to(archive)
    members = tmp_path / "members"
    members.mkdir()
    with pytest.raises(ContractError, match="D-66"):
        list(sdg_truth_check.sources(members, [str(alias)]))
