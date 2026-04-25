from django.urls import path
from .views import health_check, get_coords, route_api

urlpatterns = [
    path('health/', health_check),
    path('coords/', get_coords),
    path('route/', route_api),
]