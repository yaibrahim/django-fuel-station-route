import pandas as pd
from django.core.management.base import BaseCommand
from route_api.models import FuelStation
import random


class Command(BaseCommand):
    help = "Load fuel data from CSV"

    def handle(self, *args, **kwargs):
        file_path = "fuel_prices.csv"

        df = pd.read_csv(file_path)

        FuelStation.objects.all().delete()

        stations = []

        for _, row in df.iterrows():
            # 🔥 Fake coordinates within USA range
            lat = random.uniform(25.0, 49.0)
            lng = random.uniform(-124.0, -66.0)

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