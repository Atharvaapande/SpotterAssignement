from django.urls import path
from .views import analyze_routes, geocode_view, health_check

urlpatterns = [
    path("health/", health_check, name="health-check"),
    path("geocode/", geocode_view, name="geocode"),
    path("routes/analyze/", analyze_routes, name="analyze-routes"),
]
