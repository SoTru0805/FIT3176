import json
from pymongo import MongoClient
from pprint import pprint
from typing import Iterable

# ---- Connection ----
# If you're using Docker with -p 27017:27017, localhost:27017 is correct.
# If you changed port/host, update the URI below.
client = MongoClient("mongodb://localhost:27017/")

# ---- DB & Collection Handles ----
db = client["Week05"]
collection = db["mental_illness"]

def insert_records_from_json(collection_name: str, json_file: str) -> None:
    """
    Drops the target collection and re-creates it by bulk-inserting
    records from a JSON file. Expects an array of JSON objects, or a single object.
    """
    # Drop the collection if it exists (this also drops existing indexes)
    db.drop_collection(collection_name)

    # Load JSON data
    with open(json_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Normalize to list
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list):
        raise ValueError("The JSON file must contain an array of records or a single JSON object.")

    # Insert
    if data:
        db[collection_name].insert_many(data)
    print(f"Inserted {len(data)} records into '{collection_name}'.")

def recreate_collection() -> None:
    insert_records_from_json("mental_illness", "mental_illness_data.json")

def print_all(results: Iterable[dict]) -> None:
    for result in results:
        pprint(result)

def main() -> None:
    # ---------- ONE-TIME LOAD ----------
    # 1) Run the script once with the next line UNCOMMENTED to create the collection.
    # 2) After verifying in MongoDB Compass, COMMENT IT OUT to avoid recreating on every run.
    recreate_collection()   # <-- COMMENT THIS OUT AFTER THE FIRST SUCCESSFUL RUN

    # Example sanity checks (safe to keep)
    print("Database names:", client.list_database_names())
    print("Collections in Week05:", db.list_collection_names())
    print("Document count:", collection.count_documents({}))

    # Peek at a few docs
    sample = collection.find().limit(3)
    print_all(sample)

if __name__ == "__main__":
    main()
