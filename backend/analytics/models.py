from django.db import models

# Create your models here.


# Represents a single recorded vehicle event from the tracking pipeline
class VehicleEvent(models.Model):

    # ID assigned to the vehicle by the tracker across frames
    track_id = models.IntegerField()

    # Detected vehicle category (like car, truck, or bike), optional if unknown
    vehicle_type = models.CharField(
        max_length=50,
        null=True,
        blank=True
    )

    # Detected main color of the vehicle, optional if not classified
    vehicle_color = models.CharField(
        max_length=50,
        null=True,
        blank=True
    )

    # Type of event recorded, defaults to crossing a counting line
    event_type = models.CharField(
        max_length=50,
        default="line_crossing"
    )

    # Date and time when the event happened
    event_timestamp = models.DateTimeField()

    class Meta:
        # Connects this model directly to the existing PostgreSQL table
        db_table = "vehicle_events"
        # Tells Django not to create, alter, or drop this table during migrations
        managed = False

    def __str__(self):
        # Readable label shown in Django admin and shell logs
        return f"Vehicle {self.track_id}"
