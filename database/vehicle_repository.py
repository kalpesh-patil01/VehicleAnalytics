from database.db_connection import get_connection


# Saves a detected vehicle's tracking ID, type, and color into PostgreSQL
def save_vehicle_event(track_id, vehicle_type, vehicle_color):
    connection = get_connection()

    # Stop early if the database connection could not be opened
    if connection is None:
        return False

    try:
        # Open a cursor and insert the new vehicle row using safe placeholders
        with connection.cursor() as cursor:
            query = """
                INSERT INTO vehicle_events
                (track_id, vehicle_type, vehicle_color)
                VALUES (%s, %s, %s)
            """

            cursor.execute(
                query,
                (track_id, vehicle_type, vehicle_color)
            )

        # Save the insert permanently to the database
        connection.commit()
        return True

    except Exception as error:
        # Undo any partial changes if something goes wrong during insert
        connection.rollback()
        print("Error saving vehicle event:", error)
        return False

    finally:
        # Always close the connection when finished
        connection.close()
