from typing import Text, Dict, Any, List

from rasa_sdk import Action, Tracker
from rasa_sdk.events import SlotSet
from rasa_sdk.executor import CollectingDispatcher


class ActionChangeInformation(Action):
    """Reset one trip field and return control to the trip form."""

    TARGETS = {
        "departure": "departure_location",
        "departure location": "departure_location",
        "destination": "destination",
        "start date": "start_date",
        "departure date": "start_date",
        "end date": "end_date",
        "return date": "end_date",
        "dates": "start_date",
        "duration": "trip_duration",
        "trip duration": "trip_duration",
        "days": "trip_duration",
        "budget": "budget",
        "sustainability": "sustainability_level",
        "sustainability preference": "sustainability_level",
    }

    PROMPTS = {
        "departure_location": "Okay, let's change your departure location. Where will you be travelling from?",
        "destination": "Okay, let's change your destination. Where would you like to travel to?",
        "start_date": "Okay, let's change your start date. When would you like your trip to start?",
        "end_date": "Okay, let's change your end date. When will your trip end?",
        "trip_duration": "Okay, let's change the trip duration. How many days will you be travelling?",
        "budget": "Okay, let's change your budget. What is your approximate budget?",
        "sustainability_level": "Okay, let's change your sustainability preference. Choose low, medium, or high.",
    }

    def name(self) -> Text:
        return "action_change_information"

    @classmethod
    def _target_from_text(cls, text: str) -> str | None:
        lowered = (text or "").casefold()
        for phrase, slot in cls.TARGETS.items():
            if phrase in lowered:
                return slot
        return None

    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        text = tracker.latest_message.get("text", "")
        target = self._target_from_text(text)

        if target is None:
            dispatcher.utter_message(
                text="Sure. You can change your departure, destination, dates, duration, budget, or sustainability preference. Tell me which one you want to change."
            )
            return []

        dispatcher.utter_message(text=self.PROMPTS[target])
        return [
            SlotSet(target, None),
            SlotSet("requested_slot", target),
        ]


class ActionPhase5Fallback(Action):
    """Provide a useful fallback without losing the current trip context."""

    def name(self) -> Text:
        return "action_phase5_fallback"

    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any],
    ) -> List[Dict[Text, Any]]:
        dispatcher.utter_message(
            text="I didn't quite understand that. You can continue your trip, change trip information, ask about transport, or speak to a human advisor.",
            buttons=[
                {"title": "Plan my trip", "payload": "/plan_trip"},
                {"title": "Change information", "payload": "/change_information"},
                {"title": "Transport", "payload": "/ask_transport"},
                {"title": "Human advisor", "payload": "/request_human"},
            ],
        )
        return []
