#### DO NOT IMPORT ANY OTHER LIBRARIES
import json
from datetime import datetime, timedelta
from pymongo import MongoClient, GEOSPHERE
from pprint import pprint
#### DO NOT IMPORT ANY OTHER LIBRARIES

client = MongoClient('mongodb://localhost:27017/')
db = client['airbnb']
collection = db['listings']


'''
Task 1: Recreate collection: This function must delete the listings collection (if exists), including dropping any indexes. 
Then, it should repopulate it as described in assignment requirements and create any indexes that are required.
'''
def recreate_collection():
    # Drop collection (also drops all indexes)
    collection.drop()

    # Helpers 
    def _is_null(x): 
        # Clarified: treat None or whitespace-only strings as "null"
        return x is None or (isinstance(x, str) and x.strip() == '') 

    def _as_int(x): 
        # Restored proper int conversion (was missing / misnamed before)
        if _is_null(x): 
            return None
        try:
            return int(x)
        except (ValueError, TypeError):
            try:
                return int(float(str(x).replace(",", "")))  # allow "123.0" or "1,234"
            except Exception:
                return None

    def _as_float(x): 
        # Unified float conversion (your _to_float had wrong name)
        if _is_null(x): 
            return None
        if isinstance(x, str):
            x = x.strip().replace("$", "").replace(",", "")
        try:
            return float(x)
        except (ValueError, TypeError):
            return None

    def _as_bool(x):
        # Fixed incorrect call `_is_null(x, bool)` in your version
        if isinstance(x, bool):
            return x
        if _is_null(x):
            return None
        s = str(x).strip().lower()
        if s in ['t', 'true', '1', 'y', 'yes']:
            return True
        elif s in ['f', 'false', '0', 'n', 'no']:
            return False
        else:
            return None

    def _as_host_joined_datetime(x):
        # Convert the host 'joined' date into a Python datetime object.
        # Rules:
        # - Must ALWAYS exist.
        # - If missing or null, set default: 01-Aug-2025 00:00:00.
        # - Otherwise, try common formats.
        DEFAULT = datetime(2025, 8, 1, 0, 0, 0) # required default
        if _is_null(x):
            return DEFAULT
        s = str(x).strip()
        fmts = [
            "%Y-%m-%dT%H:%M:%S.%fZ",   # e.g. "2009-09-16T00:00:00.000Z"
            "%Y-%m-%dT%H:%M:%S.%f",    # e.g. "2009-09-16T00:00:00.000"
            "%Y-%m-%dT%H:%M:%S",       # e.g. "2009-09-16T00:00:00"
            "%Y-%m-%d",                # e.g. "2009-09-16"
            "%d-%b-%Y %H:%M:%S",       # e.g. "10-Jun-2013 00:00:00"
        ]
        for f in fmts:
            try:
                return datetime.strptime(s, f)
            except Exception:
                pass
        try:
            return datetime.fromisoformat(s)  # last resort
        except Exception:
            return DEFAULT

    def _geo_point(lon, lat): 
        # [MOVED] Was incorrectly nested inside _as_host_joined_datetime before
        # Create a GeoJSON Point object from longitude and latitude.
        lon_f = _as_float(lon)
        lat_f = _as_float(lat)  
        if lon_f is None or lat_f is None:
            return None
        return {"type": "Point", "coordinates": [lon_f, lat_f]} # GeoJSON requires [lon, lat]

    # Loader (handles JSON array OR JSON-Lines)
    def _load_records(path):
        # Loader handles both standard JSON arrays and line-delimited JSON
        with open(path, "r", encoding="utf-8") as f:
            pos = f.tell()
            first = None
            while True:
                ch = f.read(1)
                if not ch: break
                if not ch.isspace():
                    first = ch
                    break
            f.seek(pos)
            if first == "[":
                data = json.load(f)
                if isinstance(data, list): return data
                if isinstance(data, dict):
                    for v in data.values():
                        if isinstance(v, list): return v
                    return []
                return []
            else:
                recs = []
                for line in f:
                    line = line.strip()
                    if not line: continue
                    try:
                        recs.append(json.loads(line))
                    except Exception:
                        continue
                return recs

    # Load and transform data 
    raw = _load_records("listings.json") # open dataset
    docs = [] # list of documents to insert

    for r in raw:
        doc = {} # new MongoDB document

        # Basic listing info
        v = _as_int(r.get("id"))
        if v is not None: 
            doc["listing_id"] = v

        v = r.get("listing_url")
        if not _is_null(v): 
            doc["listing_url"] = v 

        v = r.get("name")
        if not _is_null(v):
            doc["name"] = v

        v = r.get("description")
        if not _is_null(v):
            doc["description"] = v

        # Neighbourhood info (prefer 'neighbourhood')
        neigh = r.get("neighbourhood")
        if _is_null(neigh):
            neigh = r.get("neighbourhood_cleansed")
        if not _is_null(neigh):
            doc["neighbourhood"] = neigh  

        # Capacity & price
        v = _as_int(r.get("accommodates"))
        if v is not None:
            doc["accommodates"] = v

        v = _as_float(r.get("price"))
        if v is not None:
            doc["price"] = v

        v = _as_int(r.get("minimum_nights"))
        if v is not None:
            doc["minimum_nights"] = v

        v = _as_bool(r.get("has_availability"))
        if v is not None:
            doc["has_availability"] = v

        # Location info (GeoJSON)
        gp = _geo_point(r.get("longitude"), r.get("latitude"))
        if gp is not None:
            doc["location"] = gp

        # Host sub-doc
        host = {}
        v = _as_int(r.get("host_id"))
        if v is not None:
            host["id"] = v  # must be "id", not "host_id"

        v = r.get("host_url")
        if not _is_null(v):
            host["url"] = v

        v = r.get("host_name")
        if not _is_null(v):
            host["name"] = v

        v = _as_bool(r.get("host_is_superhost"))
        if v is not None:
            host["is_superhost"] = v

        joined_raw = r.get("host_joined") # dataset uses host_joined
        if _is_null(joined_raw):
            joined_raw = r.get("host_since") # fallback
        host["joined"] = _as_host_joined_datetime(joined_raw)

        doc["host"] = host # always present

        # Review sub-doc
        review = {}
        v = _as_int(r.get("number_of_reviews"))
        if v is not None:
            review["total_reviews"] = v # must be int, not float

        v = _as_float(r.get("review_scores_accuracy"))
        if v is not None:
            review["accuracy"] = v  

        v = _as_float(r.get("review_scores_cleanliness"))
        if v is not None:
            review["cleanliness"] = v

        v = _as_float(r.get("review_scores_checkin"))
        if v is not None:
            review["checkin"] = v

        v = _as_float(r.get("review_scores_communication"))
        if v is not None:
            review["communication"] = v

        v = _as_float(r.get("review_scores_location"))
        if v is not None:
            review["location"] = v

        if review: 
            doc["review"] = review

        docs.append(doc) # add document to list

    # Insert into MongoDB and create index
    if docs:
        collection.insert_many(docs) 

    collection.create_index([("location", GEOSPHERE)]) # required geospatial index


