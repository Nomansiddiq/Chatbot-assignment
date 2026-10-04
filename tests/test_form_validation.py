from types import SimpleNamespace

from actions.actions import ValidateTripPlanningForm


class Dispatcher:
    def __init__(self):
        self.messages = []

    def utter_message(self, **kwargs):
        self.messages.append(kwargs)


class Tracker:
    def __init__(self, slots=None):
        self.slots = slots or {}

    def get_slot(self, name):
        return self.slots.get(name)


def test_date_and_budget_parsers_accept_expected_user_formats():
    assert ValidateTripPlanningForm._parse_date("20 October 2026").strftime("%Y-%m-%d") == "2026-10-20"
    assert ValidateTripPlanningForm._parse_date("20th October 2026").strftime("%Y-%m-%d") == "2026-10-20"
    assert ValidateTripPlanningForm._parse_date("2026-10-20").strftime("%Y-%m-%d") == "2026-10-20"
    assert ValidateTripPlanningForm._parse_budget("€600") == 600
    assert ValidateTripPlanningForm._parse_budget("600 euros") == 600
    assert ValidateTripPlanningForm._parse_duration("5 days") == 5


def test_empty_slots_are_kept_empty_during_form_activation():
    validator = ValidateTripPlanningForm()
    dispatcher = Dispatcher()
    tracker = Tracker()

    assert validator.validate_departure_location(None, dispatcher, tracker, {}) == {"departure_location": None}
    assert validator.validate_destination("", dispatcher, tracker, {}) == {"destination": None}
    assert validator.validate_start_date([], dispatcher, tracker, {}) == {"start_date": None}
    assert validator.validate_end_date(None, dispatcher, tracker, {}) == {"end_date": None}
    assert validator.validate_trip_duration("", dispatcher, tracker, {}) == {"trip_duration": None}
    assert validator.validate_budget(None, dispatcher, tracker, {}) == {"budget": None}
    assert validator.validate_sustainability_level(None, dispatcher, tracker, {}) == {"sustainability_level": None}
    assert dispatcher.messages == []


def test_same_departure_and_destination_is_rejected():
    validator = ValidateTripPlanningForm()
    dispatcher = Dispatcher()
    tracker = Tracker({"destination": "Berlin"})

    result = validator.validate_departure_location("Berlin", dispatcher, tracker, {})

    assert result == {"departure_location": None}
    assert "cannot be the same" in dispatcher.messages[-1]["text"]


def test_end_date_before_start_date_is_rejected():
    validator = ValidateTripPlanningForm()
    dispatcher = Dispatcher()
    tracker = Tracker({"start_date": "2026-10-20"})

    result = validator.validate_end_date("19 October 2026", dispatcher, tracker, {})

    assert result == {"end_date": None}
    assert "on or after" in dispatcher.messages[-1]["text"]


def test_duration_must_match_inclusive_date_range():
    validator = ValidateTripPlanningForm()
    dispatcher = Dispatcher()
    tracker = Tracker({"start_date": "2026-10-20", "end_date": "2026-10-22"})

    result = validator.validate_trip_duration("2", dispatcher, tracker, {})

    assert result == {"trip_duration": None}
    assert "3 day(s)" in dispatcher.messages[-1]["text"]


def test_sustainability_aliases_are_normalised():
    validator = ValidateTripPlanningForm()
    dispatcher = Dispatcher()
    tracker = Tracker()

    assert validator.validate_sustainability_level("eco friendly", dispatcher, tracker, {}) == {"sustainability_level": "high"}
    assert validator.validate_sustainability_level("medium", dispatcher, tracker, {}) == {"sustainability_level": "medium"}

    invalid = validator.validate_sustainability_level("maximum", dispatcher, tracker, {})
    assert invalid == {"sustainability_level": None}
    assert "low, medium, or high" in dispatcher.messages[-1]["text"]
