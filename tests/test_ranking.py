import time

import pytest

from api.ranking import calculate_duration_minutes, get_weights, rank_flights


SAMPLE_FLIGHTS = [
    {
        "airline": "CheapAir",
        "flight_number": "CA1",
        "price": 100,
        "currency": "EUR",
        "carbon_kg": 180,
        "departure": "2026-10-20T08:00:00+00:00",
        "arrival": "2026-10-20T10:00:00+00:00",
    },
    {
        "airline": "GreenAir",
        "flight_number": "GA2",
        "price": 140,
        "currency": "EUR",
        "carbon_kg": 60,
        "departure": "2026-10-20T09:00:00+00:00",
        "arrival": "2026-10-20T10:30:00+00:00",
    },
    {
        "airline": "BalancedAir",
        "flight_number": "BA3",
        "price": 120,
        "currency": "EUR",
        "carbon_kg": 100,
        "departure": "2026-10-20T11:00:00+00:00",
        "arrival": "2026-10-20T12:00:00+00:00",
    },
]


def test_weights_match_sustainability_preference():
    assert get_weights("low") == (0.70, 0.30)
    assert get_weights("medium") == (0.50, 0.50)
    assert get_weights("high") == (0.30, 0.70)


def test_budget_filters_before_ranking():
    ranked = rank_flights(SAMPLE_FLIGHTS, sustainability_level="medium", budget=120)
    assert {flight["flight_number"] for flight in ranked} == {"CA1", "BA3"}
    assert all(float(flight["price"]) <= 120 for flight in ranked)
    assert [flight["ranking"] for flight in ranked] == [1, 2]


def test_high_sustainability_prefers_lower_carbon_when_price_difference_is_reasonable():
    ranked = rank_flights(SAMPLE_FLIGHTS, sustainability_level="high", budget=200)
    assert ranked[0]["flight_number"] == "GA2"
    assert ranked[0]["carbon_kg"] == 60
    assert ranked[0]["ranking_reason"] in {
        "strong carbon performance",
        "competitive price while prioritising sustainability",
    }


def test_low_sustainability_is_price_first():
    ranked = rank_flights(SAMPLE_FLIGHTS, sustainability_level="low", budget=200)

    # Low sustainability means affordability is the primary ordering rule.
    assert [flight["flight_number"] for flight in ranked] == ["CA1", "BA3", "GA2"]
    assert [float(flight["price"]) for flight in ranked] == [100.0, 120.0, 140.0]
    assert ranked[0]["price_score"] == 1.0
    assert ranked[0]["carbon_score"] == 0.0
    assert ranked[0]["final_score"] == 0.7


def test_invalid_inputs_are_rejected():
    with pytest.raises(ValueError):
        rank_flights(SAMPLE_FLIGHTS, sustainability_level="extreme", budget=200)
    with pytest.raises(ValueError):
        rank_flights(SAMPLE_FLIGHTS, sustainability_level="medium", budget=0)
    with pytest.raises(ValueError):
        rank_flights(SAMPLE_FLIGHTS, sustainability_level="medium", budget="not-a-number")


def test_invalid_flight_rows_are_skipped():
    ranked = rank_flights(
        SAMPLE_FLIGHTS + [{"price": "bad", "carbon_kg": 50}],
        sustainability_level="medium",
        budget=200,
    )
    assert len(ranked) == 3


def test_duration_is_exposed_for_valid_timestamps():
    assert calculate_duration_minutes(SAMPLE_FLIGHTS[0]) == 120
    assert calculate_duration_minutes({"departure": "bad", "arrival": "bad"}) is None


def test_recommendation_ranking_is_fast_for_small_result_set():
    start = time.perf_counter()
    for _ in range(100):
        rank_flights(SAMPLE_FLIGHTS, sustainability_level="medium", budget=200)
    elapsed_ms = (time.perf_counter() - start) * 1000
    assert elapsed_ms < 500
