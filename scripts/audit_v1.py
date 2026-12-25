"""Reproduce the audit of the original version, reading its files from the v1-rule-labels tag."""

import io
import subprocess
import sys

import pandas as pd

TAG = "v1-rule-labels"


def read_v1(path: str) -> pd.DataFrame:
    result = subprocess.run(["git", "show", f"{TAG}:{path}"], capture_output=True, check=True)
    return pd.read_csv(io.BytesIO(result.stdout))


def rule_labels(features: pd.DataFrame) -> pd.Series:
    """The five v1 rules, computed only from columns the v1 models were given."""
    irregular = features["commit_irregularity"]
    flags = (
        (features["late_night_commit_cent"] > 8).astype(int)
        + (irregular > irregular.quantile(0.75))
        + (features["messages_per_day"] < 6)
        + (features["silent_days"] >= 1)
        + (features["avg_response_hours"] > 5)
    )
    return (flags >= 2).astype(int)


def prone_by_file() -> pd.DataFrame:
    """Recover the unsaved 'burnout prone' draw. Prone and normal value ranges never overlap."""
    git = read_v1("data/raw/github_activity.csv").groupby("dev_id")["commit_hour"].max() >= 21
    chat = (
        read_v1("data/raw/communication_activity.csv")
        .groupby("dev_id")["avg_response_hours"]
        .max()
        .gt(5)
    )
    issues = read_v1("data/raw/issues_activity.csv").groupby("dev_id")["issues_reopened"].max() >= 2
    return pd.DataFrame({"commits": git, "messages": chat, "issues": issues})


def late_night_share_counted() -> float:
    git = read_v1("data/raw/github_activity.csv")
    late = git.loc[git["commit_hour"] >= 21, "commits"].sum()
    return git.loc[git["commit_hour"] > 22, "commits"].sum() / late


def main() -> int:
    v1 = read_v1("data/processed/labeled_features.csv")
    print(
        f"Labels reproduced by the five rules: {(rule_labels(v1) == v1['burnout_risk']).mean():.1%}"
    )
    prone = prone_by_file()
    count = prone.sum(axis=1)
    print(f"Prone in some files but not all: {count.between(1, 2).sum() / (count > 0).sum():.1%}")
    print(
        f"Largest correlation between files: {prone.corr().where(lambda c: c < 1).max().max():.3f}"
    )
    print(f"21:00-23:59 commits counted as late night: {late_night_share_counted():.1%}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
