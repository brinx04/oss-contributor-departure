import re
from pathlib import Path

import report

ROOT = Path(__file__).parents[1]


def test_published_tables_match_the_saved_results():
    for path, body in report.render().items():
        assert body in path.read_text(encoding="utf-8"), f"run scripts/report.py for {path.name}"
    if (ROOT / "results/final.json").exists():
        assert (ROOT / "site/data.json").read_text(encoding="utf-8") == report.site_data()


def test_links_between_documents_work():
    for page in [ROOT / "README.md", *ROOT.glob("docs/**/*.md")]:
        for link in re.findall(r"\]\((?!http)([^)#]+)", page.read_text(encoding="utf-8")):
            assert (page.parent / link).exists(), f"{page.name} links to missing {link}"
