from rest_framework import generics
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import VehicleEvent
from .serializers import VehicleEventSerializer


# Returns a list of all saved vehicle events, newest ones first
class VehicleEventListView(generics.ListAPIView):

    # Fetch all records ordered from latest event time to oldest
    queryset = VehicleEvent.objects.all().order_by(
        "-event_timestamp"
    )

    # Convert model rows into JSON format using this serializer
    serializer_class = VehicleEventSerializer


# Returns details for a single vehicle event by its ID
class VehicleEventDetailView(generics.RetrieveAPIView):

    # Look up items from all VehicleEvent rows
    queryset = VehicleEvent.objects.all()

    # Format the single record using VehicleEventSerializer
    serializer_class = VehicleEventSerializer


# Returns overall counts of vehicles broken down by type
class AnalyticsSummaryView(APIView):

    # Handles GET requests to /api/summary/ (or similar route)
    def get(self, request):

        events = VehicleEvent.objects.all()

        # Count total vehicles and each vehicle category ignoring upper/lower case
        summary = {
            "total_vehicles": events.count(),
            "cars": events.filter(
                vehicle_type__iexact="car"
            ).count(),
            "motorcycles": events.filter(
                vehicle_type__iexact="motorcycle"
            ).count(),
            "buses": events.filter(
                vehicle_type__iexact="bus"
            ).count(),
            "trucks": events.filter(
                vehicle_type__iexact="truck"
            ).count(),
        }

        return Response(summary)
