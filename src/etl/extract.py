"""Extract stage: read the raw penguin CSV into a DataFrame."""

from pathlib import Path

import pandas as pd

# Columns the rest of the pipeline relies on. Extraction fails early if any are missing.
REQUIRED_COLUMNS = [
    "species",
    "island",
    "bill_length_mm",
    "bill_depth_mm",
    "flipper_length_mm",
    "body_mass_g",
    "sex",
    "year",
]


def extract(csv_path: str | Path) -> pd.DataFrame:
    """Read the penguins CSV and return the raw records.

    All values are read as strings so that the transform stage is the single
    place where type conversion and validation happen. The literal text "NA"
    used in the source file is kept as-is here and handled during transform.

    Raises:
        FileNotFoundError: if the input file does not exist.
        ValueError: if any required column is missing.
    """
    csv_path = Path(csv_path)
    if not csv_path.exists():
        raise FileNotFoundError(f"Input file not found: {csv_path}")

    df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)

    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Input file is missing required columns: {missing}")

    return df[REQUIRED_COLUMNS]
