from typing import List, Dict, Any


def normalize(value: float, minimum: float, maximum: float) -> float:
    """Convert a value to a 0-1 scale."""

    if maximum == minimum:
        return 1.0

    return (value - minimum) / (maximum - minimum)


def rank_flights(
    flights: List[Dict[str, Any]],
    sustainability_level: str = "medium",
) -> List[Dict[str, Any]]:
    """
    Rank flights using price and estimated carbon emissions.

    Lower price and lower carbon produce better scores.
    Sustainability preference changes the weighting.
    """

    if not flights:
        return []

    sustainability_level = sustainability_level.lower()

    if sustainability_level not in {"low", "medium", "high"}:
        raise ValueError(
            "sustainability_level must be low, medium, or high"
        )

    prices = [float(flight["price"]) for flight in flights]
    emissions = [float(flight["carbon_kg"]) for flight in flights]

    min_price = min(prices)
    max_price = max(prices)

    min_emissions = min(emissions)
    max_emissions = max(emissions)

    sustainability_level = sustainability_level.lower()

    if sustainability_level == "high":
        carbon_weight = 0.70
        price_weight = 0.30

    elif sustainability_level == "low":
        carbon_weight = 0.30
        price_weight = 0.70

    else:
        carbon_weight = 0.50
        price_weight = 0.50

    ranked = []

    for flight in flights:

        price_normalized = normalize(
            float(flight["price"]),
            min_price,
            max_price,
        )

        carbon_normalized = normalize(
            float(flight["carbon_kg"]),
            min_emissions,
            max_emissions,
        )

        # Lower price and lower carbon should produce higher scores.
        price_score = 1 - price_normalized
        carbon_score = 1 - carbon_normalized

        final_score = (
            price_weight * price_score
            + carbon_weight * carbon_score
        )

        ranked_flight = flight.copy()

        ranked_flight["price_score"] = round(price_score, 3)
        ranked_flight["carbon_score"] = round(carbon_score, 3)
        ranked_flight["final_score"] = round(final_score, 3)

        ranked.append(ranked_flight)

    ranked.sort(
        key=lambda flight: flight["final_score"],
        reverse=True,
    )

    return ranked
