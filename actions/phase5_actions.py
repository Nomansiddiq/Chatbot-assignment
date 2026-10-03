from typing import Text, Dict, Any, List, Optional

from rasa_sdk import Action, Tracker
from rasa_sdk.events import FollowupAction, SlotSet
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

    def name(self) -> Text:
        return "action_change_information"

    @classmethod
    def _target_from_text(cls, text: str) -> Optional[str]:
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

        return [
            SlotSet(target, None),
            SlotSet("requested_slot", target),
            FollowupAction("trip_planning_form"),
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
                {"title": "Plan my trip", "payload": "I want to plan a trip"},
                {"title": "Change information", "payload": "I want to change my trip information"},
                {"title": "Transport", "payload": "I want to book a flight"},
                {"title": "Human advisor", "payload": "I want to speak to a human"},
            ],
        )
        return []
