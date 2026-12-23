"""Provenance of results/: file names, recorded commits and the index agree (D-018).

Result files are named after the commit that produced them. Those commits belong
to the development repository, not to this repository's history (D-034), so these
tests check what can be checked here: the commit recorded inside each file is the
one in its name, and docs/RESULTS.md lists every one of them.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
# <name>_<sha>[-dirty][_<option>...].csv|json; options: seed2, quick, 20ns, io30, hold0p25 ...
SHA = re.compile(r"_([0-9a-f]{7})(?:-dirty)?(?:_[a-z0-9]+)*\.(?:csv|json)$")


def _result_shas() -> dict[str, list[str]]:
    shas: dict[str, list[str]] = {}
    for f in sorted((REPO / "results").rglob("*")):
        m = SHA.search(f.name) or re.match(r"([0-9a-f]{7})\.csv$", f.name)
        if m:
            shas.setdefault(m.group(1), []).append(str(f.relative_to(REPO)))
    return shas


def test_results_are_named_after_commits() -> None:
    assert _result_shas(), "no result files found"


def test_recorded_commit_matches_file_name() -> None:
    """A result file that records its producing commit records the one in its name."""
    checked = 0
    for sha, files in _result_shas().items():
        for name in files:
            path = REPO / name
            if path.suffix == ".json":
                recorded = {json.loads(path.read_text()).get("git_commit")}
            else:
                with path.open() as f:
                    recorded = {row.get("git_commit") for row in csv.DictReader(f)}
            assert recorded == {sha}, f"{name}: records {recorded}"
            checked += 1
    assert checked > 0


def test_index_lists_every_commit() -> None:
    index = (REPO / "docs" / "RESULTS.md").read_text()
    missing = [s for s in _result_shas() if s not in index]
    assert not missing, f"docs/RESULTS.md does not mention {missing}"


@pytest.mark.parametrize(("name", "sha"), [
    ("sa_core_S8_c64045a_seed2.json", "c64045a"),
    ("latency_d4aedec.csv", "d4aedec"),
    ("sa_array_S8_f1981ab_20ns.json", "f1981ab"),
    ("sa_array_S8_cc4aee5_15ns_hold0p25.json", "cc4aee5"),
    ("sa_array_S8_0d8ca14_15ns_io30.json", "0d8ca14"),
])  # fmt: skip
def test_name_pattern(name: str, sha: str) -> None:
    """M12: ASIC result names carry run options after the commit."""
    m = SHA.search(name)
    assert m and m.group(1) == sha
