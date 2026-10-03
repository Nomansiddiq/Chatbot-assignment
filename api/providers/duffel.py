import os
from typing import List, Dict, Any

import requests
from dotenv import load_dotenv


load_dotenv()


class DuffelFlightProvider:
    """Searches and normalizes flight results from the Duffel test API."""

    BASE_URL = "https://api.duffel.com"

    def __init__(self):
        self.api_token = os.getenv("DUFFEL_API_TOKEN")

        if not self.api_token:
            raise ValueError(
                "DUFFEL_API_TOKEN is not configured in the .env file."
            )

    def search_flights(
        self,
        departure: str,
        destination: str,
        date: str,
    ) -> List[Dict[str, Any]]:

        url = f"{self.BASE_URL}/air/offer_requests"

        headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Duffel-Version": "v2",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        payload = {
            "data": {
                "cabin_class": "economy",
                "slices": [
                    {
                        "origin": departure.upper(),
                        "destination": destination.upper(),
                        "departure_date": date,
                    }
                ],
                "passengers": [
                    {
                        "type": "adult"
                    }
                ],
            }
        }

        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=30,
        )

        response.raise_for_status()

        data = response.json()

        offers = data.get("data", {}).get("offers", [])

        return self._normalize_offers(offers)

    def _normalize_offers(
        self,
        offers: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:

        normalized = []

        for offer in offers:

            slices = offer.get("slices", [])

            if not slices:
                continue

            first_slice = slices[0]

            segments = first_slice.get("segments", [])

            if not segments:
                continue

            first_segment = segments[0]
            last_segment = segments[-1]

            origin = first_segment.get("origin", {})
            destination = last_segment.get("destination", {})

            airline = first_segment.get("operating_carrier", {})

            normalized.append(
                {
                    "airline": airline.get(
                        "name",
                        "Unknown airline"
                    ),

                    "flight_number": first_segment.get(
                        "marketing_carrier_flight_number",
                        "Unknown"
                    ),

                    "origin": origin.get(
                        "iata_code",
                        ""
                    ),

                    "destination": destination.get(
                        "iata_code",
                        ""
                    ),

                    "departure": first_segment.get(
                        "departing_at",
                        ""
                    ),

                    "arrival": last_segment.get(
                        "arriving_at",
                        ""
                    ),

                    "price": float(
                        offer.get("total_amount", 0)
                    ),

                    "currency": offer.get(
                        "total_currency",
                        "EUR"
                    ),

                    "carbon_kg": float(
                        offer.get("total_emissions_kg", 0)
                    ),
                }
            )

        return normalized
