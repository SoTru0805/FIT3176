from pymongo import MongoClient
from pprint import pprint

def show_databases():
    client = MongoClient('mongodb://localhost:27017/')  # Adjust as needed
    # List all databases
    databases = client.list_database_names()

    # Print the list of databases
    for db in databases:
        print(db)



def setup_database():
    # Connect to MongoDB
    client = MongoClient('mongodb://localhost:27017/')  # Adjust as needed
    
    # create a database called user_profiles
    db = client.user_profiles

    # add a collection called profiles
    profiles = db.profiles

    # delete all existing data in profiles if it exists (useful if you are running the code again)
    print("deleting all profiles (if any)")
    profiles.delete_many({})

    return profiles

def Task1(profiles):
    # Insert initial profiles
    profiles.insert_many([
        {"name": "Alice", "sex": "female", "gender": "woman", "age": 25},
        {"name": "Bob", "sex": "male", "gender": "man", "age": 30},
        {"name": "Charlie", "sex": "intersex", "gender": "non-binary", "age": 22}
    ])

    # Add more user profiles
    profiles.insert_many([
        {"name": "David", "sex": "male", "gender": "man", "age": 35},
        {"name": "Eve", "sex": "female", "gender": "woman", "age": 28},
        {"name": "Frank", "sex": "male", "gender": "prefer not to state", "age": 17}
    ])


def print_all(profiles):
    # Retrieve all profiles
    print("All Profiles:")
    all_profiles = profiles.find()
    
    # Print each profile. We are using 'pprint' for pretty print.
    for profile in all_profiles:
        pprint(profile)


def Task2(profiles):
    
    # print all profiles
    print_all(profiles)

    # Retrieve profiles with sex 'female'
    print("\nProfiles with sex 'female':")
    female_profiles = profiles.find({"sex": "female"})
    for profile in female_profiles:
        pprint(profile)

    # Retrieve profiles of users older than 25
    print("\nProfiles older than 25:")
    older_profiles = profiles.find({"age": {"$gt": 25}})
    for profile in older_profiles:
        pprint(profile)

def Task3(profiles):
    # Update a user's gender
    profiles.update_one({"name": "Alice"}, {"$set": {"gender": 'non-binary'}})

    # Add new fields: pronouns and chosen_name
    profiles.update_many({}, {"$set": {"pronouns": "", "chosen_name": ""}})

    # Update pronouns and chosen_name for Alice to "they/them" and "Ally"
    profiles.update_one({"name": "Alice"}, {"$set": {"pronouns": "they/them", "chosen_name": "Ally"}})
   	
    # Update pronouns and chosen_name for Bob to "he/him" and "Bobby"
    profiles.update_one({"name": "Bob"}, {"$set": {"pronouns": "he/him", "chosen_name": "Bobby"}})
    
    print_all(profiles)
    # Also, check the updated profiles in MongoDB Compass.
    
  

def Task4(profiles):
    # Delete Charlie's profile
    profiles.delete_one({"name": "Charlie"})

    # Delete all profiles with age under 18
    profiles.delete_many({"age": {"$lt": 18}})

    print_all(profiles)


def Task5(profiles):
    # Retrieve profiles of users who use they/them pronouns
    print("Profiles with they/them pronouns:")
    they_them_profiles = profiles.find({"pronouns": "they/them"})
    for profile in they_them_profiles:
        pprint(profile)

def Task6(profiles):
    # Insert a new profile with a non-binary gender option
    profiles.insert_one({"name": "Sam", "sex": "male", "gender": "agender", "age": 29, "pronouns": "they/them", "chosen_name": "Sammy"})
    print("Inserted new profile with non-binary gender option. Check the data in MongoDB Compass.")

def Task7(profiles):
    
    profiles.insert_many([{"name": "Jack", "sex": "male", "gender": "non-binary", "age": 35},
	{"name": "Dorothy", "sex": "female", "gender": "woman", "age": 30},
    {"name": "Simon", "sex": "male", "gender": "agender", "age": 32}])
    
    # update pronouns and chosen names if they don't already exist
    profiles.update_many({"pronouns": {"$exists": False}}, {"$set": {"pronouns": "TBC"}})
    profiles.update_many({"chosen_name": {"$exists": False}}, {"$set": {"chosen_name": "-"}})
    
    # update chosen names if they are empty strings
    profiles.update_many({"chosen_name": ""}, {"$set": {"chosen_name": "-"}})

def Task8(profiles):
  # Profiles where chosen name is set and gender is woman
    results = profiles.find({"chosen_name": {"$ne": "-"}, "gender": "woman"})
    print("Profiles where chosen name is set and gender is woman")
    for r in results:
        pprint(r)

    # Profiles where gender is not "woman" or "man" and pronouns are "TBC"
    results = profiles.find({"gender": {"$nin": ["woman", "man"]}, "pronouns": "TBC"})
    print("Profiles where gender is not woman or man and pronouns are TBC")
    for r in results:
        pprint(r)

def Task9(profiles):
    # Retrieve profiles of users aged between 30 and 40 who identify as non-binary
    print("Non-binary profiles aged between 30 and 40:")
    specific_profiles = profiles.find({"gender": "non-binary", "age": {"$gte": 30, "$lte": 40}})
    for profile in specific_profiles:
        pprint(profile)

def Task10(profiles):
    # Find the profiles to make sure the filter is correctly set
    filter = {
        "$or": [
            {"chosen_name": "-"},
            {"chosen_name": {"$exists": False}}
        ]
    }
    results = profiles.find(filter)
    for profile in results:
        pprint(profile)

    # Remove the profiles 
    profiles.update_many(filter,
        {
            "$unset": {"pronouns": ""}
        }
        )
    pprint("Removed pronouns for users who do not have a chosen name set.")



def Task11(profiles):
    # Insert a new profile with gender set to "gender fluid" and provide appropriate pronouns
    profiles.insert_one({"name": "Alex", "sex": "male", "gender": "gender fluid", "age": 27, "pronouns": "they/them", "chosen_name": "Lex"})
    print("Inserted new profile with gender fluid option. Check the data in MongoDB Compass.")

def Task12(profiles):
    profiles.update_one(
        {"name": "Alice"},
        {
            "$set": {
                "gender": "transgender man",
                "pronouns": "he/him"
            }
        }
    )
    print("Updated Alice's gender to man, and set pronoun to he/him.")

    results = profiles.find({"name": "Alice"})
    for r in results:
        pprint(r)
    
def Task13(profiles):
    # Retrieve all profiles and sort them by age in descending order
    print("Profiles sorted by age in descending order:")
    sorted_profiles = profiles.find().sort("age", -1)
    for profile in sorted_profiles:
        pprint(profile)

def main():
    profiles = setup_database()
    Task1(profiles)
    Task2(profiles)
    Task3(profiles)
    Task4(profiles)
    Task5(profiles)
    Task6(profiles)
    Task7(profiles)
    Task8(profiles)
    Task9(profiles)
    Task10(profiles)
    Task11(profiles)
    Task12(profiles)
    Task13(profiles)

if __name__ == "__main__":
    main()