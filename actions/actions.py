from typing import Text, Dict, Any, List
from datetime import datetime
import re
import requests

from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher


class ActionSearchFlights(Action):

    def name(self) -> Text:
        return "action_search_flights"

    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:

        departure = tracker.get_slot("departure_location")
        destination = tracker.get_slot("destination")
        start_date = tracker.get_slot("start_date")
        sustainability_level = (
            tracker.get_slot("sustainability_level") or "medium"
        )
        budget = tracker.get_slot("budget")

        # ---------------------------------------------------------
        # Convert common city names to airport codes
        # ---------------------------------------------------------

        airport_codes = {
            "berlin": "BER",
            "amsterdam": "AMS",
            "london": "LHR",
            "prague": "PRG",
            "paris": "CDG",
            "rome": "FCO",
            "vienna": "VIE",
            "barcelona": "BCN",
        }

        departure_code = airport_codes.get(
            str(departure).strip().lower(),
            str(departure).strip().upper()
        )

        destination_code = airport_codes.get(
            str(destination).strip().lower(),
            str(destination).strip().upper()
        )

        # ---------------------------------------------------------
        # Parse date
        # ---------------------------------------------------------

        parsed_date = str(start_date)

        date_formats = [
            "%d %B %Y",   # 03 October 2026
            "%d %b %Y",   # 03 Oct 2026
            "%Y-%m-%d",   # 2026-10-03
            "%Y/%m/%d",   # 2026/10/03
            "%d/%m/%Y",   # 03/10/2026
        ]

        for date_format in date_formats:
            try:
                parsed_date = datetime.strptime(
                    str(start_date),
                    date_format
                ).strftime("%Y-%m-%d")
                break
            except ValueError:
                continue

        # ---------------------------------------------------------
        # Parse budget
        # ---------------------------------------------------------

        try:
            budget_text = str(budget).strip()

            # Extract the first numeric amount from values such as:
            # 600
            # 600 euros
            # €600
            # 600 EUR
            # EUR 600
            # 600.50 euros
            match = re.search(r"\d+(?:[.,]\d+)?", budget_text)

            if not match:
                raise ValueError("No numeric budget found")

            budget_value = float(
                match.group(0).replace(",", ".")
            )

        except (ValueError, TypeError):
            dispatcher.utter_message(
                text=(
                    "I couldn't understand the budget. "
                    "Please provide an amount such as €600."
                )
            )
            return []
        # ---------------------------------------------------------
        # Build FastAPI payload
        # ---------------------------------------------------------

        payload = {
            "departure": departure_code,
            "destination": destination_code,
            "date": parsed_date,
            "sustainability_level": sustainability_level,
            "budget": budget_value,
        }

        # ---------------------------------------------------------
        # Call FastAPI
        # ---------------------------------------------------------

        try:
            response = requests.post(
                "http://127.0.0.1:8000/flights/search",
                json=payload,
                timeout=10,
            )

            response.raise_for_status()

            data = response.json()

        except requests.RequestException as e:
            dispatcher.utter_message(
                text=(
                    f"Flight service request failed: {e}"
                )
            )
            return []

        # ---------------------------------------------------------
        # Process results
        # ---------------------------------------------------------

        results = data.get("results", [])
        source = data.get("source", "unknown")

        if not results:

            provider_count = data.get(
                "total_provider_results",
                0,
            )

            if provider_count > 0:

                dispatcher.utter_message(
                    text=(
                        f"I found {provider_count} flight option(s) "
                        f"from {departure} to {destination}, "
                        f"but none were within your budget of "
                        f"€{budget_value:.2f}.\n\n"
                        "You could increase the budget or try "
                        "another travel date."
                    )
                )

            else:

                dispatcher.utter_message(
                    text=(
                        f"I couldn't find flight options from "
                        f"{departure} to {destination} "
                        f"on {parsed_date}."
                    )
                )

            return []

        # Show first 5 results in conversational interface
        display_results = results[:5]

        message = (
            f"I found {len(results)} flight option(s) from "
            f"{departure} to {destination}.\n\n"
            f"Budget: €{budget_value:.2f}\n"
            f"Sustainability preference: "
            f"{sustainability_level}\n\n"
            f"Here are the first {len(display_results)} options:\n\n"
        )

        for flight in display_results:
            message += (
                f"✈️ {flight['airline']} "
                f"{flight['flight_number']}\n"
                f"   Departure: {flight['departure']}\n"
                f"   Arrival: {flight['arrival']}\n"
                f"   Price: {flight['price']} "
                f"{flight['currency']}\n"
                f"   Estimated carbon: "
                f"{flight['carbon_kg']} kg CO₂\n"
                f"   EcoTravel score: "
                f"{flight.get('final_score', 'N/A')}\n\n"
            )

        # ---------------------------------------------------------
        # Data source
        # ---------------------------------------------------------

        if source == "duffel_test":
            message += (
                "Data source: Duffel test/sandbox API. "
                "Test prices and schedules are not production availability."
            )
        else:
            message += (
                "Data source: local fallback demonstration dataset."
            )

        dispatcher.utter_message(text=message)

        return []
