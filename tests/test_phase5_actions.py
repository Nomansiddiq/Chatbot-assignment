from actions.phase5_actions import ActionChangeInformation


def test_change_target_detection():
    assert ActionChangeInformation._target_from_text("change my destination") == "destination"
    assert ActionChangeInformation._target_from_text("change my budget") == "budget"
    assert ActionChangeInformation._target_from_text("change the dates") == "start_date"
    assert ActionChangeInformation._target_from_text("change sustainability preference") == "sustainability_level"
    assert ActionChangeInformation._target_from_text("I want to change my departure location") == "departure_location"


def test_unknown_change_target_is_none():
    assert ActionChangeInformation._target_from_text("I want to change something") is None
