from types import SimpleNamespace

import requests

import actions.actions as actions_module
from actions.actions import ActionSearchFlights


class Dispatcher:
    def __init__(self):
        self.messages = []

    def utter_message(self, **kwargs):
        self.messages.append(kwargs)


class Tracker:
    def __init__(self, slots):
        self.slots = slots
        self.sender_id = "phase6-test"
        self.events = []

    def get_slot(self, name):
        return self.slots.get(name)


def test_action_search_flights_handles_api_connection_failure(monkeypatch):
    def fail_request(*args, **kwargs):
        raise requests.ConnectionError("service unavailable")

    monkeypatch.setattr(actions_module.requests, "post", fail_request)

    dispatcher = Dispatcher()
    tracker = Tracker(
        {
            "departure_location": "Berlin",
            "destination": "London",
            "start_date": "2026-10-20",
            "budget": "600.00",
            "sustainability_level": "medium",
        }
    )

    events = ActionSearchFlights().run(dispatcher, tracker, {})

    assert events == []
    assert dispatcher.messages
    assert "Flight service request failed" in dispatcher.messages[-1]["text"]


def test_action_search_flights_handles_empty_api_results(monkeypatch):
    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {"results": [], "source": "test"}

    monkeypatch.setattr(actions_module.requests, "post", lambda *args, **kwargs: Response())

    dispatcher = Dispatcher()
    tracker = Tracker(
        {
            "departure_location": "Berlin",
            "destination": "London",
            "start_date": "2026-10-20",
            "budget": "50.00",
            "sustainability_level": "low",
        }
    )

    events = ActionSearchFlights().run(dispatcher, tracker, {})

    assert events == []
    assert "couldn't find flight options" in dispatcher.messages[-1]["text"]
