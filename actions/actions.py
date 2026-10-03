from typing import Text, Dict, Any, List, Optional
from datetime import datetime, timezone
from pathlib import Path
import json
import re
import requests

from rasa_sdk import Action, Tracker
from rasa_sdk.events import SlotSet
from rasa_sdk.forms import FormValidationAction
from rasa_sdk.executor import CollectingDispatcher


class ValidateTripPlanningForm(FormValidationAction):
    def name(self) -> Text:
        return "validate_trip_planning_form"

    @staticmethod
    def _is_empty(value: Any) -> bool:
        """Treat all Rasa empty-slot representations as empty.

        Depending on the extraction path/version, an unset slot can arrive as
        None, an empty string, or an empty collection. Empty values must never
        be passed to the normal value validators during form activation.
        """
        if value is None:
            return True
        if isinstance(value, (list, tuple, set, dict)) and not value:
            return True
        return not str(value).strip()

    @staticmethod
    def _parse_date(value: Any) -> Optional[datetime]:
        if ValidateTripPlanningForm._is_empty(value):
            return None
        text = re.sub(r"(\d{1,2})(st|nd|rd|th)\b", r"\1", str(value).strip(), flags=re.I)
        for fmt in ("%d %B %Y", "%d %b %Y", "%B %d %Y", "%b %d %Y", "%d %B, %Y", "%d %b, %Y", "%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d-%m-%Y"):
            try:
                return datetime.strptime(text, fmt)
            except ValueError:
                pass
        return None

    @staticmethod
    def _parse_budget(value: Any) -> Optional[float]:
        if ValidateTripPlanningForm._is_empty(value):
            return None
        match = re.search(r"\d+(?:[.,]\d+)?", str(value).strip())
        if not match:
            return None
        try:
            amount = float(match.group(0).replace(",", "."))
            return amount if amount > 0 else None
        except ValueError:
            return None

    @staticmethod
    def _parse_duration(value: Any) -> Optional[int]:
        if ValidateTripPlanningForm._is_empty(value):
            return None
        match = re.search(r"\d+", str(value).strip())
        if not match:
            return None
        days = int(match.group(0))
        return days if days > 0 else None

    def validate_departure_location(self, slot_value, dispatcher, tracker, domain):
        if self._is_empty(slot_value):
            return {"departure_location": None}
        value = str(slot_value).strip()
        destination = tracker.get_slot("destination")
        if not self._is_empty(destination) and value.casefold() == str(destination).strip().casefold():
            dispatcher.utter_message(text="Your departure and destination cannot be the same. Please provide a different departure location.")
            return {"departure_location": None}
        return {"departure_location": value}

    def validate_destination(self, slot_value, dispatcher, tracker, domain):
        if self._is_empty(slot_value):
            return {"destination": None}
        value = str(slot_value).strip()
        departure = tracker.get_slot("departure_location")
        if not self._is_empty(departure) and value.casefold() == str(departure).strip().casefold():
            dispatcher.utter_message(text="Your departure and destination cannot be the same. Please provide a different destination.")
            return {"destination": None}
        return {"destination": value}

    def validate_start_date(self, slot_value, dispatcher, tracker, domain):
        if self._is_empty(slot_value):
            return {"start_date": None}
        parsed = self._parse_date(slot_value)
        if parsed is None:
            dispatcher.utter_message(text="Please provide a valid start date, for example 20 October 2026.")
            return {"start_date": None}
        end = self._parse_date(tracker.get_slot("end_date"))
        if end and parsed > end:
            dispatcher.utter_message(text="The start date must be on or before the end date. Please provide a valid start date.")
            return {"start_date": None}
        return {"start_date": parsed.strftime("%Y-%m-%d")}

    def validate_end_date(self, slot_value, dispatcher, tracker, domain):
        if self._is_empty(slot_value):
            return {"end_date": None}
        parsed = self._parse_date(slot_value)
        if parsed is None:
            dispatcher.utter_message(text="Please provide a valid end date, for example 24 October 2026.")
            return {"end_date": None}
        start = self._parse_date(tracker.get_slot("start_date"))
        if start and parsed < start:
            dispatcher.utter_message(text="The end date must be on or after the start date. Please provide a valid end date.")
            return {"end_date": None}
        return {"end_date": parsed.strftime("%Y-%m-%d")}

    def validate_trip_duration(self, slot_value, dispatcher, tracker, domain):
        if self._is_empty(slot_value):
            return {"trip_duration": None}
        days = self._parse_duration(slot_value)
        if days is None:
            dispatcher.utter_message(text="Please provide a positive whole number of travel days, for example 5.")
            return {"trip_duration": None}
        start = self._parse_date(tracker.get_slot("start_date"))
        end = self._parse_date(tracker.get_slot("end_date"))
        if start and end:
            expected = (end.date() - start.date()).days + 1
            if days != expected:
                dispatcher.utter_message(text=f"Based on your dates, the trip duration is {expected} day(s). Please provide the matching duration.")
                return {"trip_duration": None}
        return {"trip_duration": str(days)}

    def validate_budget(self, slot_value, dispatcher, tracker, domain):
        if self._is_empty(slot_value):
            return {"budget": None}
        amount = self._parse_budget(slot_value)
        if amount is None:
            dispatcher.utter_message(text="Please provide a positive budget, for example €600 or 600 euros.")
            return {"budget": None}
        return {"budget": f"{amount:.2f}"}

    def validate_sustainability_level(self, slot_value, dispatcher, tracker, domain):
        if self._is_empty(slot_value):
            return {"sustainability_level": None}
        value = str(slot_value).lower().strip()
        value = {"eco friendly": "high", "eco-friendly": "high", "most sustainable": "high", "very important": "high", "not very important": "low", "low environmental impact": "low"}.get(value, value)
        if value in {"low", "medium", "high"}:
            return {"sustainability_level": value}
        dispatcher.utter_message(text="Please choose low, medium, or high.")
        return {"sustainability_level": None}


