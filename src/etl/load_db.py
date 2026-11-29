"""Optional load stage: copy the outputs into a MongoDB database.

This runs in addition to the CSV files, and only when the MONGODB_URI
environment variable is set (for example, a free MongoDB Atlas cluster).
Credentials are never hard-coded: copy .env.example to .env, fill it in, and
pass it to Docker with --env-file .env.
"""

import os

import pandas as pd

DEFAULT_DB_NAME = "penguin_etl"
SUMMARY_COLLECTION = "penguin_summary"
CLEAN_COLLECTION = "penguins_clean"


def get_db_config() -> dict | None:
    """Read database settings from environment variables.

    Returns None when MONGODB_URI is not set, which means "skip the database".
    """
    uri = os.environ.get("MONGODB_URI", "").strip()
    if not uri:
        return None
    return {
        "uri": uri,
        "db_name": os.environ.get("MONGODB_DB", DEFAULT_DB_NAME).strip() or DEFAULT_DB_NAME,
    }


def to_documents(df: pd.DataFrame) -> list[dict]:
    """Convert a DataFrame to MongoDB documents, turning NaN into None (null)."""
    clean = df.astype(object).where(pd.notna(df), None)
    return clean.to_dict(orient="records")


def load_to_mongodb(results: dict, client, db_name: str = DEFAULT_DB_NAME) -> dict[str, int]:
    """Replace the contents of the summary and clean collections with this run's data.

    Existing documents are deleted first so re-running the pipeline does not
    create duplicates. `client` is a pymongo.MongoClient (or a test double).

    Returns the number of documents written to each collection.
    """
    db = client[db_name]
    counts = {}
    for collection_name, key in [(SUMMARY_COLLECTION, "summary"), (CLEAN_COLLECTION, "clean")]:
        collection = db[collection_name]
        collection.delete_many({})
        documents = to_documents(results[key])
        if documents:
            collection.insert_many(documents)
        counts[collection_name] = len(documents)
    return counts


def load_db_if_configured(results: dict) -> dict:
    """Load to MongoDB when MONGODB_URI is set; otherwise skip without error."""
    config = get_db_config()
    if config is None:
        return {"status": "skipped (MONGODB_URI not set)"}

    from pymongo import MongoClient  # imported here so CSV-only runs never need a connection

    client = MongoClient(config["uri"], serverSelectionTimeoutMS=10000)
    try:
        counts = load_to_mongodb(results, client, config["db_name"])
    finally:
        client.close()
    return {"status": "loaded", "database": config["db_name"], "documents": counts}
