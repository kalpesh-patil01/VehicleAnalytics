class LineCounter:

    def __init__(self, line_y=300):

        self.line_y = line_y

        # Store previous vehicle positions
        self.previous_positions = {}

        # Store already counted vehicle IDs
        self.counted_ids = set()

        # Total vehicle count
        self.total_count = 0

    def update(self, tracks):

        for track in tracks:

            x1, y1, x2, y2, track_id = track[:5]

            track_id = int(track_id)

            # Calculate vehicle center
            center_y = int((y1 + y2) / 2)

            # Check previous vehicle position
            if track_id in self.previous_positions:

                previous_y = self.previous_positions[track_id]

                # Detect line crossing
                crossed = (
                    previous_y < self.line_y <= center_y
                    or
                    previous_y > self.line_y >= center_y
                )

                # Count vehicle only once
                if crossed and track_id not in self.counted_ids:

                    self.total_count += 1

                    self.counted_ids.add(track_id)

                    print(
                        f"Vehicle ID: {track_id}, "
                        f"Total Count: {self.total_count}"
                    )

            # Update previous position
            self.previous_positions[track_id] = center_y

        return self.total_count
