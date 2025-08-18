from cassandra.cluster import Cluster

def show_keyspaces():
    cluster = Cluster(['127.0.0.1'])
    session = cluster.connect()
    rows = session.execute("SELECT * FROM system_schema.keyspaces;")
    print("Keyspaces:")
    for row in rows:
        print(row.keyspace_name)

if __name__ == "__main__":
    show_keyspaces()

