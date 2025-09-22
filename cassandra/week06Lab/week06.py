from cassandra.cluster import Cluster
import json
import pandas as pd

def connect_to_cassandra():
    """
    Connect to the Cassandra cluster and return the session.
    """
    cluster = Cluster(['127.0.0.1'])
    session = cluster.connect()
    return session

def show_keyspace(session):
    """
    Display the existing keyspaces in the Cassandra cluster.
    """
    rows = session.execute("SELECT keyspace_name FROM system_schema.keyspaces")
    for row in rows:
        print(row.keyspace_name)
    
def task1(session):
    """
    Create keyspace and table for storing First Nations children data.
    """
    # Create keyspace if it does not exist
    session.execute("""
    CREATE KEYSPACE IF NOT EXISTS my_keyspace 
    WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1}
    """)
    
    # Set the keyspace
    session.set_keyspace('my_keyspace')
    
    # Drop the table if it exists to ensure a fresh copy is created
    session.execute("DROP TABLE IF EXISTS out_of_home_care")
    
    # Create the table
    session.execute("""
    CREATE TABLE IF NOT EXISTS out_of_home_care (
        year int PRIMARY KEY,
        fn_in_care int,
        fn_rate float,
        non_fn_in_care int,
        non_fn_rate float,
        fn_exited_care int,
        fn_returned_to_care int,
        fn_returned_rate float
    )
    """)
    print("Task 1: Table has been created.")
    results = session.execute("DESCRIBE TABLES")
    print_results(results)

def print_results(results):
    """
    Print the results of a Cassandra query in a tabular format using pandas.
    """
    columns = results.column_names
    
    data = []
    for row in results:
        data.append([getattr(row, col) for col in columns])
    
    df = pd.DataFrame(data, columns=columns)
    print(df)
    
    
def task2(session):
    """
    Insert data from FirstNationsChildren.json file into the out_of_home_care table.
    """
    with open('FirstNationsChildren.json') as f:
        data = json.load(f)

    for record in data:
        # Build the insert statement dynamically to skip missing fields
        columns = []
        values = []
        
        for field in ['year', 'fn_in_care', 'fn_rate', 'non_fn_in_care', 'non_fn_rate', 'fn_exited_care', 'fn_returned_to_care', 'fn_returned_rate']:
            if field in record:
                columns.append(field)
                values.append(record[field])
        
        query = f"INSERT INTO out_of_home_care ({', '.join(columns)}) VALUES ({', '.join(['%s'] * len(values))})"
        
        session.execute(query, values)
    print("Task 2: Data has been inserted.")
    
def task3(session):
    """
    Execute a query and display the results in a tabular format with shortened column names.
    """
    query = "SELECT * FROM out_of_home_care" 
    
    rows = session.execute(query)
    print_results(rows)
    
def task4(session, year, new_rate):
    """
    Update the fn_rate for a specific year.
    """
    query = "UPDATE out_of_home_care SET fn_rate = " + str(new_rate) +  " WHERE year = " + str(year)
    session.execute(query)
    print(f"Task 4: Data for year {year} has been updated.")

def task5(session, year):
    """
    Delete a record for a specific year from the out_of_home_care table.
    """
    query = "DELETE FROM out_of_home_care WHERE year = " + str(year)
    session.execute(query)
    print(f"Task 5: Data for year {year} has been deleted.")
    
def task6(session):
    """
    Retrieve the record for the year 2010
    """
    
    # Make sure in the right keyspace
    session.set_keyspace('my_keyspace')
    
    # Query for year 2010
    results = session.execute("""
        SELECT * FROM out_of_home_care WHERE year = 2010
        """)
    
    print ("Task 6: Retrieve the record for the year 2010")
    print_results(results)
   
def task7(session):
    """
    Retrieve records for the years 2010 and 2020
    1) Show that OR is not supported in Cassandra
    2) Use IN to get the same result
    3) Compare stats between 2010 and 2020 if both exist
    """
    session.set_keyspace('my_keyspace')
    
    print ("Task 7: Retrieve records for the years 2010 and 2020")
    try: 
        results = session.execute("""
            SELECT * FROM out_of_home_care 
            WHERE year = 2010 OR year = 2020
            """)
    except Exception as e:
        print("As expected, OR is not supported in Cassandra.")
        print(f"Driver message: {e}\n")
    
    print("Task 7: Using IN to retrieve 2010 and 2020")
    results = session.execute("""
        SELECT * FROM out_of_home_care 
        WHERE year IN (2010, 2020)
        """)
    print_results(results)
    
    # Build a small year -> row map for comparison
    rows = list(results) # results is a generator, we already printed via printed_results so re-run query if needed
    if not rows:
        print("No rows returned for years 2010 and 2020. Insert data first to compare.")
        return
    
    # If print_results consumed the iterator, run again to compare
    if len(rows) == 0: 
        rows = list(session.execute("""
            SELECT * FROM out_of_home_care 
            WHERE year IN (2010, 2020)
            """))
        
    data_by_year = {r.year: r for r in rows}
    
    y2010 = data_by_year.get(2010)
    y2020 = data_by_year.get(2020)
    
    if not y2010 or not y2020:
        missing = []
        if not y2010: missing.append("2010")
        if not y2020: missing.append("2020")
        print(f"Cannot compare: missing data for {', '.join(missing)}.")
        return
    
    # Helper to compare delta and direction
    def diff_str(a, b):  # compare 2010->2020 (b - a)
        if a is None or b is None:
            return "N/A (missing)"
        delta = b - a
        direction = "↑" if delta > 0 else ("↓" if delta < 0 else "–")
        return f"{a} → {b}  ({'+' if delta > 0 else ''}{delta} {direction})"

        print("\nTask 7: Comparison (2010 → 2020)")
        print(f"- First Nations in care (count):       {diff_str(y2010.fn_in_care, y2020.fn_in_care)}")
        print(f"- First Nations rate:                   {diff_str(y2010.fn_rate, y2020.fn_rate)}")
        print(f"- Non-First Nations in care (count):    {diff_str(y2010.non_fn_in_care, y2020.non_fn_in_care)}")
        print(f"- Non-First Nations rate:               {diff_str(y2010.non_fn_rate, y2020.non_fn_rate)}")
        print(f"- First Nations exited care (count):    {diff_str(y2010.fn_exited_care, y2020.fn_exited_care)}")
        print(f"- First Nations returned to care count: {diff_str(y2010.fn_returned_to_care, y2020.fn_returned_to_care)}")
        print(f"- First Nations returned rate:          {diff_str(y2010.fn_returned_rate, y2020.fn_returned_rate)}")

        print("\nInterpretation:")
        print("• If rates decreased (↓), that suggests improvement in that metric.")
        print("• If returned-to-care rate decreased (↓), it may indicate better stability after exit.")
        print("• If counts changed while rates moved differently, population size or recording may differ year-to-year.")

    
def main():
    session = connect_to_cassandra()
    show_keyspace(session)
    task1(session)
    task2(session)
    task3(session)
    task4(session, 2018, 45.5)
    task5(session, 2015)
    task6(session)
    task7(session)
    

if __name__ == "__main__":
    main()
