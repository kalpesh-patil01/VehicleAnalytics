from django.urls import path

from .views import (
    VehicleEventListView,
    VehicleEventDetailView,
    AnalyticsSummaryView
)

urlpatterns = [

    path(
        "vehicle-events/",
        VehicleEventListView.as_view(),
        name="vehicle-events"
    ),

    path(
        "vehicle-events/<int:pk>/",
        VehicleEventDetailView.as_view(),
        name="vehicle-event-detail"
    ),

    path(
        "analytics/summary/",
        AnalyticsSummaryView.as_view(),
        name="analytics-summary"
    ),
]
