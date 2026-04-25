from rest_framework.decorators import api_view
from rest_framework.response import Response
import os
import requests
from dotenv import load_dotenv

load_dotenv()

ORS_API_KEY = os.getenv("ORS_API_KEY")

def get_coordinates(city_name):
    url = "https://api.openrouteservice.org/geocode/search"

    params = {
        "api_key": ORS_API_KEY,
        "text": city_name,
        "size": 1
    }

    response = requests.get(url, params=params)
    data = response.json()

    if "features" not in data or len(data["features"]) == 0:
        return None

    coords = data["features"][0]["geometry"]["coordinates"]

    return {
        "lng": coords[0],
        "lat": coords[1]
    }

def get_route(start_coords, end_coords):
    url = "https://api.openrouteservice.org/v2/directions/driving-car"

    headers = {
        "Authorization": ORS_API_KEY,
        "Content-Type": "application/json"
    }

    body = {
        "coordinates": [
            [start_coords["lng"], start_coords["lat"]],
            [end_coords["lng"], end_coords["lat"]]
        ]
    }

    response = requests.post(url, json=body, headers=headers)
    data = response.json()

    if "routes" not in data:
        return None

    route = data["routes"][0]

    return {
        "geometry": route["geometry"],  # encoded polyline
        "distance_meters": route["summary"]["distance"],
        "duration_seconds": route["summary"]["duration"]
    }

@api_view(['GET'])
def health_check(request):
    return Response({"status": "API is working"})

@api_view(['GET'])
def get_coords(request):
    city = request.GET.get("city")

    coords = get_coordinates(city)

    if not coords:
        return Response({"error": "City not found"}, status=400)

    return Response(coords)

@api_view(['GET'])
def route_api(request):
    start = request.GET.get("start")
    end = request.GET.get("end")

    if not start or not end:
        return Response({"error": "start and end are required"}, status=400)

    start_coords = get_coordinates(start)
    end_coords = get_coordinates(end)

    if not start_coords or not end_coords:
        return Response({"error": "Invalid locations"}, status=400)

    route = get_route(start_coords, end_coords)

    if not route:
        return Response({"error": "Route not found"}, status=400)

    return Response({
        "start": start_coords,
        "end": end_coords,
        "distance_km": route["distance_meters"] / 1000,
        "duration_minutes": route["duration_seconds"] / 60,
        "geometry": route["geometry"]
    })