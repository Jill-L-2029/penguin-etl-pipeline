"""Penguin ETL pipeline: extract -> transform -> load.

Reads the Palmer Penguins CSV, drops penguins with missing measurements,
converts body mass to kilograms, and saves the average mass by species and
island. If MONGODB_URI is set, the summary is also loaded into MongoDB.
"""

import os
import time

import pandas as pd

MEASUREMENTS = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]


def extract(path):
    """Read the penguin CSV into a DataFrame ("NA" becomes a missing value)."""
    return pd.read_csv(path)


def transform(df):
    """Clean and summarize the data.

    1. Drop rows with any missing measurement.
    2. Convert body mass from grams to kilograms.
    3. Average body mass by species and island.

    Returns (summary, number of rejected rows).
    """
    clean = df.dropna(subset=MEASUREMENTS).copy()
    rejected = len(df) - len(clean)

    clean["body_mass_kg"] = clean["body_mass_g"] / 1000

    summary = (
        clean.groupby(["species", "island"], as_index=False)
        .agg(penguin_count=("body_mass_kg", "size"), avg_body_mass_kg=("body_mass_kg", "mean"))
    )
    summary["avg_body_mass_kg"] = summary["avg_body_mass_kg"].round(2)
    return summary, rejected


def load(summary, path):
    """Save the summary as a CSV file, creating the folder if needed."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    summary.to_csv(path, index=False)


def load_to_mongodb(summary, uri, db_name):
    """Replace the penguin_summary collection with the new summary."""
    from pymongo import MongoClient

    client = MongoClient(uri)
    collection = client[db_name]["penguin_summary"]
    collection.delete_many({})
    collection.insert_many(summary.to_dict(orient="records"))
    client.close()


def main(input_path="data/penguins.csv", output_path="output/penguin_summary.csv"):
    """Run the pipeline and print run metrics."""
    start = time.time()

    df = extract(input_path)
    summary, rejected = transform(df)
    load(summary, output_path)

    uri = os.environ.get("MONGODB_URI")
    if uri:
        load_to_mongodb(summary, uri, os.environ.get("MONGODB_DB", "penguin_etl"))

    print(f"Records read:     {len(df)}")
    print(f"Records rejected: {rejected}")
    print(f"Records written:  {len(summary)} summary rows -> {output_path}")
    print(f"MongoDB:          {'loaded' if uri else 'skipped (no MONGODB_URI)'}")
    print(f"Elapsed time:     {time.time() - start:.3f} s")


if __name__ == "__main__":
    main()