def task2(yr, now_dt=None):
    # Added allow fixed "now" for reproducibility (e.g., 2025-08-31 18:00:00).
    # If not provided, fall back to datetime.now() as usual.
    if now_dt is None:
        now_dt = datetime.now()

    # Added precise calendar-year subtraction (NOT 365*yr days).
    # This mirrors “joined more than X years ago” using the same month/day/time.
    def _minus_years(dt, years):
        # NOTE: The spec says the query won't be executed on Feb 29,
        # so we can safely use same day-of-month; still guard 29->28 just in case.
        try:
            return dt.replace(year=dt.year - years)
        except ValueError:
            # e.g., Feb 29 -> Feb 28 in non-leap years
            if dt.month == 2 and dt.day == 29:
                return dt.replace(year=dt.year - years, day=28)
            # any other unexpected case: fallback to one day earlier
            return (dt.replace(day=1) - timedelta(days=1)).replace(year=dt.year - years)

    # compute the two cutoffs using calendar-accurate subtraction
    # "more than yr years ago" -> earlier than cutoff_delete
    cutoff_delete = _minus_years(now_dt, yr)
    
    # "more than floor(yr/2) years but not more than yr years ago"
    cutoff_mark   = _minus_years(now_dt, yr // 2)

    # Step 1: aggregate per host to get earliest joined and total reviews across ALL their listings 
    # earliest_joined = min(host.joined)
    # sum_reviews     = sum(ifNull(review.total_reviews, 0))
    pipeline = [
        {
            "$project": {
                "host_id": "$host.id",
                "joined": "$host.joined",
                "total_reviews": { "$ifNull": ["$review.total_reviews", 0] }
            }
        },
        {
            "$group": {
                "_id": "$host_id",
                "earliest_joined": { "$min": "$joined" },
                "sum_reviews": { "$sum": "$total_reviews" }
            }
        }
    ]
    host_stats = list(collection.aggregate(pipeline))

    # Step 2: split hosts into two sets (DELETE vs MARK) based on cut-offs and zero-review condition 
    delete_host_ids = []   # hosts joined > yr years ago AND no reviews across any listing
    mark_host_ids   = []   # hosts joined in (floor(yr/2), yr] years ago AND no reviews

    for h in host_stats:
        host_id = h["_id"]
        earliest = h["earliest_joined"]
        total_rev = h["sum_reviews"]  # numeric sum of total_reviews across listings

        if total_rev == 0:
            # no reviews on ANY listing
            if earliest < cutoff_delete:  
                delete_host_ids.append(host_id)
            elif (earliest >= cutoff_delete) and (earliest < cutoff_mark):
                mark_host_ids.append(host_id)
            # else: joined too recent -> ignore for Task 2

    # Step 3: execute the modifications on listings 
    # Delete ALL listings of hosts in delete_host_ids
    deleted_count = 0
    if delete_host_ids:
        res_del = collection.delete_many({"host.id": {"$in": delete_host_ids}})
        deleted_count = res_del.deleted_count

    # Mark ALL listings of hosts in mark_host_ids with to_be_deleted = True
    marked_count = 0
    if mark_host_ids:
        res_mark = collection.update_many(
            {"host.id": {"$in": mark_host_ids}},
            {"$set": {"to_be_deleted": True}}
        )
        marked_count = res_mark.modified_count

    # Step 4: print counts exactly in the required format 
    print(f"Number of deleted listings: {deleted_count}") # in x variable
    print(f"Number of to_be_deleted listings: {marked_count}") # in y variable



# Task 3: Identify Top Hosts
def task3(n):
    # STEP 1. Mark Guest Favourite listings
    # Build an expression to calculate the aggregate review score:
    # accuracy + cleanliness + checkin + communication + location
    agg_expr = {
        "$add": [
            {"$ifNull": ["$review.accuracy", 0]},        # use 0 if missing
            {"$ifNull": ["$review.cleanliness", 0]},
            {"$ifNull": ["$review.checkin", 0]},
            {"$ifNull": ["$review.communication", 0]},
            {"$ifNull": ["$review.location", 0]}
        ]
    }

    # Define filter for "guest favourite" listings:
    # total_reviews >= 100  AND (aggregate score > 20)
    gf_filter = {
        "$expr": {
            "$and": [
                {"$gte": [{"$ifNull": ["$review.total_reviews", 0]}, 100]},
                {"$gt": [agg_expr, 20]}
            ]
        }
    }

    # Update all listings that satisfy the filter → mark them as guest favourite
    collection.update_many(gf_filter, {"$set": {"is_guest_favorite": True}})

    # Count how many guest favourite listings exist (required output line)
    gf_count = collection.count_documents({"is_guest_favorite": True})

    # STEP 2. Compute listing score for each listing
    # Rule:
    # - guest favourite → +2
    # - normal (has ≥1 review but not guest fav) → +1
    # - no reviews (missing or 0) → -1
    listing_score_expr = {
        "$switch": {
            "branches": [
                {   # branch 1: listing has ≥1 review
                    "case": {"$gte": [{"$ifNull": ["$review.total_reviews", 0]}, 1]},
                    "then": {
                        "$cond": [ {"$eq": ["$is_guest_favorite", True]}, 2, 1 ]
                    }
                }
            ],
            "default": -1  # otherwise → no reviews
        }
    }

    # STEP 3. Aggregate scores per host (and sort properly)
    pipeline = [
        {   # project host id, name, and computed listing score
            "$project": {
                "host_id": "$host.id",
                "host_name": {"$ifNull": ["$host.name", "Unknown"]},
                "listing_score": listing_score_expr
            }
        },
        {   # group by host id → sum all their listing scores
            "$group": {
                "_id": "$host_id",
                "host_name": {"$first": "$host_name"},
                "score": {"$sum": "$listing_score"}
            }
        },
        {   # sort by score desc, then name asc (tie-breaker)
            "$sort": {"score": -1, "host_name": 1}
        }
    ]

    host_scores = list(collection.aggregate(pipeline))

    # STEP 4. Select top-n hosts (include ties at cutoff)
    top_to_print = []
    if host_scores:
        if n >= len(host_scores):
            top_to_print = host_scores  # n larger than available → print all
        else:
            cutoff_score = host_scores[n-1]["score"]  # the nth host’s score
            for h in host_scores:
                if h["score"] >= cutoff_score:
                    top_to_print.append(h)
                else:
                    break  # already sorted; stop when below cutoff

    # STEP 5. Print output in EXACT required format
    print(f"Number of Guest Favourite Listings: {gf_count}")
    for h in top_to_print:
        print(f"Name: {h['host_name']}, listing score: {h['score']}")


# Task 4: Find the Best Listing and Nearby Listings
def task4(city, x):
    #  Step 1: find the best listing in the given city 
    # Filter by neighbourhood/city (depending on dataset schema)
    city_filter = {"$or": [{"city": city}, {"neighbourhood": city}]}

    # Pipeline to pick the "best" listing with tie-breaking rules
    best_pipeline = [
        {"$match": city_filter},
        {"$project": {
            "listing_id": 1,
            "listing_url": 1,
            "neighbourhood": 1,
            "price": 1,
            "location": 1,
            "host_name": "$host.name",
            "review_total": {"$ifNull": ["$review.total_reviews", 0]},
            "agg_score": {
                "$add": [
                    {"$ifNull": ["$review.accuracy", 0]},
                    {"$ifNull": ["$review.cleanliness", 0]},
                    {"$ifNull": ["$review.checkin", 0]},
                    {"$ifNull": ["$review.communication", 0]},
                    {"$ifNull": ["$review.location", 0]}
                ]
            }
        }},
        {"$sort": {
            "agg_score": -1,        # 1. highest aggregate
            "review_total": -1,     # 2. most reviews
            "price": 1,             # 3. lowest price
            "listing_id": 1         # 4. lowest ID
        }},
        {"$limit": 1}
    ]

    best_doc = list(collection.aggregate(best_pipeline))
    if not best_doc:
        return  # no listing found in this city

    best = best_doc[0]
    best_id = best.get("listing_id")
    best_price = best.get("price", 0.0)
    best_point = best.get("location")

    #  Step 2: find 5 nearest neighbours
    price_min = max(0, best_price - x)
    price_max = best_price + x

    neighbours_filter = {
        "$and": [
            city_filter,
            {"listing_id": {"$ne": best_id}},  # exclude the best itself
            {"price": {"$gte": price_min, "$lte": price_max}},
            {"location": {"$nearSphere": {"$geometry": best_point}}}
        ]
    }

    # We also want to compute distance (in meters). Use $geoNear aggregation.
    neighbours_pipeline = [
        {
            "$geoNear": {
                "near": best_point,
                "distanceField": "dist.calculated",   # will store computed distance
                "spherical": True,
                "query": {
                    "listing_id": {"$ne": best_id},
                    "price": {"$gte": price_min, "$lte": price_max}
                }
            }
        },
        {"$limit": 5},  # only 5 nearest
        {"$project": {
            "listing_id": 1,
            "host_name": "$host.name",
            "price": 1,
            "neighbourhood": 1,
            "dist": "$dist.calculated"
        }}
    ]

    neighbours = list(collection.aggregate(neighbours_pipeline))

    #  Step 3: print in required format
    print("Best listing:")
    print(f"Listing ID: {best.get('listing_id')}, Host Name: {best.get('host_name')}, "
          f"Price: {best.get('price')}, Neighbourhood: {best.get('neighbourhood')}, "
          f"Listing URL: {best.get('listing_url')}")

    print("Top-5 Listings:")
    for d in neighbours:
        print(f"Listing ID: {d.get('listing_id')}, Host Name: {d.get('host_name')}, "
              f"Price: {d.get('price')}, Distance: {d.get('dist')}, "
              f"Neighbourhood: {d.get('neighbourhood')}")


# Call tasks
if __name__ == "__main__":
    #  Run Task 1 once to build a clean collection 
    recreate_collection()  # drop, clean, and re-insert all listings
    print("Task 1 completed: Collection recreated.")
    # Debug check: show how many docs are inserted
    print("Inserted docs:", collection.count_documents({}))
    # Debug check: show the names of all indexes (should include 'location_2dsphere')
    print("Indexes:", [ix["name"] for ix in collection.list_indexes()])
    
    #  Prepare fixed time for Task 2 reproducibility
    # The assignment transcript expects all Task 2 runs to anchor to 31-Aug-2025 18:00:00
    fixed_now = datetime(2025, 8, 31, 18, 0, 0)
    print("Script run at time:", fixed_now.strftime("%Y-%m-%d %H:%M:%S"))

    #  Loop Task 2 for yr = 2..10 
    for Y in range(2, 11):
        # Print header line to match expected output
        print(f"--- Task 2 with yr={Y} ---")
        # Reset dataset before each run so deletions/updates don't affect later counts
        recreate_collection()
        # Run Task 2 with the fixed anchor time
        task2(Y, now_dt=fixed_now)
        print()  # blank line between runs (matches sample transcript)
    
    #  Loop Task 3 for n = 1..11 
    for N in range(1, 12):  # will run n = 1, 2, ..., 11
        # Print header line exactly as required
        print(f"--- Task 3 with n={N} ---")
        # Call Task 3 to compute and print guest favourite count + top-n hosts (ties included)
        task3(N)
        print()  # blank line between blocks (matches sample transcript)

    #  Run Task 4 once 
    # Find the best listing in Melbourne and its top-5 nearby listings within ±20 price range
    task4("Melbourne", 20)
