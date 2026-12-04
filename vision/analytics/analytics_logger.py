import csv
import os
from datetime import datetime


# Writes vehicle count snapshots to a CSV file over time
class AnalyticsLogger:

    def __init__(self, file_path="data/vehicle_analytics.csv"):

        self.file_path = file_path

        # Make sure the output folder exists before creating the CSV file
        os.makedirs(
            os.path.dirname(file_path),
            exist_ok=True
        )

        # Create CSV file if it doesn't exist and add column headers
        if not os.path.exists(self.file_path):

            with open(self.file_path, "w", newline="") as file:

                writer = csv.writer(file)

                writer.writerow([
                    "timestamp",
                    "total_vehicles"
                ])

    # Appends one row with the current time and total vehicle count
    def log(self, total_vehicles):

        with open(self.file_path, "a", newline="") as file:

            writer = csv.writer(file)

            writer.writerow([
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                total_vehicles
            ])
