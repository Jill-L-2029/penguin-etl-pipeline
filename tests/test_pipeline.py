"""Automated tests for the penguin ETL pipeline.

The fixture tests/fixtures/sample_penguins.csv has 8 data rows:
  - rows 2 and 3 are exact duplicates (Adelie, Torgersen, 3850 g)  -> one is removed
  - row 4 has sex "NA"                                            -> sex becomes "unknown"
  - row 7 is all "NA" measurements                                -> rejected (missing measurements)
  - row 8 has body_mass_g = "heavy" and extra spaces              -> rejected (invalid mass)
So: 8 read, 1 duplicate removed, 2 rejected, 5 written.
"""

import json
from pathlib import Path

import mongomock
import pandas as pd
import pytest

from etl.extract import REQUIRED_COLUMNS, extract
from etl.load import load
from etl.load_db import get_db_config, load_to_mongodb
from etl.pipeline import run_pipeline
from etl.transform import clean, transform

FIXTURE = Path(__file__).parent / "fixtures" / "sample_penguins.csv"

EXPECTED_SUMMARY = pd.DataFrame(
    {
        "species": ["Adelie", "Adelie", "Gentoo"],
        "island": ["Dream", "Torgersen", "Biscoe"],
        "penguin_count": [1, 2, 2],
        "avg_body_mass_kg": [3.0, 3.8, 5.1],
    }
)


# 1. Extraction --------------------------------------------------------------
def test_extract_reads_all_records_and_fields():
    """Known input -> 8 records with exactly the required columns."""
    df = extract(FIXTURE)
    assert len(df) == 8
    assert list(df.columns) == REQUIRED_COLUMNS
    assert df.loc[0, "species"] == "Adelie"
    assert df.loc[0, "body_mass_g"] == "3750"


def test_extract_missing_column_raises_error(tmp_path):
    """A file without the body_mass_g column -> clear ValueError."""
    bad_file = tmp_path / "bad.csv"
    bad_file.write_text("species,island\nAdelie,Dream\n")
    with pytest.raises(ValueError, match="body_mass_g"):
        extract(bad_file)


# 2. Transformation ----------------------------------------------------------
def test_transform_converts_types_dedupes_and_adds_kg():
    """3750 g -> 3.75 kg, numeric types, duplicate Adelie/Torgersen row counted once."""
    clean_df, _ = clean(extract(FIXTURE))

    assert clean_df["body_mass_g"].dtype.kind == "f"
    assert clean_df.loc[0, "body_mass_kg"] == 3.75
    torgersen = clean_df[(clean_df["island"] == "Torgersen")]
    assert len(torgersen) == 2  # 3 rows in input, one exact duplicate removed


def test_transform_summary_values():
    """Summary by species/island matches hand-calculated averages."""
    summary = transform(extract(FIXTURE))["summary"]
    pd.testing.assert_frame_equal(summary, EXPECTED_SUMMARY)


# 3. Invalid or missing data -------------------------------------------------
def test_missing_or_invalid_values_are_handled():
    """Missing measurements ("NA") and invalid mass ("heavy") are rejected; missing sex -> 'unknown'."""
    clean_df, rejected = clean(extract(FIXTURE))

    assert len(rejected) == 2
    assert rejected["body_mass_g"].isna().all()
    assert len(clean_df) == 5
    dream_row = clean_df[clean_df["island"] == "Dream"].iloc[0]
    assert dream_row["sex"] == "unknown"


# 4. Loading -----------------------------------------------------------------
def test_load_writes_expected_files_fields_and_values(tmp_path):
    """Loading saves both CSVs with the expected columns and values."""
    results = transform(extract(FIXTURE))
    paths = load(results, tmp_path)

    saved_summary = pd.read_csv(paths["summary"])
    assert list(saved_summary.columns) == list(EXPECTED_SUMMARY.columns)
    assert saved_summary.loc[2, "avg_body_mass_kg"] == 5.1

    saved_clean = pd.read_csv(paths["clean"])
    assert "body_mass_kg" in saved_clean.columns
    assert len(saved_clean) == 5


# 5. Complete pipeline -------------------------------------------------------
def test_complete_pipeline_produces_expected_output(tmp_path, monkeypatch):
    """Extract -> transform -> load on the fixture gives the expected summary and metrics."""
    monkeypatch.delenv("MONGODB_URI", raising=False)  # file output only for this test
    metrics = run_pipeline(FIXTURE, tmp_path)

    saved_summary = pd.read_csv(tmp_path / "penguin_summary.csv")
    pd.testing.assert_frame_equal(saved_summary, EXPECTED_SUMMARY)

    assert metrics["records_read"] == 8
    assert metrics["duplicates_removed"] == 1
    assert metrics["records_rejected"] == 2
    assert metrics["records_written"] == 5
    assert metrics["database"]["status"].startswith("skipped")
    saved_metrics = json.loads((tmp_path / "run_metrics.json").read_text())
    assert saved_metrics["records_written"] == 5


# Extra credit: database load -----------------------------------------------
def test_load_to_mongodb_writes_expected_documents():
    """Loading into an in-memory MongoDB gives 3 summary + 5 clean documents; a rerun does not duplicate."""
    client = mongomock.MongoClient()
    results = transform(extract(FIXTURE))

    load_to_mongodb(results, client, "test_db")
    counts = load_to_mongodb(results, client, "test_db")  # second run replaces, not appends

    assert counts == {"penguin_summary": 3, "penguins_clean": 5}
    db = client["test_db"]
    assert db["penguin_summary"].count_documents({}) == 3
    gentoo = db["penguin_summary"].find_one({"species": "Gentoo"}, {"_id": 0})
    assert gentoo == {"species": "Gentoo", "island": "Biscoe",
                      "penguin_count": 2, "avg_body_mass_kg": 5.1}


def test_db_config_reads_environment_variables(monkeypatch):
    """No MONGODB_URI -> None (skip); with it set, the URI and database name come from env vars."""
    monkeypatch.delenv("MONGODB_URI", raising=False)
    assert get_db_config() is None

    monkeypatch.setenv("MONGODB_URI", "mongodb+srv://user:pass@example.mongodb.net")
    monkeypatch.setenv("MONGODB_DB", "my_db")
    assert get_db_config() == {
        "uri": "mongodb+srv://user:pass@example.mongodb.net",
        "db_name": "my_db",
    }
