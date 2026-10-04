from datetime import datetime
from typing import List, Dict, Any


def normalize(
    value: float,
    minimum: float,
    maximum: float,
) -> float:
    """Convert a value to a 0-1 scale."""
    if maximum == minimum:
        return 1.0
    return (value - minimum) / (maximum - minimum)


def calculate_duration_minutes(flight: Dict[str, Any]) -> int | None:
    """Calculate flight duration in minutes from ISO timestamps."""
    try:
        departure = datetime.fromisoformat(
            flight["departure"].replace("Z", "+00:00")
        )
        arrival = datetime.fromisoformat(
            flight["arrival"].replace("Z", "+00:00")
        )
        return max(0, int((arrival - departure).total_seconds() / 60))
    except (KeyError, TypeError, ValueError):
        return None


def get_weights(sustainability_level: str) -> tuple[float, float]:
    sustainability_level = sustainability_level.lower()
    if sustainability_level == "high":
        return 0.30, 0.70
    if sustainability_level == "low":
        return 0.70, 0.30
    return 0.50, 0.50


def rank_flights(
    flights: List[Dict[str, Any]],
    sustainability_level: str = "medium",
    budget: float | None = None,
) -> List[Dict[str, Any]]:
    """
    Filter flights by budget and rank the remaining flights by price and
    carbon emissions.

    Sustainability weighting:
        low:    price 70%, carbon 30%
        medium: price 50%, carbon 50%
        high:   price 30%, carbon 70%

    Budget is used as a hard affordability filter. Price and carbon scores
    are then normalised relative to the flights that remain. This keeps the
    two ranking dimensions on the same 0-1 scale, so the configured weights
    have their intended meaning (for example, a low-sustainability preference
    genuinely prioritises the cheapest affordable option).
    """
    if not flights:
        return []

    sustainability_level = sustainability_level.lower()
    if sustainability_level not in {"low", "medium", "high"}:
        raise ValueError("sustainability_level must be low, medium, or high")

    if budget is not None:
        try:
            budget = float(budget)
        except (TypeError, ValueError):
            raise ValueError("budget must be a valid number")
        if budget <= 0:
            raise ValueError("budget must be greater than 0")

    price_weight, carbon_weight = get_weights(sustainability_level)

    valid_flights = []
    for flight in flights:
        try:
            price = float(flight["price"])
            carbon = float(flight["carbon_kg"])
            if price < 0 or carbon < 0:
                continue
            if budget is not None and price > budget:
                continue
            valid_flights.append(flight)
        except (KeyError, TypeError, ValueError):
            continue

    if not valid_flights:
        return []

    prices = [float(flight["price"]) for flight in valid_flights]
    emissions = [float(flight["carbon_kg"]) for flight in valid_flights]
    min_price, max_price = min(prices), max(prices)
    min_emissions, max_emissions = min(emissions), max(emissions)

    ranked = []
    for flight in valid_flights:
        price = float(flight["price"])
        carbon = float(flight["carbon_kg"])

        # Lower price and lower carbon are both better.
        price_score = 1.0 - normalize(price, min_price, max_price)
        carbon_score = 1.0 - normalize(carbon, min_emissions, max_emissions)

        final_score = (
            price_weight * price_score
            + carbon_weight * carbon_score
        )

        if sustainability_level == "high":
            ranking_reason = (
                "strong carbon performance"
                if carbon_score >= price_score
                else "competitive price while prioritising sustainability"
            )
        elif sustainability_level == "low":
            ranking_reason = (
                "strong price performance"
                if price_score >= carbon_score
                else "competitive carbon performance"
            )
        else:
            if abs(price_score - carbon_score) < 0.10:
                ranking_reason = "balanced price and carbon performance"
            elif price_score > carbon_score:
                ranking_reason = "strong price performance"
            else:
                ranking_reason = "strong carbon performance"

        ranked_flight = flight.copy()
        ranked_flight["price_score"] = round(price_score, 3)
        ranked_flight["carbon_score"] = round(carbon_score, 3)
        ranked_flight["price_weight"] = price_weight
        ranked_flight["carbon_weight"] = carbon_weight
        ranked_flight["final_score"] = round(final_score, 3)
        ranked_flight["duration_minutes"] = calculate_duration_minutes(flight)
        ranked_flight["ranking_reason"] = ranking_reason
        ranked.append(ranked_flight)

    ranked.sort(
        key=lambda flight: (
            flight["final_score"],
            flight["carbon_score"],
            flight["price_score"],
        ),
        reverse=True,
    )

    for position, flight in enumerate(ranked, start=1):
        flight["ranking"] = position

    return ranked
