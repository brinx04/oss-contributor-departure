"""The reasons the first version was withdrawn, kept as executable evidence."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

import audit_v1


def test_v1_label_is_a_formula_on_the_model_inputs():
    v1 = audit_v1.read_v1("data/processed/labeled_features.csv")
    assert (audit_v1.rule_labels(v1) == v1["burnout_risk"]).all()


def test_v1_files_disagree_about_who_is_prone():
    assert audit_v1.prone_by_file().corr().where(lambda c: c < 1).max().max() < 0.05


def test_v1_late_night_filter_misses_most_late_commits():
    assert audit_v1.late_night_share_counted() < 0.25
