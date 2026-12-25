"""Command line: `uv run departure <command>`."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from .history import collect, load_projects


def day_number(date: str) -> float:
    return pd.Timestamp(date).timestamp() / 86_400


def main() -> None:
    parser = argparse.ArgumentParser(prog="departure", description=__doc__)
    parser.add_argument("--projects", type=Path, default=Path("projects.json"))
    parser.add_argument("--cache", type=Path, default=Path("cache"))
    commands = parser.add_subparsers(dest="command", required=True)
    download = commands.add_parser("collect", help="download histories and save anonymous events")
    download.add_argument("--role", choices=["development", "holdout"], default="development")
    args = parser.parse_args()

    if args.command == "collect":
        projects, end = load_projects(args.projects, args.role)
        with ThreadPoolExecutor(max_workers=4) as pool:
            for line in pool.map(lambda p: collect(p, day_number(end), args.cache), projects):
                print(line, flush=True)
