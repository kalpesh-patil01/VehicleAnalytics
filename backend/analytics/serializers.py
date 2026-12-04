from rest_framework import serializers
from .models import VehicleEvent


class VehicleEventSerializer(serializers.ModelSerializer):

    class Meta:
        model = VehicleEvent
        fields = "__all__"
