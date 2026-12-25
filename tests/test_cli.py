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
        name, role = f"made-up/p{seed}", "holdout" if seed % 2 else "development"
        projects.append({"name": name, "commit": "0" * 40, "role": role})
        events = random_events(seed, people=80, days=3900)
        target = events_path(tmp_path / "cache", name)
        target.parent.mkdir(parents=True, exist_ok=True)
        np.savez(target, person=events.person, day=events.day + day_number("2016-03-01"))
    config = {"observation_end": "2026-12-01T00:00:00Z", "projects": projects}
    (tmp_path / "projects.json").write_text(json.dumps(config))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("contributor_departure.evaluation.SAMPLES", 25)

    def run(command):
        monkeypatch.setattr(sys, "argv", ["departure", command])
        main()
        name = {"validate": "validation"}.get(command, command)
        return json.loads((tmp_path / "results" / f"{name}.json").read_text())

    return run


def test_validate_then_final_runs_once(workspace, capsys):
    assert workspace("validate")["projects"] == 3
    report = workspace("final")
    for part in ("unseen_projects", "same_projects"):
        assert report[part]["projects"] == 3
        assert report[part]["calibration"] and report[part]["groups"] and report[part]["warning"]
    with pytest.raises(SystemExit, match="meant to run once"):
        workspace("final")


def test_results_never_name_a_person(workspace, capsys):
    text = json.dumps(workspace("final"))
    assert "#" not in text and "made-up/" not in text
