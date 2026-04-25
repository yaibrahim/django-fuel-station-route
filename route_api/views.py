from rest_framework.decorators import api_view
from rest_framework.response import Response
from route_api.models import FuelStation
from math import radians, cos, sin, asin, sqrt
from dotenv import load_dotenv
import os
import requests
import polyline

load_dotenv()

ORS_API_KEY = os.getenv("ORS_API_KEY")

def haversine(lat1, lon1, lat2, lon2):
    # convert decimal degrees to radians
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])

    dlon = lon2 - lon1
    dlat = lat2 - lat1

    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a))

    return 6371 * c  # km

def find_stations_along_route(decoded_points):
    nearby_stations = []

    sampled_points = decoded_points[::50]

    stations = FuelStation.objects.exclude(latitude=None, longitude=None)

    for point in sampled_points:
        lat, lng = point

        for station in stations:
            distance = haversine(lat, lng, station.latitude, station.longitude)

            if distance < 10:  # within 10 km
                nearby_stations.append({
                    "name": station.name,
                    "city": station.city,
                    "state": station.state,
                    "price": station.retail_price,
                    "distance_km": round(distance, 2)
                })

    return nearby_stations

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

def optimize_fuel_stops(route_km, stations):
    MAX_RANGE_KM = 800  # ~500 miles
    KM_PER_GALLON = 16  # 10 miles ≈ 16 km

    stops = []
    total_cost = 0

    distance_covered = 0

    while distance_covered < route_km:
        # stations in this segment
        segment_stations = [
            s for s in stations
        ]

        if not segment_stations:
            break

        # pick cheapest station
        cheapest = min(segment_stations, key=lambda x: x["price"])

        # fuel needed for next segment
        fuel_needed = MAX_RANGE_KM / KM_PER_GALLON

        cost = fuel_needed * cheapest["price"]

        stops.append({
            "station": cheapest["name"],
            "city": cheapest["city"],
            "price": cheapest["price"],
            "fuel_gallons": round(fuel_needed, 2),
            "cost": round(cost, 2)
        })

        total_cost += cost
        distance_covered += MAX_RANGE_KM

    return stops, round(total_cost, 2)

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
    
    decoded = polyline.decode(route["geometry"])

    stations = find_stations_along_route(decoded)

    stops, total_cost = optimize_fuel_stops(
        route["distance_meters"] / 1000,
        stations
    )

    return Response({
        "start": start_coords,
        "end": end_coords,
        "route": {
            "distance_km": round(route["distance_meters"] / 1000, 2),
            "duration_minutes": round(route["duration_seconds"] / 60, 2),
            "geometry": route["geometry"]
        },
        "fuel": {
            "total_cost": total_cost,
            "stops_count": len(stops),
            "stops": stops
        },
        "meta": {
            "stations_considered": len(stations)
        }
    })