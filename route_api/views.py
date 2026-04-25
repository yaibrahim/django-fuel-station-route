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