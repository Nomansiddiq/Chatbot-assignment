from typing import Dict, Any

from api.providers.duffel import DuffelFlightProvider
from api.providers.fallback import FallbackFlightProvider


class FlightProviderManager:
    """Tries Duffel first, then falls back to local data."""

    def __init__(self):
        self.duffel_provider = DuffelFlightProvider()
        self.fallback_provider = FallbackFlightProvider()

    def search_flights(
        self,
        departure: str,
        destination: str,
        date: str,
    ) -> Dict[str, Any]:

        try:
            results = self.duffel_provider.search_flights(
                departure=departure,
                destination=destination,
                date=date,
            )

            if results:
                return {
                    "source": "duffel_test",
                    "results": results,
                }

        except Exception as error:
            print(f"Duffel provider failed: {error}")
            print("Using fallback flight data.")

        results = self.fallback_provider.search_flights(
            departure=departure,
            destination=destination,
            date=date,
        )

        return {
            "source": "fallback",
            "results": results,
        }
