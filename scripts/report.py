"""Write the generated parts of README.md, docs/RESULTS.md and site/data.json from results/."""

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
    "Everything else": ["recent_share", "project_share_91", "project_people_91", "project_trend"],
}


def read(name: str) -> dict:
    return json.loads((ROOT / "results" / name).read_text(encoding="utf-8"))


def span(values: list[float], form: str = ".3f") -> str:
    return f"{values[0]:{form}} to {values[1]:{form}}"


def table(header: list[str], rows: list[list[str]]) -> str:
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(row) + " |" for row in lines)


def methods(part: dict) -> str:
    rows = [
        [
            name.capitalize(),
            f"{m['roc_auc']:.3f} ({span(m['roc_auc_95'])})",
            f"{m['lift']:.1f}x ({span(m['lift_95'], '.1f')})",
            f"{m['precision']:.1%}",
            f"{m['recall']:.1%}",
            f"{m['average_precision']:.3f}",
        ]
        for name, m in part["methods"].items()
    ]
    header = ["Method", "ROC AUC (95%)", "Lift (95%)", "Precision", "Recall", "Average precision"]
    return table(header, rows)


def describe(part: dict) -> str:
    return (
        f"{part['snapshots']:,} snapshots of {part['people']:,} people in {part['projects']} "
        f"projects, with {part['departures']} departures. Base rate: {part['base_rate']:.1%}."
    )


def gain(part: dict, name: str) -> str:
    m = part["methods"][name]
    return (
        f"{name.capitalize()} minus {part['compared_with']}: average precision "
        f"{m['average_precision_gain']:+.3f} ({span(m['average_precision_gain_95'], '+.3f')}), "
        f"ROC AUC {m['roc_auc_gain']:+.3f} ({span(m['roc_auc_gain_95'], '+.3f')})."
    )


def breaks(part: dict) -> str:
    o = part["outcomes"]
    share = part["departed_after_90_days_but_returned_within_365"]
    return (
        f"**{share:.0%} of 90-day departures were breaks.** After {o['lasting'] + o['break']:.1%} "
        f"of snapshots the person was silent for at least 90 days. {o['break']:.1%} came back "
        f"before day 365, and {o['lasting']:.1%} did not."
    )


def readme(final: dict) -> str:
    main, name = final["365"], final["chosen"]["model"]
    alerts = final["alerts"][name]["10"]
    return "\n\n".join(
        [
            breaks(final),
            describe(main),
            methods(main),
            gain(main, name),
            f"Of the {alerts['alerts']} alerts from {name}, {alerts['lasting']:.0%} were lasting "
            f"departures, {alerts['break']:.0%} were breaks and {alerts['stayed']:.0%} stayed.",
        ]
    )


def final_details(final: dict) -> list[str]:
    name, rule = final["chosen"]["model"], final["chosen"]["rule"]
    out = [
        f"### New test projects, {final['first_snapshot']} to {final['last_snapshot']}",
        f"Fitted on {final['training_snapshots']:,} development snapshots.",
        readme(final),
        "**The three label lengths, on the same snapshots.** Compare within a row only, because "
        "average precision falls when departures are rarer.",
        table(
            ["No commits for", "Base rate", f"{name} AP", f"{rule} AP", "Gain (95%)", "ROC AUC"],
            [
                [
                    f"{h} days",
                    f"{final[h]['base_rate']:.1%}",
                    f"{final[h]['methods'][name]['average_precision']:.3f}",
                    f"{final[h]['methods'][rule]['average_precision']:.3f}",
                    span(final[h]["methods"][name]["average_precision_gain_95"], "+.3f"),
                    f"{final[h]['methods'][name]['roc_auc']:.3f}",
                ]
                for h in ("90", "180", "365")
            ],
        ),
        "**What happened after each alert, by share of people flagged**",
        table(
            ["Method", "Flagged", "Alerts", "Lasting departure", "Break", "Stayed", "Recall"],
            [
                [
                    m.capitalize(),
                    f"{r}%",
                    str(a["alerts"]),
                    f"{a['lasting']:.1%}",
                    f"{a['break']:.1%}",
                    f"{a['stayed']:.1%}",
                    f"{a['recall']:.1%}",
                ]
                for m in (name, rule)
                for r in ("5", "10", "20")
                for a in [final["alerts"][m][r]]
            ],
        ),
        "**Regular contributors only** (active in at least 8 of the last 26 weeks)",
        describe(final["regular"]),
        methods(final["regular"]),
        gain(final["regular"], name),
        "**Flagged one snapshot earlier**, before the last commit",
        table(
            ["Method", "Before a lasting departure", "Otherwise"],
            [
                [m.capitalize(), f"{w['if_departed']:.1%}", f"{w['if_not']:.1%}"]
                for m, w in final["flagged_before_leaving"].items()
            ],
        ),
        f"**Calibration of {name}**, in five equal groups",
        table(
            ["Predicted risk", "Observed"],
            [[f"{b['predicted']:.1%}", f"{b['observed']:.1%}"] for b in final["calibration"]],
        ),
        "**What followed, by weeks active in the last 26**",
        table(
            ["Active weeks", "People", "Lasting departure", "Break"],
            [
                [b["weeks"], str(b["people"]), f"{b['lasting']:.1%}", f"{b['break']:.1%}"]
                for b in final["risk_by_activity"]
            ],
        ),
        "**Where it works**",
        table(
            ["Group", "People", "Departures", "Base rate", "ROC AUC", "AP", "Rule AP"],
            [
                [
                    g["group"],
                    str(g["people"]),
                    str(g["departures"]),
                    f"{g['base_rate']:.1%}",
                    f"{g['roc_auc']:.3f}",
                    f"{g['average_precision']:.3f}",
                    f"{g['average_precision_rule']:.3f}",
                ]
                for g in final["groups"]
            ],
        ),
        "**Why logistic regression flags people**, as a difference in log-odds from the rest",
        table(
            ["Reason", "Difference"],
            [[k, f"{sum(final['explanations'][f] for f in v):+.2f}"] for k, v in FAMILIES.items()],
        ),
    ]
    return out


