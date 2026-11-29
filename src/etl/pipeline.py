"""Entry point that runs extract -> transform -> load and reports run metrics.

Usage:
    python -m etl.pipeline --input data/penguins.csv --output-dir output

If MONGODB_URI is set, the outputs are also loaded into MongoDB (see load_db.py).
"""

import argparse
import json
import time
from pathlib import Path

from etl.extract import extract
from etl.load import load
from etl.load_db import load_db_if_configured
from etl.transform import transform

METRICS_FILENAME = "run_metrics.json"


def run_pipeline(
    input_path: str | Path, output_dir: str | Path, load_database: bool = True
) -> dict:
    """Run the complete pipeline and return run metrics.

    Metrics: records read, duplicates removed, rejected, written, summary rows,
    database load status, and elapsed seconds. They are also saved to
    output_dir/run_metrics.json. Set load_database=False to skip MongoDB.
    """
    start = time.perf_counter()

    raw = extract(input_path)
    results = transform(raw)
    paths = load(results, output_dir)
    database = load_db_if_configured(results) if load_database else {"status": "disabled"}

    records_read = len(raw)
    records_rejected = len(results["rejected"])
    records_written = len(results["clean"])
    metrics = {
        "input_file": str(input_path),
        "records_read": records_read,
        "duplicates_removed": records_read - records_rejected - records_written,
        "records_rejected": records_rejected,
        "records_written": records_written,
        "summary_rows": len(results["summary"]),
        "outputs": {name: str(path) for name, path in paths.items()},
        "database": database,
        "elapsed_seconds": round(time.perf_counter() - start, 4),
    }

    metrics_path = Path(output_dir) / METRICS_FILENAME
    metrics_path.write_text(json.dumps(metrics, indent=2))
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the penguin ETL pipeline.")
    parser.add_argument("--input", default="data/penguins.csv", help="Path to input CSV")
    parser.add_argument("--output-dir", default="output", help="Directory for output files")
    args = parser.parse_args()

    metrics = run_pipeline(args.input, args.output_dir)

    print("Pipeline finished.")
    print(f"  Records read:       {metrics['records_read']}")
    print(f"  Duplicates removed: {metrics['duplicates_removed']}")
    print(f"  Records rejected:   {metrics['records_rejected']}")
    print(f"  Records written:    {metrics['records_written']}")
    print(f"  Summary rows:       {metrics['summary_rows']}")
    print(f"  Elapsed time:       {metrics['elapsed_seconds']} s")
    for name, path in metrics["outputs"].items():
        print(f"  Saved {name}: {path}")
    print(f"  Database:           {metrics['database']['status']}")
    if "documents" in metrics["database"]:
        for collection, count in metrics["database"]["documents"].items():
            print(f"    {collection}: {count} documents")


if __name__ == "__main__":
    main()
