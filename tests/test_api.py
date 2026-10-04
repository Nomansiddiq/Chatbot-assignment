from datetime import date

import pytest

from api.main import FlightSearchRequest, search_flights
import api.main as api_main


class StubProviderManager:
    def __init__(self, results):
        self.results = results

    def search_flights(self, departure, destination, date):
        return {"source": "test", "results": self.results}


@pytest.fixture
def provider_results():
    return [
        {
            "airline": "EcoAir",
            "flight_number": "EA101",
            "price": 90,
            "currency": "EUR",
            "carbon_kg": 40,
            "departure": "2026-10-20T08:00:00+00:00",
            "arrival": "2026-10-20T10:00:00+00:00",
        },
        {
            "airline": "GreenWings",
            "flight_number": "GW202",
            "price": 180,
            "currency": "EUR",
            "carbon_kg": 25,
            "departure": "2026-10-20T09:00:00+00:00",
            "arrival": "2026-10-20T11:00:00+00:00",
        },
    ]


def test_search_contract_filters_budget_and_returns_metadata(monkeypatch, provider_results):
    monkeypatch.setattr(api_main, "provider_manager", StubProviderManager(provider_results))
    request = FlightSearchRequest(
        departure="BER",
        destination="LHR",
        date=date(2026, 10, 20),
        sustainability_level="high",
        budget=100,
    )

    result = search_flights(request)

    assert result["source"] == "test"
    assert result["departure"] == "BER"
    assert result["destination"] == "LHR"
    assert result["date"] == "2026-10-20"
    assert result["total_provider_results"] == 2
    assert result["budget_filtered_results"] == 1
    assert result["count"] == 1
    assert result["results"][0]["flight_number"] == "EA101"


def test_search_contract_returns_empty_results_when_nothing_fits(monkeypatch, provider_results):
    monkeypatch.setattr(api_main, "provider_manager", StubProviderManager(provider_results))
    request = FlightSearchRequest(
        departure="BER",
        destination="LHR",
        date=date(2026, 10, 20),
        sustainability_level="medium",
        budget=50,
    )

    result = search_flights(request)

    assert result["total_provider_results"] == 2
    assert result["budget_filtered_results"] == 0
    assert result["count"] == 0
    assert result["results"] == []


def test_request_validation_rejects_bad_airport_codes():
    with pytest.raises(ValueError):
        FlightSearchRequest(
            departure="BERLIN",
            destination="LHR",
            date=date(2026, 10, 20),
        )


def test_request_validation_rejects_non_positive_budget():
    with pytest.raises(ValueError):
        FlightSearchRequest(
            departure="BER",
            destination="LHR",
            date=date(2026, 10, 20),
            budget=0,
        )


def test_request_validation_rejects_invalid_sustainability_level():
    with pytest.raises(ValueError):
        FlightSearchRequest(
            departure="BER",
            destination="LHR",
            date=date(2026, 10, 20),
            sustainability_level="extreme",
        )
