"""Apply docs/decisions/002-project-selection.md and write projects.json. Needs a logged-in `gh`."""

import hashlib
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LANGUAGES = ["Python", "JavaScript", "TypeScript", "Java", "Go", "Rust", "C++", "PHP"]
SEEN = {
    "django/django",
    "scikit-learn/scikit-learn",
    "home-assistant/core",
    "rust-lang/cargo",
}
PER_LANGUAGE = 4
COMMITS = range(5_000, 80_001)
MIN_TAGS = 30
OBSERVATION_END = "2026-12-01T00:00:00Z"


def gh(*args: str) -> str:
    command = ["gh", "api", "-X", "GET", *args]
    return subprocess.run(command, capture_output=True, check=True, encoding="utf-8").stdout


def count(path: str, *args: str) -> int:
    """Number of items an endpoint lists, read from the last page number at one item a page."""
    response = gh("-i", path, *args, "-F", "per_page=1")
    last = re.search(r'[?&]page=(\d+)>; rel="last"', response)
    if last:
        return int(last.group(1))
    return 0 if response.rstrip().endswith("[]") else 1


def select(language: str) -> list[dict]:
    query = f"language:{language} stars:>5000 created:<2018-01-01 fork:false"
    found = json.loads(
        gh("search/repositories", "-f", f"q={query}", "-f", "sort=stars", "-F", "per_page=100")
    )
    kept = []
    for repo in found["items"]:
        name, branch = repo["full_name"], repo["default_branch"]
        if name in SEEN or count(f"repos/{name}/tags") < MIN_TAGS:
            continue
        if count(f"repos/{name}/commits", "-f", f"sha={branch}") not in COMMITS:
            continue
        head = gh(f"repos/{name}/commits", "-f", f"sha={branch}", "-f", f"until={OBSERVATION_END}")
        kept.append({"name": name, "language": language, "commit": json.loads(head)[0]["sha"]})
        if len(kept) == PER_LANGUAGE:
            break
    kept.sort(key=lambda p: hashlib.sha256(p["name"].encode()).hexdigest())
    for position, project in enumerate(kept):
        project["role"] = "development" if position < PER_LANGUAGE // 2 else "holdout"
    return kept


def main() -> None:
    with ThreadPoolExecutor(max_workers=4) as pool:
        chosen = [project for kept in pool.map(select, LANGUAGES) for project in kept]
    for project in chosen:
        print(project["language"], project["role"], project["name"])
    output = {"observation_end": OBSERVATION_END, "projects": chosen}
    Path("projects.json").write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
