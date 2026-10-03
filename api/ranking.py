from datetime import datetime
from typing import List, Dict, Any


def normalize(
    value: float,
    minimum: float,
    maximum: float,
) -> float:
    """
    Convert a value to a 0-1 scale.

    0 = worst value
    1 = best value after inversion
    """

    if maximum == minimum:
        return 1.0

    return (value - minimum) / (maximum - minimum)


def calculate_duration_minutes(flight: Dict[str, Any]) -> int | None:
    """
    Calculate flight duration from departure and arrival timestamps.

    Returns duration in minutes, or None if timestamps cannot be parsed.
    """

    try:
        departure = datetime.fromisoformat(
            flight["departure"].replace("Z", "+00:00")
        )

        arrival = datetime.fromisoformat(
            flight["arrival"].replace("Z", "+00:00")
        )

        duration = arrival - departure

        return max(
            0,
            int(duration.total_seconds() / 60),
        )

    except (
        KeyError,
        TypeError,
        ValueError,
    ):
        return None


def get_weights(
    sustainability_level: str,
) -> tuple[float, float]:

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
    Rank flights using price and estimated carbon emissions.

    Sustainability preference controls the weighting:

        low:
            price 70%
            carbon 30%

        medium:
            price 50%
            carbon 50%

        high:
            price 30%
            carbon 70%

    Price scoring is budget-aware:
        price_score = 1 - (price / budget)

    Therefore:
        - cheaper flights receive higher price scores
        - a flight at the budget receives 0.0
        - a very cheap flight receives a score close to 1.0

    Carbon scoring remains relative to the available results:
        - lowest carbon = 1.0
        - highest carbon = 0.0

    Duration is calculated and exposed for transparency, but it does
    not affect the ranking score.
    """

    if not flights:
        return []

    # ---------------------------------------------------------
    # Validate sustainability preference
    # ---------------------------------------------------------

    sustainability_level = sustainability_level.lower()

    if sustainability_level not in {
        "low",
        "medium",
        "high",
    }:
        raise ValueError(
            "sustainability_level must be low, medium, or high"
        )

    # ---------------------------------------------------------
    # Validate budget
    # ---------------------------------------------------------

    if budget is not None:
        try:
            budget = float(budget)
        except (TypeError, ValueError):
            raise ValueError(
                "budget must be a valid number"
            )

        if budget <= 0:
            raise ValueError(
                "budget must be greater than 0"
            )

    # ---------------------------------------------------------
    # Get sustainability weights
    # ---------------------------------------------------------

    price_weight, carbon_weight = get_weights(
        sustainability_level
    )

    # ---------------------------------------------------------
    # Prepare valid flights
    # ---------------------------------------------------------

    valid_flights = []

    for flight in flights:

        try:
            price = float(flight["price"])
            carbon = float(flight["carbon_kg"])

            if price < 0 or carbon < 0:
                continue

            # If budget is supplied, ignore flights above it.
            if budget is not None and price > budget:
                continue

            valid_flights.append(flight)

        except (
            KeyError,
            TypeError,
            ValueError,
        ):
            continue

    if not valid_flights:
        return []

    # ---------------------------------------------------------
    # Carbon score range
    # ---------------------------------------------------------

    emissions = [
        float(flight["carbon_kg"])
        for flight in valid_flights
    ]

    min_emissions = min(emissions)
    max_emissions = max(emissions)

    # ---------------------------------------------------------
    # Calculate ranking scores
    # ---------------------------------------------------------

    ranked = []

    for flight in valid_flights:

        price = float(flight["price"])
        carbon = float(flight["carbon_kg"])

        # -----------------------------------------------------
        # Budget-aware price score
        # -----------------------------------------------------

        if budget is not None:
            price_score = 1.0 - (price / budget)

            # Protect against floating-point edge cases.
            price_score = max(
                0.0,
                min(1.0, price_score)
            )

        else:
            # Fallback for callers that do not provide a budget.
            # This keeps the function backwards-compatible.
            price_values = [
                float(f["price"])
                for f in valid_flights
            ]

            min_price = min(price_values)
            max_price = max(price_values)

            price_normalized = normalize(
                price,
                min_price,
                max_price,
            )

            price_score = 1.0 - price_normalized

        # -----------------------------------------------------
        # Carbon score
        # -----------------------------------------------------

        carbon_normalized = normalize(
            carbon,
            min_emissions,
            max_emissions,
        )

        # Lower carbon = better score
        carbon_score = 1.0 - carbon_normalized

        # -----------------------------------------------------
        # Final weighted score
        # -----------------------------------------------------

        final_score = (
            price_weight * price_score
            + carbon_weight * carbon_score
        )

        # -----------------------------------------------------
        # Duration
        # -----------------------------------------------------

        duration_minutes = calculate_duration_minutes(
            flight
        )

        # -----------------------------------------------------
        # Ranking explanation
        # -----------------------------------------------------

        if sustainability_level == "high":

            if carbon_score >= price_score:
                ranking_reason = (
                    "strong carbon performance"
                )
            else:
                ranking_reason = (
                    "competitive price while prioritising sustainability"
                )

        elif sustainability_level == "low":

            if price_score >= carbon_score:
                ranking_reason = (
                    "strong price performance"
                )
            else:
                ranking_reason = (
                    "competitive carbon performance"
                )

        else:

            if abs(price_score - carbon_score) < 0.10:
                ranking_reason = (
                    "balanced price and carbon performance"
                )
            elif price_score > carbon_score:
                ranking_reason = (
                    "strong price performance"
                )
            else:
                ranking_reason = (
                    "strong carbon performance"
                )

        # -----------------------------------------------------
        # Build result
        # -----------------------------------------------------

        ranked_flight = flight.copy()

        ranked_flight["price_score"] = round(
            price_score,
            3,
        )

        ranked_flight["carbon_score"] = round(
            carbon_score,
            3,
        )

        ranked_flight["price_weight"] = price_weight

        ranked_flight["carbon_weight"] = carbon_weight

        ranked_flight["final_score"] = round(
            final_score,
            3,
        )

        ranked_flight["duration_minutes"] = (
            duration_minutes
        )

        ranked_flight["ranking_reason"] = (
            ranking_reason
        )

        ranked.append(ranked_flight)

    # ---------------------------------------------------------
    # Sort highest score first
    # ---------------------------------------------------------

    ranked.sort(
        key=lambda flight: (
            flight["final_score"],
            flight["carbon_score"],
            flight["price_score"],
        ),
        reverse=True,
    )

    # ---------------------------------------------------------
    # Assign ranking position
    # ---------------------------------------------------------

    for position, flight in enumerate(
        ranked,
        start=1,
    ):
        flight["ranking"] = position

    return ranked