class ActionResetTrip(Action):
    def name(self) -> Text:
        return "action_reset_trip"

    def run(self, dispatcher, tracker, domain) -> List[Dict[Text, Any]]:
        slot_names = ("departure_location", "destination", "start_date", "end_date", "trip_duration", "budget", "sustainability_level", "requested_slot")
        return [SlotSet(slot_name, None) for slot_name in slot_names]


class ActionSearchFlights(Action):
    def name(self) -> Text:
        return "action_search_flights"

    def run(self, dispatcher, tracker, domain) -> List[Dict[Text, Any]]:
        departure = tracker.get_slot("departure_location")
        destination = tracker.get_slot("destination")
        start_date = tracker.get_slot("start_date")
        sustainability = tracker.get_slot("sustainability_level") or "medium"
        budget = tracker.get_slot("budget")
        airport_codes = {"berlin": "BER", "amsterdam": "AMS", "london": "LHR", "prague": "PRG", "paris": "CDG", "rome": "FCO", "vienna": "VIE", "barcelona": "BCN", "tokyo": "NRT"}
        dep_code = airport_codes.get(str(departure).strip().lower(), str(departure).strip().upper())
        dest_code = airport_codes.get(str(destination).strip().lower(), str(destination).strip().upper())
        parsed_date = str(start_date)
        for fmt in ("%d %B %Y", "%d %b %Y", "%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y"):
            try:
                parsed_date = datetime.strptime(str(start_date), fmt).strftime("%Y-%m-%d")
                break
            except ValueError:
                pass
        match = re.search(r"\d+(?:[.,]\d+)?", str(budget or ""))
        if not match:
            dispatcher.utter_message(text="I couldn't understand the budget. Please provide an amount such as €600.")
            return []
        budget_value = float(match.group(0).replace(",", "."))
        try:
            response = requests.post("http://127.0.0.1:8000/flights/search", json={"departure": dep_code, "destination": dest_code, "date": parsed_date, "sustainability_level": sustainability, "budget": budget_value}, timeout=10)
            response.raise_for_status()
            data = response.json()
        except requests.RequestException as error:
            dispatcher.utter_message(text=f"Flight service request failed: {error}")
            return []
        results = data.get("results", [])
        if not results:
            dispatcher.utter_message(text=f"I couldn't find flight options for {departure} to {destination} on {parsed_date} within a budget of €{budget_value:.2f}.")
            return []
        message = f"✈️ I found {len(results)} flight option(s) from {departure} to {destination}.\n\nBudget: €{budget_value:.2f}\nSustainability preference: {sustainability}\n\n"
        for flight in results[:5]:
            message += f"**{flight.get('airline', 'Unknown')} {flight.get('flight_number', '')}**\n{flight.get('departure', 'N/A')} → {flight.get('arrival', 'N/A')} | {flight.get('price', 0)} {flight.get('currency', 'EUR')} | {flight.get('carbon_kg', 0)} kg CO₂e | EcoTravel score: {flight.get('final_score', 'N/A')}\n\n"
        message += f"Data source: {data.get('source', 'unknown')}."
        dispatcher.utter_message(text=message)
        return []


