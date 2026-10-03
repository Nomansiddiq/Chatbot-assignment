from typing import Text, Dict, Any, List
from datetime import datetime, timezone
from pathlib import Path
import json
import re
import requests

from rasa_sdk import Action, Tracker
from rasa_sdk.forms import FormValidationAction
from rasa_sdk.executor import CollectingDispatcher


class ValidateTripPlanningForm(FormValidationAction):

    def name(self) -> Text:
        return "validate_trip_planning_form"

    def validate_departure_location(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> Dict[Text, Any]:

        if slot_value and str(slot_value).strip():
            return {"departure_location": slot_value}

        dispatcher.utter_message(
            text="Please provide your departure location."
        )
        return {"departure_location": None}

    def validate_destination(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> Dict[Text, Any]:

        if slot_value and str(slot_value).strip():
            return {"destination": slot_value}

        dispatcher.utter_message(
            text="Please provide your destination."
        )
        return {"destination": None}

    def validate_sustainability_level(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> Dict[Text, Any]:

        value = str(slot_value).lower().strip()

        if value in {"low", "medium", "high"}:
            return {"sustainability_level": value}

        dispatcher.utter_message(
            text="Please choose low, medium, or high."
        )
        return {"sustainability_level": None}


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

        parsed_date = str(start_date)

        date_formats = [
            "%d %B %Y",
            "%d %b %Y",
            "%Y-%m-%d",
            "%Y/%m/%d",
            "%d/%m/%Y",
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

        try:
            budget_text = str(budget).strip()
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

        payload = {
            "departure": departure_code,
            "destination": destination_code,
            "date": parsed_date,
            "sustainability_level": sustainability_level,
            "budget": budget_value,
        }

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

        results = data.get("results", [])
        source = data.get("source", "unknown")

        if not results:
            dispatcher.utter_message(
                text=(
                    f"I couldn't find flight options for "
                    f"{departure} to {destination} "
                    f"on {parsed_date} within a budget of "
                    f"€{budget_value:.2f}."
                )
            )
            return []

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


class ActionHumanHandover(Action):
    """Package the current conversation for a human travel advisor.

    The handover is saved locally as JSON Lines so the prototype has a
    concrete handover artifact rather than only displaying a message.
    No external CRM or support service is required for this prototype.
    """

    def name(self) -> Text:
        return "action_human_handover"

    @staticmethod
    def _display(value: Any) -> str:
        """Return a readable value for the handover summary."""
        if value is None or str(value).strip() == "":
            return "Not provided"
        return str(value)

    def _conversation_context(
        self,
        tracker: Tracker,
    ) -> List[Dict[str, Any]]:
        """Extract human-readable user/bot messages from the tracker."""
        context = []

        for event in tracker.events:
            event_type = event.get("event")

            if event_type == "user":
                context.append({
                    "speaker": "user",
                    "text": event.get("text", ""),
                    "intent": (event.get("parse_data") or {}).get("intent", {}).get("name"),
                    "timestamp": event.get("timestamp"),
                })

            elif event_type == "bot":
                context.append({
                    "speaker": "bot",
                    "text": event.get("text", ""),
                    "timestamp": event.get("timestamp"),
                })

        return context

    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:

        handover_time = datetime.now(timezone.utc).isoformat()

        trip_information = {
            "departure": self._display(
                tracker.get_slot("departure_location")
            ),
            "destination": self._display(
                tracker.get_slot("destination")
            ),
            "start_date": self._display(
                tracker.get_slot("start_date")
            ),
            "end_date": self._display(
                tracker.get_slot("end_date")
            ),
            "trip_duration": self._display(
                tracker.get_slot("trip_duration")
            ),
            "budget": self._display(
                tracker.get_slot("budget")
            ),
            "sustainability_level": self._display(
                tracker.get_slot("sustainability_level")
            ),
        }

        handover_record = {
            "handover_id": tracker.sender_id,
            "created_at_utc": handover_time,
            "reason": "User requested human travel advisor assistance",
            "trip_information": trip_information,
            "conversation_context": self._conversation_context(tracker),
        }

        # Save alongside the Rasa project. JSONL makes it easy to inspect
        # multiple handovers without overwriting earlier requests.
        project_root = Path(__file__).resolve().parent.parent
        handover_file = project_root / "handover_requests.jsonl"

        try:
            with handover_file.open("a", encoding="utf-8") as file:
                file.write(
                    json.dumps(
                        handover_record,
                        ensure_ascii=False,
                    )
                    + "\n"
                )
        except OSError as exc:
            # The conversation should still continue if local storage fails.
            dispatcher.utter_message(
                text=(
                    "I can prepare the handover, but I could not save the "
                    f"local handover record ({exc})."
                )
            )
            return []

        dispatcher.utter_message(
            text=(
                "👤 Human advisor handover prepared.\n\n"
                "I have packaged your current trip details and conversation "
                "context for a travel advisor.\n\n"
                f"From: {trip_information['departure']}\n"
                f"To: {trip_information['destination']}\n"
                f"Start: {trip_information['start_date']}\n"
                f"End: {trip_information['end_date']}\n"
                f"Duration: {trip_information['trip_duration']}\n"
                f"Budget: {trip_information['budget']}\n"
                f"Sustainability preference: "
                f"{trip_information['sustainability_level']}\n\n"
                "The advisor handover has been recorded for this prototype."
            )
        )

        return []
