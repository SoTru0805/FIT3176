from pymongo import MongoClient
from pprint import pprint

def show_databases():
    client = MongoClient('mongodb://localhost:27017/')
    for db in client.list_database_names():
        pprint(db)

def setup_database():
    client = MongoClient('mongodb://localhost:27017/')
    db = client.user_profiles
    profiles = db.profiles

    print("deleting all profiles (if any)")
    profiles.delete_many({})

    profiles.insert_one({"name": "Alpha"})
    return profiles

if __name__ == "__main__":
    show_databases()
    setup_database()
