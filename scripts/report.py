"""Write the results tables in README.md and docs/RESULTS.md from results/*.json."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
START, END = "<!-- results:start -->", "<!-- results:end -->"
FAMILIES = {
    "Fewer active weeks": ["active_weeks_91", "active_weeks_182"],
    "Fewer commits": ["commits_28", "commits_91", "commits_182", "commits_364"],
    "Longer pauses": ["days_since_last", "longest_gap_364", "gap_ratio"],
    "Shorter time in the project": ["tenure_days"],
    "Everything else": [
        "recent_share",
        "project_share_91",
        "project_people_91",
        "project_trend",
    ],
}


def span(values: list[float]) -> str:
    return f"{values[0]:.3f} to {values[1]:.3f}"


def main_table(part: dict) -> str:
    lines = [
        "| Method | Average precision (95% interval) | Precision | Recall | False alarms |",
        "|---|---|---|---|---|",
    ]
    for name, m in part["methods"].items():
        lines.append(
            f"| {name.capitalize()} | {m['average_precision']:.3f} "
            f"({span(m['average_precision_95_by_projects'])}) | {m['precision']:.1%} "
            f"| {m['recall']:.1%} | {m['false_alarms_per_100_people_per_snapshot']:.1f} |"
        )
    return "\n".join(lines)


def gains(part: dict, chosen: str) -> str:
    m = part["methods"][chosen]
    return (
        f"{chosen.capitalize()} minus each rule, 95% interval by project: "
        f"{span(m['gain_over_recency_95_by_projects'])} against days since last commit, and "
        f"{span(m['gain_over_few_weeks_95_by_projects'])} against fewest active weeks."
    )


def describe(part: dict) -> str:
    return (
        f"{part['snapshots']:,} snapshots of {part['people']} people in {part['projects']} "
        f"projects. {part['departure_rate']:.1%} of snapshots were followed by a departure."
    )


def details(part: dict, chosen: str) -> str:
    warn, simple = part["warning"][chosen], part["warning"]["fewest active weeks"]
    out = [describe(part), "", main_table(part), "", gains(part, chosen), ""]
    out += [
        f"**Warning time ({chosen}).** The median correct alert came "
        f"{warn['median_days_before_90_day_rule']:.0f} days before 90 silent days would have "
        "confirmed the departure. This is 62 to 90 by design, because only people active in the "
        "last 28 days are scored. The harder test is an alert one snapshot earlier, before the "
        f"last commit: {warn['flagged_a_snapshot_earlier_if_departed']:.1%} of the "
        f"{warn['departures_with_an_earlier_snapshot']} departures that had an earlier snapshot, "
        f"against {warn['flagged_a_snapshot_earlier_if_stayed']:.1%} of snapshots where the person "
        f"stayed. Fewest active weeks: {simple['flagged_a_snapshot_earlier_if_departed']:.1%} "
        f"and {simple['flagged_a_snapshot_earlier_if_stayed']:.1%}.",
        "",
        "| Predicted risk, five equal groups | Observed |",
        "|---|---|",
    ]
    out += [f"| {b['predicted']:.1%} | {b['observed']:.1%} |" for b in part["calibration"]]
    out += [
        "",
        f"| Group | People | Departure rate | {chosen.capitalize()} AP | Fewest active weeks AP |",
        "|---|---|---|---|---|",
    ]
    out += [
        f"| {g['group'].capitalize()} | {g['people']} | {g['departure_rate']:.1%} "
        f"| {g['average_precision']:.3f} | {g['average_precision_few_weeks']:.3f} |"
        for g in part["groups"]
    ]
    out += ["", "| Why flagged people score higher | Difference in log-odds |", "|---|---|"]
    explained = part["explanations"]
    out += [f"| {k} | {sum(explained[f] for f in v):+.2f} |" for k, v in FAMILIES.items()]
    return "\n".join(out)


def render() -> dict[Path, str]:
    final = json.loads((ROOT / "results/final.json").read_text(encoding="utf-8"))
    validation = json.loads((ROOT / "results/validation.json").read_text(encoding="utf-8"))
    chosen, unseen = final["chosen"], final["unseen_projects"]
    readme = "\n".join([describe(unseen), "", main_table(unseen), "", gains(unseen, chosen)])
    results = [
        "### Unseen projects, July 2024 to December 2026 (main result)\n",
        details(unseen, chosen),
        "\n### Development projects, same later period\n",
        details(final["same_projects"], chosen),
        "\n### Validation, January 2023 to July 2024, used to choose the model\n",
        describe(validation) + "\n",
        main_table(validation),
        "\nBoosted trees minus logistic regression: "
        + span(validation["trees_minus_logistic_95_by_projects"])
        + ".",
    ]
    return {ROOT / "README.md": readme, ROOT / "docs/RESULTS.md": "\n".join(results)}


def main() -> int:
    stale = []
    for path, body in render().items():
        text = path.read_text(encoding="utf-8")
        before, rest = text.split(START)
        updated = f"{before}{START}\n{body}\n{END}{rest.split(END)[1]}"
        if updated != text:
            stale.append(path.name)
            if "--check" not in sys.argv:
                path.write_text(updated, encoding="utf-8", newline="\n")
    print("out of date:" if stale else "up to date", *stale)
    return 1 if stale and "--check" in sys.argv else 0


if __name__ == "__main__":
    sys.exit(main())
