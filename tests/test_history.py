import os
import subprocess

import numpy as np
import pytest

from contributor_departure.history import (
    AUTOMATED,
    Commit,
    extract_events,
    identify_people,
    landing_times,
    read_commits,
)

DAY = 86_400


@pytest.fixture
def repo(tmp_path):
    """A real repository: Bo writes on a branch on day 2, and Ana merges it on day 50."""

    def git(*args, day=0, name="Ana Li", email="ana@x.org"):
        stamp = f"@{day * DAY} +0000"
        env = os.environ | {
            "GIT_AUTHOR_NAME": name,
            "GIT_AUTHOR_EMAIL": email,
            "GIT_COMMITTER_NAME": name,
            "GIT_COMMITTER_EMAIL": email,
            "GIT_AUTHOR_DATE": stamp,
            "GIT_COMMITTER_DATE": stamp,
        }
        command = ["git", "-C", str(tmp_path), *args]
        return subprocess.run(command, env=env, check=True, capture_output=True, text=True).stdout

    git("init", "-q", "-b", "main")
    git("commit", "-q", "--allow-empty", "-m", "one", day=1)
    git("switch", "-q", "-c", "topic")
    git("commit", "-q", "--allow-empty", "-m", "two", day=2, name="Bo Ek", email="bo@x.org")
    git("switch", "-q", "main")
    git("commit", "-q", "--allow-empty", "-m", "three", day=3)
    git("merge", "-q", "--no-ff", "topic", "-m", "merge", day=50)
    git("commit", "-q", "--allow-empty", "-m", "deps", day=51, name="dependabot[bot]", email="d@x")
    return tmp_path, git("rev-parse", "HEAD").strip()


def test_branch_commits_are_dated_by_when_they_were_merged(repo):
    path, head = repo
    events = extract_events(read_commits(path, head), head, observation_end=1000)
    assert events.day.tolist() == [1, 3, 50, 50]
    assert np.bincount(events.person).tolist() == [3, 1]


def test_commits_after_the_observation_end_are_dropped(repo):
    path, head = repo
    assert extract_events(read_commits(path, head), head, observation_end=50).day.tolist() == [1, 3]


def test_a_commit_never_lands_before_it_was_made():
    commits = [Commit("b", ("a",), 5, "", ""), Commit("a", (), 9, "", "")]
    assert landing_times(commits, "b") == {"a": 9, "b": 5}


def test_people_are_joined_by_email_or_full_name_only():
    def person(name, email):
        return Commit("", (), 0, email, name)

    commits = [
        person("Ana Li", "ana@work.org"),
        person("ana  li", "ana@home.org"),
        person("Ana", "ANA@home.org"),
        person("alex", "a1@x.org"),
        person("alex", "a2@x.org"),
    ]
    assert identify_people(commits) == [0, 0, 0, 1, 2]


@pytest.mark.parametrize(
    "name",
    [
        "renovate[bot]",
        "nodejs-github-bot",
        "Copilot",
        "React Bot",
        "Syncthing Release Automation",
        "Build Service",
        "ClangFormatLinterBot",
        "components-release",
    ],
)
def test_automation_is_recognised(name):
    assert AUTOMATED.search(name)


@pytest.mark.parametrize("name", ["Abbott Lee", "Talbot Ray", "Bothwell", "ana@botany.org"])
def test_people_are_not_mistaken_for_automation(name):
    assert not AUTOMATED.search(name)
