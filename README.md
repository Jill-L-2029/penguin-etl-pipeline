# Penguin ETL Pipeline

A pipeline that reads the Palmer Penguins CSV and produces a summary of penguin count and average body mass by species and island.

## Sample input

The file `data/penguins.csv` contains 344 rows with species, island, body measurements, sex and year. Two penguins have no measurements (`NA`).

## Transform the data

Reject rows with any missing measurement and report how many were rejected. Convert body mass from grams to kilograms. Then count penguins and average body mass by species and island.

## Expected saved output

The pipeline writes `output/penguin_summary.csv`. The output directory is mounted from the host, so the file remains available after the container exits. A copy of the expected result is in `expected_output/penguin_summary.csv`.

| species | island | penguin_count | avg_body_mass_kg |
|---|---|---|---|
| Adelie | Biscoe | 44 | 3.71 |
| Adelie | Dream | 56 | 3.69 |
| Adelie | Torgersen | 51 | 3.71 |
| Chinstrap | Dream | 68 | 3.73 |
| Gentoo | Biscoe | 123 | 5.08 |

## Architecture

![Architecture diagram](assets/architecture.png)

## Build, run and test

```bash
docker build -t penguin-etl .
docker run --rm -v "$(pwd)/output:/app/output" penguin-etl
docker run --rm penguin-etl pytest -v
```

Each run prints metrics:

```
Records read:     344
Records rejected: 2
Records written:  5 summary rows -> output/penguin_summary.csv
MongoDB:          skipped (no MONGODB_URI)
Elapsed time:     0.009 s
```

## Test cases

The tests use `tests/sample_penguins.csv`, which has five rows. One Gentoo row has missing measurements. Five rows are extracted. Adelie on Torgersen averages 3.8 kg. The Gentoo row with missing measurements is rejected. Loading creates the expected columns, and the complete pipeline saves the three expected summary rows.

## Run without building (GHCR)

```bash
docker run --rm -v "$(pwd)/output:/app/output" ghcr.io/jill-l-2029/penguin-etl-pipeline:v1.1.0
```

## Configuration (optional MongoDB)

No configuration is needed for the sample run. To also load the summary into MongoDB Atlas, copy `.env.example` to `.env`, add your connection string, and run:

```bash
docker run --rm --env-file .env -v "$(pwd)/output:/app/output" penguin-etl
```

The summary is saved to the `penguin_summary` collection. Evidence of a run: [assets/mongodb-atlas.png](assets/mongodb-atlas.png)

## Credits

- Data: Palmer Penguins by Allison Horst, Alison Hill and Kristen Gorman (CC0). https://allisonhorst.github.io/palmerpenguins/
- Code: Jill Li, using pandas, pymongo and pytest.
- License: MIT (see `LICENSE`).
