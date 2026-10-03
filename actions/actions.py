from typing import Text, Dict, Any, List, Optional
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

    @staticmethod
    def _parse_date(value: Any) -> Optional[datetime]:
        """Parse the date formats supported by the trip form."""
        if value is None:
            return None

        text = str(value).strip()
        if not text:
            return None

        # Accept ordinal dates such as 20th October 2026.
        text = re.sub(r"(\d{1,2})(st|nd|rd|th)\b", r"\1", text, flags=re.I)

        formats = (
            "%d %B %Y",
            "%d %b %Y",
            "%B %d %Y",
            "%b %d %Y",
            "%d %B, %Y",
            "%d %b, %Y",
            "%Y-%m-%d",
            "%Y/%m/%d",
            "%d/%m/%Y",
            "%d-%m-%Y",
        )

        for date_format in formats:
            try:
                return datetime.strptime(text, date_format)
            except ValueError:
                continue

        return None

    @staticmethod
    def _parse_budget(value: Any) -> Optional[float]:
        """Extract a positive numeric budget from text such as €600 or 600 euros."""
        if value is None:
            return None

        text = str(value).strip()
        if not text:
            return None

        match = re.search(r"\d+(?:[.,]\d+)?", text)
        if not match:
            return None

        try:
            amount = float(match.group(0).replace(",", "."))
        except ValueError:
            return None

        return amount if amount > 0 else None

    @staticmethod
    def _parse_duration(value: Any) -> Optional[int]:
        """Extract a positive whole number of travel days."""
        if value is None:
            return None

        text = str(value).strip().lower()
        if not text:
            return None

        match = re.search(r"\d+", text)
        if not match:
            return None

        days = int(match.group(0))
        return days if days > 0 else None

    def validate_departure_location(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> Dict[Text, Any]:
        value = str(slot_value).strip() if slot_value is not None else ""

        if not value:
            dispatcher.utter_message(
                text="Please provide your departure location."
            )
            return {"departure_location": None}

        destination = tracker.get_slot("destination")
        if destination and value.casefold() == str(destination).strip().casefold():
            dispatcher.utter_message(
                text="Your departure and destination cannot be the same. Please provide a different departure location."
            )
            return {"departure_location": None}

        return {"departure_location": value}

    def validate_destination(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> Dict[Text, Any]:
        value = str(slot_value).strip() if slot_value is not None else ""

        if not value:
            dispatcher.utter_message(
                text="Please provide your destination."
            )
            return {"destination": None}

        departure = tracker.get_slot("departure_location")
        if departure and value.casefold() == str(departure).strip().casefold():
            dispatcher.utter_message(
                text="Your departure and destination cannot be the same. Please provide a different destination."
            )
            return {"destination": None}

        return {"destination": value}

    def validate_start_date(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> Dict[Text, Any]:
        parsed_start = self._parse_date(slot_value)

        if parsed_start is None:
            dispatcher.utter_message(
                text="Please provide a valid start date, for example 20 October 2026."
            )
            return {"start_date": None}

        end_date = tracker.get_slot("end_date")
        parsed_end = self._parse_date(end_date)

        if parsed_end and parsed_start > parsed_end:
            dispatcher.utter_message(
                text="The start date must be on or before the end date. Please provide a valid start date."
            )
            return {"start_date": None}

        return {"start_date": parsed_start.strftime("%Y-%m-%d")}

    def validate_end_date(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> Dict[Text, Any]:
        parsed_end = self._parse_date(slot_value)

        if parsed_end is None:
            dispatcher.utter_message(
                text="Please provide a valid end date, for example 24 October 2026."
            )
            return {"end_date": None}

        start_date = tracker.get_slot("start_date")
        parsed_start = self._parse_date(start_date)

        if parsed_start and parsed_end < parsed_start:
            dispatcher.utter_message(
                text="The end date must be on or after the start date. Please provide a valid end date."
            )
            return {"end_date": None}

        return {"end_date": parsed_end.strftime("%Y-%m-%d")}

    def validate_trip_duration(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> Dict[Text, Any]:
        days = self._parse_duration(slot_value)

        if days is None:
            dispatcher.utter_message(
                text="Please provide a positive whole number of travel days, for example 5."
            )
            return {"trip_duration": None}

        start_date = self._parse_date(tracker.get_slot("start_date"))
        end_date = self._parse_date(tracker.get_slot("end_date"))

        if start_date and end_date:
            expected_days = (end_date.date() - start_date.date()).days + 1
            if days != expected_days:
                dispatcher.utter_message(
                    text=(
                        f"Based on your dates, the trip duration is {expected_days} day(s). "
                        "Please provide the matching duration."
                    )
                )
                return {"trip_duration": None}

        return {"trip_duration": str(days)}

    def validate_budget(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> Dict[Text, Any]:
        amount = self._parse_budget(slot_value)

        if amount is None:
            dispatcher.utter_message(
                text="Please provide a positive budget, for example €600 or 600 euros."
            )
            return {"budget": None}

        return {"budget": f"{amount:.2f}"}

    def validate_sustainability_level(
        self,
        slot_value: Any,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> Dict[Text, Any]:
        value = str(slot_value).lower().strip()

        aliases = {
            "eco friendly": "high",
            "eco-friendly": "high",
            "most sustainable": "high",
            "very important": "high",
            "not very important": "low",
            "low environmental impact": "low",
        }
        value = aliases.get(value, value)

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
