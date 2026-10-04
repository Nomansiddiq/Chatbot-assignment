from pathlib import Path


STREAMLIT_SOURCE = Path("streamlit_app.py").read_text(encoding="utf-8")


def test_completed_trip_has_explicit_search_button():
    assert "Find my trip options" in STREAMLIT_SOURCE
    assert "search_completed_trip" in STREAMLIT_SOURCE
    assert "search_trip_options()" in STREAMLIT_SOURCE


def test_quick_start_covers_main_entry_points():
    assert "I want to plan a trip" in STREAMLIT_SOURCE
    assert "I want to book a trip" in STREAMLIT_SOURCE
    assert "What transport options do I have" in STREAMLIT_SOURCE
    assert "I want to speak to a human" in STREAMLIT_SOURCE


def test_accessibility_text_alternatives_are_present():
    assert "text alternatives for colour coding" in STREAMLIT_SOURCE
    assert "use_container_width=True" in STREAMLIT_SOURCE
    assert "st.caption" in STREAMLIT_SOURCE
