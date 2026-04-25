from django.urls import path
from .views import health_check, get_coords

urlpatterns = [
    path('health/', health_check),
    path('coords/', get_coords),
]