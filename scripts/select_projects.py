"""Apply docs/decisions/002-project-selection.md and add test projects to projects.json.

Needs a logged-in `gh`. It has been run, so running it again would add six more per language.
The version that made the first selection is at the 90-day-version tag.
"""

import json
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

from github import count, get

LANGUAGES = ["Python", "JavaScript", "TypeScript", "Java", "Go", "Rust", "C++", "PHP"]
SEEN = {
    "django/django",
    "scikit-learn/scikit-learn",
    "home-assistant/core",
    "rust-lang/cargo",
}
PER_LANGUAGE = 6
PAGES = 5  # of 100 search results
COMMITS = range(5_000, 80_001)
MIN_TAGS = 30
OBSERVATION_END = "2026-12-01T00:00:00Z"


def candidates(language: str) -> Iterator[dict]:
    query = f"language:{language} stars:>5000 created:<2018-01-01 fork:false"
    for page in range(1, PAGES + 1):
        paging = f"&sort=stars&per_page=100&page={page}"
        found = get(f"search/repositories?q={quote(query)}{paging}")["items"]
        yield from found
        if len(found) < 100:
            return


def select(language: str, used: set[str]) -> list[dict]:
    kept = []
    for repo in candidates(language):
        name, branch = repo["full_name"], repo["default_branch"]
        if name in used or count(f"repos/{name}/tags") < MIN_TAGS:
            continue
        if count(f"repos/{name}/commits?sha={quote(branch)}") not in COMMITS:
            continue
        until = f"sha={quote(branch)}&until={OBSERVATION_END}&per_page=1"
        commit = get(f"repos/{name}/commits?{until}")[0]["sha"]
        kept.append({"name": name, "language": language, "commit": commit, "role": "test"})
        if len(kept) == PER_LANGUAGE:
            break
    return kept


def main() -> None:
    path = Path("projects.json")
    config = json.loads(path.read_text(encoding="utf-8"))
    used = SEEN | {project["name"] for project in config["projects"]}
    with ThreadPoolExecutor(max_workers=4) as pool:
        added = [p for kept in pool.map(lambda x: select(x, used), LANGUAGES) for p in kept]
    for project in added:
        print(project["language"], project["name"])
    if len({p["name"] for p in added}) < 40:
        raise SystemExit(f"only {len(added)} projects, so nothing was saved")
    config["projects"] += added
    path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
