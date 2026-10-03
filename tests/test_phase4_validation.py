import unittest

from actions.actions import ValidateTripPlanningForm


class DummyDispatcher:
    def __init__(self):
        self.messages = []

    def utter_message(self, text=None, **kwargs):
        self.messages.append(text)


class DummyTracker:
    def __init__(self, slots=None):
        self.slots = slots or {}

    def get_slot(self, name):
        return self.slots.get(name)


class Phase4ValidationTests(unittest.TestCase):

    def setUp(self):
        self.validator = ValidateTripPlanningForm()
        self.dispatcher = DummyDispatcher()

    def test_date_parser_accepts_supported_formats(self):
        self.assertIsNotNone(
            self.validator._parse_date("20 October 2026")
        )
        self.assertIsNotNone(
            self.validator._parse_date("20th October 2026")
        )
        self.assertIsNotNone(
            self.validator._parse_date("2026-10-20")
        )

    def test_budget_parser_requires_positive_number(self):
        self.assertEqual(
            self.validator._parse_budget("€600"),
            600.0,
        )
        self.assertEqual(
            self.validator._parse_budget("600 euros"),
            600.0,
        )
        self.assertIsNone(self.validator._parse_budget("0 euros"))
        self.assertIsNone(self.validator._parse_budget("free"))

    def test_duration_parser_requires_positive_whole_number(self):
        self.assertEqual(
            self.validator._parse_duration("5 days"),
            5,
        )
        self.assertIsNone(self.validator._parse_duration("0 days"))
        self.assertIsNone(self.validator._parse_duration("unknown"))

    def test_start_date_cannot_be_after_end_date(self):
        result = self.validator.validate_start_date(
            "25 October 2026",
            self.dispatcher,
            DummyTracker({"end_date": "22 October 2026"}),
            {},
        )

        self.assertIsNone(result["start_date"])
        self.assertTrue(self.dispatcher.messages)

    def test_end_date_cannot_be_before_start_date(self):
        result = self.validator.validate_end_date(
            "19 October 2026",
            self.dispatcher,
            DummyTracker({"start_date": "20 October 2026"}),
            {},
        )

        self.assertIsNone(result["end_date"])
        self.assertTrue(self.dispatcher.messages)

    def test_duration_must_match_dates(self):
        result = self.validator.validate_trip_duration(
            "5",
            self.dispatcher,
            DummyTracker({
                "start_date": "2026-10-20",
                "end_date": "2026-10-22",
            }),
            {},
        )

        self.assertIsNone(result["trip_duration"])
        self.assertIn("3 day(s)", self.dispatcher.messages[-1])

    def test_matching_duration_is_accepted(self):
        result = self.validator.validate_trip_duration(
            "3 days",
            self.dispatcher,
            DummyTracker({
                "start_date": "2026-10-20",
                "end_date": "2026-10-22",
            }),
            {},
        )

        self.assertEqual(result["trip_duration"], "3")

    def test_same_departure_and_destination_is_rejected(self):
        result = self.validator.validate_destination(
            "Berlin",
            self.dispatcher,
            DummyTracker({"departure_location": "Berlin"}),
            {},
        )

        self.assertIsNone(result["destination"])
        self.assertTrue(self.dispatcher.messages)

    def test_sustainability_levels_are_normalized(self):
        result = self.validator.validate_sustainability_level(
            "HIGH",
            self.dispatcher,
            DummyTracker(),
            {},
        )
        self.assertEqual(result["sustainability_level"], "high")

        result = self.validator.validate_sustainability_level(
            "eco friendly",
            self.dispatcher,
            DummyTracker(),
            {},
        )
        self.assertEqual(result["sustainability_level"], "high")


if __name__ == "__main__":
    unittest.main()