def development_details(development: dict, ideas: dict, discussion: dict | None) -> list[str]:
    name = development["chosen"]["model"]
    out = ["### Development projects, used to choose the method"]
    for title, period in development["periods"].items():
        main = period["365"]
        out += [
            f"**{title}**",
            breaks(period),
            describe(main),
            methods(main),
            gain(main, name),
            "Boosted trees minus logistic regression, average precision: "
            + span(period["trees_minus_logistic"]["365"], "+.3f")
            + ".",
            "Regular contributors: "
            + describe(period["regular"])
            + " "
            + gain(period["regular"], name),
        ]
    out += [
        "### Ideas that did not help",
        "Gain in average precision over the 14-input logistic regression, 95% interval by project. "
        "An idea is kept only if both intervals are above zero.",
        table(
            ["Idea", *development["periods"], "Kept"],
            [
                [
                    idea.capitalize(),
                    *(span(result[p]["gain_95"], "+.3f") for p in development["periods"]),
                    "yes" if result["kept"] else "no",
                ]
                for idea, result in ideas.items()
            ],
        ),
    ]
    if discussion:
        out += [
            f"**Reviews and comments**, on {discussion['projects']} projects, with intervals by "
            "person because there are so few projects",
            table(
                ["Period", "Departures", "AP before", "AP after", "Gain (95%)", "Still discussing"],
                [
                    [
                        title,
                        str(p["departures"]),
                        f"{p['average_precision_before']:.3f}",
                        f"{p['average_precision_after']:.3f}",
                        span(p["average_precision_gain_95"], "+.3f"),
                        f"{p['departures_still_discussing']:.0%}",
                    ]
                    for title, p in discussion["periods"].items()
                ],
            ),
            "Kept: " + ("yes." if discussion["kept"] else "no.") + ' "Still discussing" is the '
            "share of lasting departures where the person reviewed or commented in the project "
            "during the following year.",
        ]
    return out


def first_version(first: dict) -> list[str]:
    part = first["unseen_projects"]
    rows = [
        [
            name.capitalize(),
            f"{m['roc_auc']:.3f}",
            f"{m['average_precision']:.3f} ({span(m['average_precision_95_by_projects'])})",
            f"{m['precision']:.1%}",
            f"{m['recall']:.1%}",
        ]
        for name, m in part["methods"].items()
    ]
    return [
        "### Version 1: 90-day departures",
        f"{part['snapshots']:,} snapshots of {part['people']} people in "
        f"{part['projects']} projects that were unseen at the time, July 2024 to September 2026. "
        f"Base rate: {part['departure_rate']:.1%}. The code is at the `90-day-version` tag.",
        table(["Method", "ROC AUC", "Average precision (95%)", "Precision", "Recall"], rows),
    ]


def render() -> dict[Path, str]:
    """Generated text for each document. The new results appear once final.json exists."""
    has = {p.name for p in (ROOT / "results").glob("*.json")}
    final = read("final.json") if "final.json" in has else None
    discussion = read("discussion.json") if "discussion.json" in has else None
    old = first_version(read("first_version/final.json"))
    results = final_details(final) if final else []
    results += development_details(read("development.json"), read("ideas.json"), discussion) + old
    return {
        ROOT / "README.md": readme(final) if final else "\n\n".join(old[1:]),
        ROOT / "docs/RESULTS.md": "\n\n".join(results),
    }


def site_data() -> str:
    final = read("final.json")
    keys = ("chosen", "outcomes", "alerts", "risk_by_activity", "first_snapshot", "last_snapshot")
    data = {k: final[k] for k in keys} | {
        k: final["365"][k] for k in ("snapshots", "people", "projects", "departures", "base_rate")
    }
    return json.dumps(data, indent=1) + "\n"


def main() -> int:
    stale = []
    updates = {}
    for path, body in render().items():
        before, rest = path.read_text(encoding="utf-8").split(START)
        updates[path] = f"{before}{START}\n{body}\n{END}{rest.split(END)[1]}"
    if (ROOT / "results/final.json").exists():
        updates[ROOT / "site/data.json"] = site_data()
    for path, text in updates.items():
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            stale.append(path.name)
            if "--check" not in sys.argv:
                path.parent.mkdir(exist_ok=True)
                path.write_text(text, encoding="utf-8", newline="\n")
    print("out of date:" if stale else "up to date", *stale)
    return 1 if stale and "--check" in sys.argv else 0


if __name__ == "__main__":
    sys.exit(main())
