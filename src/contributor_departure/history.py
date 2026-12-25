"""Turn a project's git history into anonymous (person number, landing day) events."""

import json
import os
import re
import shutil
import stat
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

SECONDS_PER_DAY = 86_400
GITHUB = "https://github.com/"
ATTEMPTS = 4
AUTOMATED = re.compile(
    r"\[bot\]|(^|[^a-z])bot([^a-z]|$)|[a-z]bot@|-bot|_bot|dependabot|renovate|greenkeeper|github-actions"
    r"|copybara|web-flow|copilot|cursoragent|devin-ai|noreply@anthropic\.com"
    r"|\bautomation\b|\bbuild service\b|^[a-z]+-(release|build)$|(?-i:[a-z]Bot\b)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Commit:
    sha: str
    parents: tuple[str, ...]
    committed: int
    email: str
    name: str


@dataclass(frozen=True)
class Events:
    """One row per commit, sorted by landing day. People are numbered by first appearance."""

    person: np.ndarray
    day: np.ndarray

    def before(self, day: float) -> "Events":
        keep = self.day < day
        return Events(self.person[keep], self.day[keep])


def load_projects(path: Path, role: str) -> tuple[list[dict], str]:
    config = json.loads(path.read_text(encoding="utf-8"))
    return [p for p in config["projects"] if p["role"] == role], config["observation_end"]


def run_git(*args: str) -> bytes:
    """Run git, retrying because even reading a partial clone can need the network."""
    for attempt in range(ATTEMPTS):
        result = subprocess.run(["git", *args], capture_output=True)
        if result.returncode == 0:
            return result.stdout
        time.sleep(5 * attempt)
    problem = " ".join(result.stderr.decode(errors="replace").split())[-300:]
    raise SystemExit(
        f"git {args[0]} failed: {problem}. Finished work is kept, run the command again"
    )


def remove_folder(path: Path) -> None:
    """Delete a folder of our own making. Git marks files read-only, which Windows refuses."""

    def make_writable(action, name, _):
        os.chmod(name, stat.S_IWRITE)
        action(name)

    shutil.rmtree(path, onexc=make_writable)


def clone(name: str, commit: str, target: Path) -> None:
    """Clone commits only, without file contents, and check that the fixed commit is present."""
    if not target.exists():
        partial = target.with_suffix(".partial")
        if partial.exists():
            remove_folder(partial)
        options = ["-q", "--bare", "--single-branch", "--filter=tree:0"]
        run_git("clone", *options, GITHUB + name, str(partial))
        partial.rename(target)
    run_git("-C", str(target), "cat-file", "-e", commit)


def read_commits(repo: Path, commit: str) -> list[Commit]:
    """Read the history of `commit`. %aE and %aN apply the project's own .mailmap."""
    fields = "%H%x1f%P%x1f%ct%x1f%aE%x1f%aN%x1e"
    output = run_git("-C", str(repo), "log", commit, f"--format={fields}")
    commits = []
    for record in output.decode("utf-8", errors="replace").split("\x1e"):
        if record.strip():
            sha, parents, committed, email, name = record.strip("\n").split("\x1f")
            commits.append(Commit(sha, tuple(parents.split()), int(committed), email, name))
    return commits


def landing_times(commits: list[Commit], head: str) -> dict[str, int]:
    """When each commit reached the main branch.

    A commit on a feature branch keeps its own date when it is merged, sometimes months later.
    Using that date would let a feature see work that was not in the project at the time.
    """
    by_sha = {c.sha: c for c in commits}
    mainline, sha = [], head
    while sha in by_sha:
        mainline.append(by_sha[sha])
        sha = by_sha[sha].parents[0] if by_sha[sha].parents else ""
    landed: dict[str, int] = {}
    for merge in reversed(mainline):
        waiting = [merge.sha]
        while waiting:
            sha = waiting.pop()
            if sha in by_sha and sha not in landed:
                landed[sha] = max(merge.committed, by_sha[sha].committed)
                waiting.extend(by_sha[sha].parents)
    return landed


def identify_people(commits: list[Commit]) -> list[int]:
    """Give each commit a person number, joining identities that share an email or a full name."""
    parent: dict[str, str] = {}

    def find(key: str) -> str:
        parent.setdefault(key, key)
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    keys = []
    for commit in commits:
        email = "email:" + commit.email.strip().lower()
        name = " ".join(commit.name.lower().split())
        if " " in name:  # single words such as "alex" are too common to join on
            parent[find("name:" + name)] = find(email)
        keys.append(email)
    numbers: dict[str, int] = {}
    return [numbers.setdefault(find(key), len(numbers)) for key in keys]


def number_commits(commits: list[Commit], head: str) -> list[tuple[str, int, float]]:
    """(sha, person number, landing day) for every commit by a person, in landing order."""
    landed = landing_times(commits, head)
    human = [c for c in commits if not AUTOMATED.search(c.email) and not AUTOMATED.search(c.name)]
    human.sort(key=lambda c: (landed[c.sha], c.sha))
    people = identify_people(human)
    return [
        (c.sha, person, landed[c.sha] / SECONDS_PER_DAY)
        for c, person in zip(human, people, strict=True)
    ]


def extract_events(commits: list[Commit], head: str, observation_end: float) -> Events:
    numbered = number_commits(commits, head)
    person = np.array([person for _, person, _ in numbered], dtype=np.int32)
    day = np.array([day for _, _, day in numbered], dtype=float)
    return Events(person, day).before(observation_end)


def repo_path(cache: Path, name: str) -> Path:
    return cache / "git" / (name.replace("/", "__") + ".git")


def events_path(cache: Path, name: str) -> Path:
    return cache / "events" / (name.replace("/", "__") + ".npz")


def collect(project: dict, observation_end: float, cache: Path) -> str:
    """Download one project and save its anonymous events. Names and emails stay in the clone."""
    repo = repo_path(cache, project["name"])
    repo.parent.mkdir(parents=True, exist_ok=True)
    clone(project["name"], project["commit"], repo)
    commits = read_commits(repo, project["commit"])
    events = extract_events(commits, project["commit"], observation_end)
    target = events_path(cache, project["name"])
    target.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(target, person=events.person, day=events.day)
    people = len(np.unique(events.person))
    return f"{project['name']}: {len(commits)} commits, {len(events.day)} by {people} people"


def load_events(cache: Path, name: str) -> Events:
    with np.load(events_path(cache, name)) as data:
        return Events(data["person"], data["day"])
