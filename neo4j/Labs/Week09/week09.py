from neo4j import GraphDatabase

# Neo4j connection details
uri = "bolt://localhost:7687"
username = ""  # Provide actual username if set
password = ""  # Provide actual password if set
driver = GraphDatabase.driver(uri, auth=(username, password))

def close_driver(driver):
    driver.close()

def delete_all_nodes(driver):
    with driver.session() as session:
        session.run("MATCH (n) DETACH DELETE n")

def create_example_graph(driver):
    with driver.session() as session:
        session.run("CREATE (c:Country {code: 'AUS', name: 'Australia'})")
        session.run("CREATE (c:Country {code: 'USA', name: 'United States'})")
        session.run("CREATE (y:Year {year: 2000})")
        session.run("CREATE (y:Year {year: 2001})")
        session.run("MATCH (c:Country {code: 'AUS'}), (y:Year {year: 2000}) CREATE (c)-[:HAS_GENDER_PAY_GAP {gap: 17.2}]->(y)")

def extract_data(driver):
    with driver.session() as session:
        result = session.run("""
            MATCH (c:Country {code: 'AUS'})-[r:HAS_GENDER_PAY_GAP]->(y:Year {year: 2000})
            RETURN c.name AS Country, y.year AS Year, r.gap AS GenderPayGap
        """)
        for record in result:
            print(f"Country: {record['Country']}, Year: {record['Year']}, Gender Pay Gap: {record['GenderPayGap']}%")

delete_all_nodes(driver)
create_example_graph(driver)
extract_data(driver)
close_driver(driver)

print("Neo4j graph database has been populated with the example data and extracted data has been printed.")