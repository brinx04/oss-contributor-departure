"""The full run on made-up projects, so the one-off final evaluation is rehearsed first."""

import json
import sys

import numpy as np
import pytest
from test_snapshots import random_events

from contributor_departure.cli import day_number, main
from contributor_departure.history import events_path


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    projects = []
    for seed in range(6):
        name, role = f"made-up/p{seed}", "test" if seed % 2 else "development"
        projects.append({"name": name, "commit": "0" * 40, "role": role})
        data = random_events(seed, people=60, days=3900)
        target = events_path(tmp_path / "cache", name)
        target.parent.mkdir(parents=True, exist_ok=True)
        np.savez(target, person=data.person, day=data.day + day_number("2016-03-01"))
    config = {"observation_end": "2026-12-01T00:00:00Z", "projects": projects}
    (tmp_path / "projects.json").write_text(json.dumps(config))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("contributor_departure.evaluation.SAMPLES", 25)

    def run(command):
        monkeypatch.setattr(sys, "argv", ["departure", command])
        main()
        name = {"develop": "development"}.get(command, command)
        return json.loads((tmp_path / "results" / f"{name}.json").read_text())

    return run


def test_develop_then_final_runs_once_and_names_nobody(workspace):
    assert workspace("develop")["periods"]
    report = workspace("final")
    assert report["last_snapshot"] == "2025-12-01"
    assert report["first_snapshot"] >= "2024-07-01"
    for part in ("90", "180", "365", "regular"):
        assert report[part]["projects"] == 3
    for part in ("alerts", "calibration", "risk_by_activity", "groups", "explanations"):
        assert report[part], part
    text = json.dumps(report)
    assert "made-up/" not in text and '"person"' not in text
    with pytest.raises(SystemExit, match="meant to run once"):
        workspace("final")
