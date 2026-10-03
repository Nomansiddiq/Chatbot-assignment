from datetime import date
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, Field

from api.providers.manager import FlightProviderManager
from api.ranking import rank_flights


app = FastAPI(
    title="EcoTravel Advisor API",
    description="Backend API for the EcoTravel Advisor conversational agent.",
    version="1.2.0",
)


class FlightSearchRequest(BaseModel):

    departure: str = Field(
        ...,
        min_length=3,
        max_length=3,
    )

    destination: str = Field(
        ...,
        min_length=3,
        max_length=3,
    )

    date: date

    sustainability_level: Literal[
        "low",
        "medium",
        "high",
    ] = "medium"

    budget: float | None = Field(
        default=None,
        gt=0,
    )


provider_manager = FlightProviderManager()


@app.get("/")
def root():

    return {
        "message": "EcoTravel Advisor API is running",
        "status": "ok",
        "version": "1.2.0",
    }


@app.get("/health")
def health_check():

    return {
        "status": "healthy",
    }


@app.post("/flights/search")
def search_flights(
    request: FlightSearchRequest,
):

    # ---------------------------------------------------------
    # 1. Get provider results
    # ---------------------------------------------------------

    provider_result = provider_manager.search_flights(
        departure=request.departure.upper(),
        destination=request.destination.upper(),
        date=request.date.isoformat(),
    )

    provider_flights = provider_result["results"]

    total_provider_results = len(provider_flights)

    # ---------------------------------------------------------
    # 2. Apply budget filtering
    # ---------------------------------------------------------

    if request.budget is not None:

        budget_filtered_flights = [
            flight
            for flight in provider_flights
            if float(flight["price"]) <= request.budget
        ]

    else:

        budget_filtered_flights = provider_flights

    budget_filtered_results = len(
        budget_filtered_flights
    )

    # ---------------------------------------------------------
    # 3. Rank only flights within the budget
    # ---------------------------------------------------------

    ranked_results = rank_flights(
        budget_filtered_flights,
        sustainability_level=request.sustainability_level,
        budget=request.budget,
    )

    # ---------------------------------------------------------
    # 4. Return transparent metadata
    # ---------------------------------------------------------

    return {

        "source": provider_result["source"],

        "departure": request.departure.upper(),

        "destination": request.destination.upper(),

        "date": request.date.isoformat(),

        "sustainability_level": request.sustainability_level,

        "budget": request.budget,

        "total_provider_results": total_provider_results,

        "budget_filtered_results": budget_filtered_results,

        "count": len(ranked_results),

        "results": ranked_results,
    }
