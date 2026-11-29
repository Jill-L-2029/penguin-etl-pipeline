"""Transform stage: clean the raw records and summarize them.

Transformations applied, in order:
1. Standardize text fields (trim whitespace, consistent capitalization).
2. Convert measurement columns to numeric types ("NA" / bad text -> missing).
3. Remove exact duplicate records.
4. Handle missing measurements: reject rows with any missing measurement,
   a blank species/island, or a non-positive body mass.
5. Fill missing sex with the default value "unknown".
6. Calculate a new field, body_mass_kg = body_mass_g / 1000.
7. Summarize average body mass (kg) by species and island.
"""

import pandas as pd

NUMERIC_COLUMNS = [
    "bill_length_mm",
    "bill_depth_mm",
    "flipper_length_mm",
    "body_mass_g",
    "year",
]
MEASUREMENT_COLUMNS = [
    "bill_length_mm",
    "bill_depth_mm",
    "flipper_length_mm",
    "body_mass_g",
]
VALID_SEX_VALUES = {"male", "female"}


def standardize_text(df: pd.DataFrame) -> pd.DataFrame:
    """Trim text fields, title-case species/island, and lowercase sex."""
    df = df.copy()
    df["species"] = df["species"].str.strip().str.title()
    df["island"] = df["island"].str.strip().str.title()
    df["sex"] = df["sex"].str.strip().str.lower()
    return df


def convert_types(df: pd.DataFrame) -> pd.DataFrame:
    """Convert measurement columns to numbers. Unparseable values become NaN."""
    df = df.copy()
    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def remove_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """Keep only the first copy of identical records."""
    return df.drop_duplicates().reset_index(drop=True)


def reject_invalid(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split records into (valid, rejected).

    A record is rejected if species or island is blank, if any measurement
    (bill length, bill depth, flipper length, body mass) is missing or not a
    number, or if body mass is not positive.
    """
    blank_text = (df["species"].fillna("") == "") | (df["island"].fillna("") == "")
    missing_measurement = df[MEASUREMENT_COLUMNS].isna().any(axis=1)
    bad_mass = df["body_mass_g"] <= 0
    is_invalid = blank_text | missing_measurement | bad_mass
    valid = df[~is_invalid].reset_index(drop=True)
    rejected = df[is_invalid].reset_index(drop=True)
    return valid, rejected


def fill_missing_sex(df: pd.DataFrame) -> pd.DataFrame:
    """Replace missing or unrecognized sex values with the default 'unknown'."""
    df = df.copy()
    df["sex"] = df["sex"].where(df["sex"].isin(VALID_SEX_VALUES), "unknown")
    return df


def add_mass_kg(df: pd.DataFrame) -> pd.DataFrame:
    """Add body_mass_kg, converted from grams and rounded to 3 decimals."""
    df = df.copy()
    df["body_mass_kg"] = (df["body_mass_g"] / 1000).round(3)
    return df


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Apply all cleaning steps. Returns (clean_records, rejected_records)."""
    df = standardize_text(df)
    df = convert_types(df)
    df = remove_duplicates(df)
    valid, rejected = reject_invalid(df)
    valid = fill_missing_sex(valid)
    valid = add_mass_kg(valid)
    return valid, rejected


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """Count penguins and average body mass (kg) by species and island."""
    summary = (
        df.groupby(["species", "island"], as_index=False)
        .agg(
            penguin_count=("body_mass_kg", "size"),
            avg_body_mass_kg=("body_mass_kg", "mean"),
        )
        .sort_values(["species", "island"])
        .reset_index(drop=True)
    )
    summary["avg_body_mass_kg"] = summary["avg_body_mass_kg"].round(2)
    return summary


def transform(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Run the full transform stage.

    Returns a dict with:
        "clean":    cleaned record-level data
        "rejected": rows that failed validation
        "summary":  aggregated statistics by species and island
    """
    clean_df, rejected_df = clean(df)
    return {
        "clean": clean_df,
        "rejected": rejected_df,
        "summary": summarize(clean_df),
    }
