import json
import time
from pymongo import MongoClient
from pprint import pprint

# Connect to the MongoDB server
client = MongoClient('mongodb://localhost:27017/')  # Adjust the connection string as needed
# Define database name and collection names
db = client['Week05']
collection = db['mental_illness']

def insert_records_from_json(collection_name, json_file):
    # Access the specified collection
    collection = db[collection_name]
    
    # Drop the collection if it already exists
    db.drop_collection(collection_name)

    # Load JSON data from the file
    with open(json_file, 'r') as file:
        data = json.load(file)

    # Ensure the data is a list of records
    if isinstance(data, dict):
        data = [data]

    # Insert records into the collection
    if isinstance(data, list):
        collection.insert_many(data)
    else:
        raise ValueError("The JSON file must contain a list of records.")

    print(f"Inserted {len(data)} records into the '{collection_name}' collection.")

def recreate_collection():
    insert_records_from_json('mental_illness', 'mental_illness_data.json')
    
    
    
    #Task 1: Total Population by Year
# def task1():
#     pipeline = [
#         # Ensure numeric types even if JSON stored them as strings
#         {"$addFields": {
#             "year_num": {
#                 "$cond": [
#                     {"$in": [{"$type": "$year"}, ["int", "long", "double", "decimal"]]},
#                     "$year",
#                     {"$toInt": "$year"}
#                 ]
#             },
#             "population_num": {
#                 "$cond": [
#                     {"$in": [{"$type": "$population"}, ["int", "long", "double", "decimal"]]},
#                     "$population",
#                     {"$toLong": "$population"}
#                 ]
#             }
#         }},
#         {"$match": {"year_num": {"$gte": 2009, "$lte": 2019}}},
#         {"$group": {
#             "_id": "$year_num",
#             "total_population": {"$sum": "$population_num"}
#         }},
#         {"$sort": {"_id": 1}},
#         {"$project": {
#             "_id": 0,
#             "year": "$_id",
#             "total_population": 1
#         }}
#     ]
#     results = collection.aggregate(pipeline)
#     print_all(results)
    
def Task1():
    pipeline = [
        {"$match": {"year": {"$gte": 2009, "$lte": 2019}}},
        {"$group": {"_id": "$year", "total_population": {"$sum": "$population"}}},
        {"$sort": {"_id": 1}},
        {"$project": {"_id": 0, "year": "$_id", "total_population": 1}}
    ]
    results = collection.aggregate(pipeline)
    print_all(results)
    
def Task2():
    pipeline = [
        #1) Restrict to 5 countries 
        {"$match": {
            "country": {"$in": ["Australia", "New Zealand", "India", "China", "Singapore"]} 
        }},
        
        #2) Group by country and take average
        {"$group": {
            "_id": "$country",
            "avg_male_depression" : {"$avg": "$depression_rate.males"},
            "avg_female_depression" : {"$avg": "$depression_rate.females"}
        }},
        {"$project": {
            "_id": 1,
            "avg_male_depression": 1,
            "avg_female_depression": 1
        }}
        
    ]
    results = collection.aggregate(pipeline)
    print_all(results)

def Task3():
    pipeline = [
        #Average by country
        {"$group": {
            "_id": "$country",
            "avg_female_depression" : {"$avg": "$depression_rate.females"}
        }
        },
        #pick the top 5 highest averages        
         {"$sort": {"avg_female_depression": -1}},
         {"$limit": 5},
         
        # Display them in ascending order as required
        {"$sort": {"avg_female_depression": 1}}         
    ]
    results = collection.aggregate(pipeline)
    print_all(results)
    
    
def Task4():
    pipeline = [ 
        #only consider docs that have value present
        {"$match": {
            "female_depression": {"$ne": None},
            "male_depression": {"$ne": None}
        }},
        
        #Average by country
        {"$group": {
            "_id": "$country",
            "avg_female_depression" : {"$avg": "$depression_rate.females"}
        }},
        
        #Find Difference
        {"$project": {
            "_id": 1,
            "avg_female_depression": 1,
            "avg_male_depression": 1,
            "difference": {"$subtract": ["$avg_female_depression", "$avg_male_depression"]}
        }},
        
        #sorting by difference descending
        {"$sort": {"difference": -1}}      
        ]
    results = collection.aggregate(pipeline)
    print_all(results)
        



def print_all(results):
    for result in results:
        pprint(result)
        
def main():
    recreate_collection()
    Task1()
    
    print("Task 2: Average Depression Rate by Sex")
    Task2()
    
    print("Task 3: Top 5 Countries with Highest Depression Rates for Females")
    Task3()

    print("Task 4: Difference in Depression Rates by Sex")
    Task4()
    
if __name__ == "__main__":
    main()