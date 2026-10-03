from typing import Protocol, List, Dict, Any


class FlightProvider(Protocol):
    """Common interface for all flight providers."""

    def search_flights(
        self,
        departure: str,
        destination: str,
        date: str,
    ) -> List[Dict[str, Any]]:
        ...
