# Penguin ETL Pipeline

A containerized ETL pipeline that cleans the Palmer Penguins dataset, converts body mass from grams to kilograms, and saves the average body mass by species and island.

- **Extract:** read `data/penguins.csv` and check that the required columns are present.
- **Transform:** handle missing measurements (rows with any missing measurement or an invalid body mass are rejected; missing `sex` becomes `"unknown"`), standardize text, convert measurements to numbers, remove duplicates, convert body mass to kilograms (`body_mass_kg`), then average body mass by species and island.
- **Load:** write the cleaned records, the summary and the run metrics to `output/`, which is mounted from the host so the files persist after the container exits. Optionally, also load both tables into MongoDB Atlas when `MONGODB_URI` is set.

## Architecture

![Architecture diagram](assets/architecture.png)

## Repository layout

```
.
├── Dockerfile
├── .env.example                   # template for optional MongoDB settings
├── .github/workflows/publish.yml  # publishes the image to GHCR on version tags
├── requirements.txt
├── pytest.ini
├── data/penguins.csv              # sample input (344 rows)
├── src/etl/
│   ├── extract.py                 # extract()
│   ├── transform.py               # transform() and its cleaning steps
│   ├── load.py                    # load() to CSV files
│   ├── load_db.py                 # optional load to MongoDB (env-var credentials)
│   └── pipeline.py                # run_pipeline() entry point and run metrics
├── tests/
│   ├── fixtures/sample_penguins.csv   # 8-row fixed test input
│   └── test_pipeline.py               # automated tests
├── expected_output/               # expected result of the sample run
├── output/                        # pipeline writes here (mounted volume)
└── assets/architecture.png
```

## Requirements

- Docker. Nothing else needs to be installed on the host.

## Run the published image (no build needed)

The image is published to GitHub Container Registry with a version tag:

```bash
docker run --rm -v "$(pwd)/output:/app/output" ghcr.io/jill-l-2029/penguin-etl-pipeline:v1.0.0
```

Run the tests from the published image:

```bash
docker run --rm ghcr.io/jill-l-2029/penguin-etl-pipeline:v1.0.0 pytest -v
```

## Build

```bash
docker build -t penguin-etl .
```

## Run the pipeline (one command)

macOS / Linux:

```bash
docker run --rm -v "$(pwd)/output:/app/output" penguin-etl
```

Windows PowerShell:

```powershell
docker run --rm -v "${PWD}/output:/app/output" penguin-etl
```

The output files appear in `./output/` on your machine:

| File | Contents |
|---|---|
| `output/penguin_summary.csv` | Penguin count and average body mass (kg) by species and island |
| `output/penguins_clean.csv` | Cleaned record-level data with the new `body_mass_kg` column |
| `output/run_metrics.json` | Records read, duplicates removed, rejected, written, database status and elapsed time |

The console also prints the run metrics:

```
Pipeline finished.
  Records read:       344
  Duplicates removed: 0
  Records rejected:   2
  Records written:    342
  Summary rows:       5
  Elapsed time:       0.02 s
  Saved clean: output/penguins_clean.csv
  Saved summary: output/penguin_summary.csv
  Database:           skipped (MONGODB_URI not set)
```

### Expected output

`expected_output/penguin_summary.csv`:

| species | island | penguin_count | avg_body_mass_kg |
|---|---|---|---|
| Adelie | Biscoe | 44 | 3.71 |
| Adelie | Dream | 56 | 3.69 |
| Adelie | Torgersen | 51 | 3.71 |
| Chinstrap | Dream | 68 | 3.73 |
| Gentoo | Biscoe | 123 | 5.08 |

## Run the tests

```bash
docker run --rm penguin-etl pytest -v
```

The command reports pass or fail for each test and returns a non-zero exit status if any test fails.

| Required case | Test |
|---|---|
| Extraction | `test_extract_reads_all_records_and_fields`, `test_extract_missing_column_raises_error` |
| Transformation | `test_transform_converts_types_dedupes_and_adds_kg`, `test_transform_summary_values` |
| Invalid or missing data | `test_missing_or_invalid_values_are_handled` |
| Loading | `test_load_writes_expected_files_fields_and_values` |
| Complete pipeline | `test_complete_pipeline_produces_expected_output` |
| Database load (extra) | `test_load_to_mongodb_writes_expected_documents`, `test_db_config_reads_environment_variables` |

The database tests use `mongomock`, an in-memory MongoDB, so they need no network or credentials. The tests use the 8-row fixture `tests/fixtures/sample_penguins.csv`. It contains one exact duplicate, one missing `sex`, one row with all measurements missing and one row with an invalid body mass (`"heavy"`).

## Design decisions

- **Missing measurements:** a row is rejected if any of the four measurements is missing, because it cannot be trusted for the average. In the sample data, this rejects the 2 penguins with no measurements recorded.
- **Missing sex:** 9 penguins have measurements but no recorded sex. They are kept, because sex is not used in the summary, and labeled `"unknown"`.

## Configuration

No configuration is needed for the sample run. The MongoDB load is optional and is controlled by environment variables:

| Variable | Required | Default | Meaning |
|---|---|---|---|
| `MONGODB_URI` | No | (empty) | MongoDB connection string. If empty, the database step is skipped. |
| `MONGODB_DB` | No | `penguin_etl` | Database name |

### Load into MongoDB Atlas (optional)

1. Create a free cluster at [MongoDB Atlas](https://www.mongodb.com/atlas), add a database user, and allow your IP address under *Network Access*.
2. Copy the template and fill in your connection string. `.env` is in `.gitignore` and is never committed.

   ```bash
   cp .env.example .env
   ```

3. Run the pipeline with the env file:

   ```bash
   docker run --rm --env-file .env -v "$(pwd)/output:/app/output" penguin-etl
   ```

The run replaces the contents of two collections, `penguin_summary` (5 documents) and `penguins_clean` (342 documents), so running it again does not create duplicates. The CSV files are still written as usual.

Optional command-line arguments:

```bash
docker run --rm -v "$(pwd)/output:/app/output" penguin-etl \
  python -m etl.pipeline --input data/penguins.csv --output-dir output
```

## Running without Docker (optional)

```bash
pip install -r requirements.txt
PYTHONPATH=src python -m etl.pipeline
pytest -v
```

## Extra credit

| Item | Where |
|---|---|
| Run metrics (records read, rejected, written, elapsed time) | Printed to the console and saved to `output/run_metrics.json` |
| Image published to GHCR with a version tag | `.github/workflows/publish.yml`, and the `docker run ghcr.io/...` command above |
| Output loaded into a database | `src/etl/load_db.py` (MongoDB Atlas), credentials from env vars, `.env.example`. Evidence: `assets/mongodb-atlas.png` |

## Credits

- **Data:** Palmer Penguins, by Allison Horst, Alison Hill and Kristen Gorman. Data collected by Dr. Kristen Gorman at Palmer Station, Antarctica LTER. Released under CC0. https://allisonhorst.github.io/palmerpenguins/
- **Code:** Jill Li. Uses [pandas](https://pandas.pydata.org/), [pymongo](https://pymongo.readthedocs.io/), [pytest](https://pytest.org/) and [mongomock](https://github.com/mongomock/mongomock).

## License

MIT. See [LICENSE](LICENSE).
