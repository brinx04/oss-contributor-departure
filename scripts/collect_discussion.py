"""Collect review and comment dates for a trial, through the GitHub API.

Only (person number, day) pairs are saved, for people who also have commits. Logins are used in
memory to match people to their commit numbers and are never written down.
"""

import collections
import sys
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from github import fetch, get

from contributor_departure.history import load_projects, number_commits, read_commits, repo_path

TRIAL = ["electron/electron", "tensorflow/models", "fish-shell/fish-shell", "google/guava"]
CACHE = Path("cache")
AT_ONCE = 6  # requests in flight per project
KEEP_SPARE = 400  # requests left unused, so other work on this account still runs
REVIEWS = """query($owner: String!, $name: String!, $after: String) {
  repository(owner: $owner, name: $name) {
    pullRequests(first: 100, after: $after, orderBy: {field: CREATED_AT, direction: ASC}) {
      pageInfo { hasNextPage endCursor }
      nodes { reviews(first: 30) { nodes { author { login } submittedAt } } }
    }
  }
}"""


def wait_for_quota(resource: str) -> None:
    """Pause until the hourly limit resets when few requests are left. Checking is free."""
    quota = get("rate_limit")["resources"][resource]
    if quota["remaining"] < KEEP_SPARE:
        time.sleep(max(quota["reset"] - time.time(), 0) + 5)


def pages(path: str, last: int = 10**6) -> Iterator[list]:
    """Pages of 100 in order, fetched a few at a time, ending with the first short page."""
    with ThreadPoolExecutor(max_workers=AT_ONCE) as pool:
        for first in range(1, last + 1, AT_ONCE):
            if first % (AT_ONCE * 10) == 1:
                wait_for_quota("core")
            numbers = range(first, min(first + AT_ONCE, last + 1))
            for batch in pool.map(lambda n: get(f"{path}&per_page=100&page={n}"), numbers):
                yield batch
                if len(batch) < 100:
                    return


def match_people(name: str, commit: str) -> dict[str, int]:
    """GitHub login to person number, from the login GitHub shows on each person's commits."""
    commits = read_commits(repo_path(CACHE, name), commit)
    person = {sha: p for sha, p, _ in number_commits(commits, commit)}
    votes = collections.defaultdict(collections.Counter)
    for batch in pages(f"repos/{name}/commits?sha={commit}"):
        for item in batch:
            if item["author"] and item["sha"] in person:
                votes[item["author"].get("login")][person[item["sha"]]] += 1
    return {login: count.most_common(1)[0][0] for login, count in votes.items() if login}


def comments(name: str, kind: str) -> Iterator[tuple[str, str]]:
    """Every comment, oldest update first. The API stops at page 300, so restart from a date."""
    since, seen = "2008-01-01T00:00:00Z", set()
    while True:
        path = f"repos/{name}/{kind}/comments?sort=updated&direction=asc&since={since}"
        for batch in pages(path, last=300):
            for item in batch:
                if item["id"] not in seen:
                    seen.add(item["id"])
                    if item["user"]:
                        yield item["user"]["login"], item["created_at"]
        if len(batch) < 100:
            return
        since = batch[-1]["updated_at"]


def reviews(name: str) -> Iterator[tuple[str, str]]:
    owner, short = name.split("/")
    after, requests = None, 0
    while True:
        if requests % 50 == 0:
            wait_for_quota("graphql")
        requests += 1
        variables = {"owner": owner, "name": short, "after": after}
        page = fetch("graphql", {"query": REVIEWS, "variables": variables})[0]["data"]
        page = page["repository"]["pullRequests"]
        for pull in page["nodes"]:
            for review in pull["reviews"]["nodes"]:
                if review["author"] and review["submittedAt"]:
                    yield review["author"]["login"], review["submittedAt"]
        if not page["pageInfo"]["hasNextPage"]:
            return
        after = page["pageInfo"]["endCursor"]


def collect(project: dict) -> str:
    name = project["name"]
    folder = CACHE / "discussion"
    folder.mkdir(parents=True, exist_ok=True)
    sources = {
        "reviews": lambda: reviews(name),
        "review_comments": lambda: comments(name, "pulls"),
        "issue_comments": lambda: comments(name, "issues"),
    }
    targets = {kind: folder / f"{name.replace('/', '__')}.{kind}.npz" for kind in sources}
    if all(t.exists() for t in targets.values()):
        return f"{name}: already collected"
    numbers = match_people(name, project["commit"])
    summary = [f"{name}: {len(numbers)} people matched"]
    for kind, source in sources.items():
        if targets[kind].exists():
            continue
        pairs = [(numbers[login], date) for login, date in source() if login in numbers]
        person = np.array([p for p, _ in pairs], dtype=np.int32)
        dates = pd.to_datetime([d for _, d in pairs], utc=True).as_unit("s")
        np.savez_compressed(targets[kind], person=person, day=dates.asi8 / 86_400)
        summary.append(f"{len(pairs)} {kind}")
        print(f"{name} {kind}: {len(pairs)}", flush=True)
    return ", ".join(summary)


def main() -> None:
    projects, _ = load_projects(Path("projects.json"), "development")
    if "--all" not in sys.argv:
        projects = [p for p in projects if p["name"] in TRIAL]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for line in pool.map(collect, projects):
            print(line, flush=True)


if __name__ == "__main__":
    main()
