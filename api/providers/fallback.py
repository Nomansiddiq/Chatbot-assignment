from typing import List, Dict, Any

from api.fallback_data import FALLBACK_FLIGHTS
from api.providers.base import FlightProvider


class FallbackFlightProvider:
    """Provides flight results from the local fallback dataset."""

    def search_flights(
        self,
        departure: str,
        destination: str,
        date: str,
    ) -> List[Dict[str, Any]]:

        departure = departure.upper()
        destination = destination.upper()

        results = [
            flight
            for flight in FALLBACK_FLIGHTS
            if flight["origin"] == departure
            and flight["destination"] == destination
        ]

        return results
