"""Load stage: write the transformed data to CSV files in the output directory."""

from pathlib import Path

import pandas as pd

CLEAN_FILENAME = "penguins_clean.csv"
SUMMARY_FILENAME = "penguin_summary.csv"


def load(results: dict[str, pd.DataFrame], output_dir: str | Path) -> dict[str, Path]:
    """Save the clean records and the summary as CSV files.

    The output directory is created if needed. When the pipeline runs in Docker,
    this directory is mounted from the host so the files persist after the
    container exits.

    Returns a dict mapping each output name to the path that was written.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    clean_path = output_dir / CLEAN_FILENAME
    summary_path = output_dir / SUMMARY_FILENAME

    results["clean"].to_csv(clean_path, index=False)
    results["summary"].to_csv(summary_path, index=False)

    return {"clean": clean_path, "summary": summary_path}
