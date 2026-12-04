import psycopg

# Connection details for the local PostgreSQL database
DB_CONFIG = {
    "dbname": "vehicle_analytics",
    "user": "postgres",
    "password": "Kalpesh@#1208",
    "host": "localhost",
    "port": 5432
}


# Opens and returns a new PostgreSQL connection, or None if it fails
def get_connection():
    try:
        connection = psycopg.connect(**DB_CONFIG)
        return connection

    except psycopg.Error as error:
        print("Database connection failed:", error)
        return None
