"""Tests using tests/sample_penguins.csv: 5 penguins, one with missing measurements."""

import os

import pandas as pd

from pipeline import extract, load, main, transform

SAMPLE = os.path.join(os.path.dirname(__file__), "sample_penguins.csv")

EXPECTED = pd.DataFrame({
    "species": ["Adelie", "Adelie", "Gentoo"],
    "island": ["Dream", "Torgersen", "Biscoe"],
    "penguin_count": [1, 2, 1],
    "avg_body_mass_kg": [3.0, 3.8, 5.1],
})


def test_extract_reads_5_records_and_8_fields():
    df = extract(SAMPLE)
    assert len(df) == 5
    assert "body_mass_g" in df.columns and len(df.columns) == 8


def test_transform_converts_grams_and_averages():
    # Torgersen: (3750 + 3850) / 2 = 3800 g -> 3.8 kg
    summary, _ = transform(extract(SAMPLE))
    pd.testing.assert_frame_equal(summary, EXPECTED)


def test_missing_measurements_are_rejected():
    # The Gentoo row with "NA" measurements is dropped, not counted
    summary, rejected = transform(extract(SAMPLE))
    assert rejected == 1
    assert summary["penguin_count"].sum() == 4


def test_load_saves_expected_fields_and_values(tmp_path):
    summary, _ = transform(extract(SAMPLE))
    path = tmp_path / "summary.csv"
    load(summary, path)
    saved = pd.read_csv(path)
    assert list(saved.columns) == ["species", "island", "penguin_count", "avg_body_mass_kg"]
    assert saved.loc[2, "avg_body_mass_kg"] == 5.1


def test_complete_pipeline_saves_expected_summary(tmp_path, monkeypatch):
    monkeypatch.delenv("MONGODB_URI", raising=False)  # file output only
    path = tmp_path / "summary.csv"
    main(SAMPLE, str(path))
    pd.testing.assert_frame_equal(pd.read_csv(path), EXPECTED)