class ActionHumanHandover(Action):
    def name(self) -> Text:
        return "action_human_handover"

    @staticmethod
    def _display(value: Any) -> str:
        return "Not provided" if value is None or str(value).strip() == "" else str(value)

    def _conversation_context(self, tracker: Tracker) -> List[Dict[str, Any]]:
        context = []
        for event in tracker.events:
            if event.get("event") == "user":
                context.append({"speaker": "user", "text": event.get("text", ""), "intent": (event.get("parse_data") or {}).get("intent", {}).get("name"), "timestamp": event.get("timestamp")})
            elif event.get("event") == "bot":
                context.append({"speaker": "bot", "text": event.get("text", ""), "timestamp": event.get("timestamp")})
        return context

    def run(self, dispatcher, tracker, domain) -> List[Dict[Text, Any]]:
        trip = {"departure": self._display(tracker.get_slot("departure_location")), "destination": self._display(tracker.get_slot("destination")), "start_date": self._display(tracker.get_slot("start_date")), "end_date": self._display(tracker.get_slot("end_date")), "trip_duration": self._display(tracker.get_slot("trip_duration")), "budget": self._display(tracker.get_slot("budget")), "sustainability_level": self._display(tracker.get_slot("sustainability_level"))}
        record = {"handover_id": tracker.sender_id, "created_at_utc": datetime.now(timezone.utc).isoformat(), "reason": "User requested human travel advisor assistance", "trip_information": trip, "conversation_context": self._conversation_context(tracker)}
        try:
            with (Path(__file__).resolve().parent.parent / "handover_requests.jsonl").open("a", encoding="utf-8") as file:
                file.write(json.dumps(record, ensure_ascii=False) + "\n")
        except OSError as exc:
            dispatcher.utter_message(text=f"I can prepare the handover, but I could not save the local handover record ({exc}).")
            return []
        dispatcher.utter_message(text=("👤 Human advisor handover prepared.\n\nI have packaged your current trip details and conversation context for a travel advisor.\n\n" f"From: {trip['departure']}\nTo: {trip['destination']}\nStart: {trip['start_date']}\nEnd: {trip['end_date']}\nDuration: {trip['trip_duration']}\nBudget: {trip['budget']}\nSustainability preference: {trip['sustainability_level']}\n\nThe advisor handover has been recorded for this prototype."))
        return []


class ActionChangeInformation(Action):
    def name(self) -> Text:
        return "action_change_information"

    def run(self, dispatcher, tracker, domain):
        dispatcher.utter_message(text="Sure. Which part of your trip information would you like to change?", buttons=[
            {"title": "Departure", "payload": "I want to change my departure"}, {"title": "Destination", "payload": "I want to change my destination"}, {"title": "Dates", "payload": "I want to change my dates"}, {"title": "Budget", "payload": "I want to change my budget"}, {"title": "Sustainability", "payload": "I want to change my sustainability preference"},
        ])
        return []


class ActionPhase5Fallback(Action):
    def name(self) -> Text:
        return "action_phase5_fallback"

    def run(self, dispatcher, tracker, domain):
        dispatcher.utter_message(text="I didn't quite understand that. You can continue your trip, change trip information, find your trip options, or speak to a human advisor.", buttons=[
            {"title": "Plan my trip", "payload": "I want to plan a trip"}, {"title": "🔎 Find my trip options", "payload": "Can you find flights for me?"}, {"title": "Change information", "payload": "I want to change my trip information"}, {"title": "Human advisor", "payload": "I want to speak to a human"},
        ])
        return []
