import pandas as pd
from django.core.management.base import BaseCommand
from route_api.models import FuelStation

def get_coordinates(city, state):
        url = "https://api.openrouteservice.org/geocode/search"

        params = {
            "api_key": ORS_API_KEY,
            "text": f"{city}, {state}",
            "size": 1
        }

        response = requests.get(url, params=params)
        data = response.json()

        if "features" not in data or len(data["features"]) == 0:
            return None, None

        coords = data["features"][0]["geometry"]["coordinates"]

        return coords[1], coords[0]  # lat, lng

class Command(BaseCommand):
    help = "Load fuel data from CSV"

    def handle(self, *args, **kwargs):
        file_path = "fuel_prices.csv"

        df = pd.read_csv(file_path)

        FuelStation.objects.all().delete()

        stations = []

        for _, row in df.iterrows():
            lat, lng = get_coordinates(row["City"], row["State"])

            stations.append(
                FuelStation(
                    opis_id=row["OPIS Truckstop ID"],
                    name=row["Truckstop Name"],
                    address=row["Address"],
                    city=row["City"],
                    state=row["State"],
                    rack_id=row["Rack ID"],
                    retail_price=row["Retail Price"],
                    latitude=lat,
                    longitude=lng
                )
            )

        FuelStation.objects.bulk_create(stations, batch_size=1000)

        self.stdout.write(self.style.SUCCESS("Fuel data loaded successfully!"))