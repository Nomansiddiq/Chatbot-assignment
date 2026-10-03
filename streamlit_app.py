import requests
import streamlit as st
from datetime import date


RASA_URL = "http://127.0.0.1:5005"
FLIGHT_API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="EcoTravel Advisor",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------
# Styling
# ---------------------------------------------------------
st.markdown(
    """
    <style>
    .block-container {max-width: 1180px; padding-top: 2rem;}
    .eco-card {
        border: 1px solid rgba(128,128,128,.25);
        border-radius: 14px;
        padding: 1rem 1.1rem;
        margin: .55rem 0;
    }
    .status-card {
        border-radius: 12px;
        padding: .8rem 1rem;
        background: rgba(46, 125, 50, .08);
        border: 1px solid rgba(46, 125, 50, .25);
    }
    .carbon-low {border-left: 6px solid #2e7d32;}
    .carbon-medium {border-left: 6px solid #f9a825;}
    .carbon-high {border-left: 6px solid #c62828;}
    .small-muted {font-size: .88rem; opacity: .72;}
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------
# Session state
# ---------------------------------------------------------
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "text": (
                "Hello! I'm EcoTravel Advisor. I can help you plan a more "
                "sustainable trip while considering your budget and preferences."
            ),
            "buttons": [],
        }
    ]

if "rasa_sender_id" not in st.session_state:
    st.session_state.rasa_sender_id = "streamlit_user"

if "handover" not in st.session_state:
    st.session_state.handover = False


# ---------------------------------------------------------
# Rasa REST client
# ---------------------------------------------------------
def rasa_message(text: str):
    """Send a message to Rasa and return its response messages."""
    response = requests.post(
        f"{RASA_URL}/webhooks/rest/webhook",
        json={
            "sender": st.session_state.rasa_sender_id,
            "message": text,
        },
        timeout=45,
    )
    response.raise_for_status()
    return response.json()


def add_rasa_messages(messages):
    """Render and store Rasa messages, including quick replies."""
    for item in messages:
        text = item.get("text", "")
        buttons = item.get("buttons", []) or []
        if not text and not buttons:
            continue

        st.session_state.messages.append(
            {
                "role": "assistant",
                "text": text,
                "buttons": buttons,
            }
        )

        # Phase 5 human-handover indicator.
        if "human advisor handover prepared" in text.casefold():
            st.session_state.handover = True


def send_to_rasa(text: str):
    """Add the user message, call Rasa, and store the response."""
    st.session_state.messages.append(
        {"role": "user", "text": text, "buttons": []}
    )
    try:
        responses = rasa_message(text)
        add_rasa_messages(responses)
    except requests.RequestException as error:
        st.session_state.messages.append(
            {
                "role": "assistant",
                "text": (
                    "I can't reach the chatbot service right now. "
                    "Please make sure the Rasa server is running on port 5005."
                ),
                "buttons": [],
            }
        )
        st.session_state.last_error = str(error)


# ---------------------------------------------------------
# Sidebar: connection + accessibility controls
# ---------------------------------------------------------
with st.sidebar:
    st.header("🌱 EcoTravel Advisor")
    st.caption("Sustainable travel planning prototype")

    st.divider()
    st.subheader("Services")
    st.write(f"Rasa: `{RASA_URL}`")
    st.write(f"Flight API: `{FLIGHT_API_URL}`")

    if st.session_state.handover:
        st.markdown(
            '<div class="status-card"><b>👤 Human advisor</b><br>'
            "Your conversation context has been prepared for handover."
            "</div>",
            unsafe_allow_html=True,
        )

    st.divider()
    if st.button("🗑️ Start new conversation", use_container_width=True):
        st.session_state.messages = [
            {
                "role": "assistant",
                "text": (
                    "Hello! I'm EcoTravel Advisor. I can help you plan a more "
                    "sustainable trip while considering your budget and preferences."
                ),
                "buttons": [],
            }
        ]
        st.session_state.rasa_sender_id = f"streamlit_user_{id(st.session_state)}"
        st.session_state.handover = False
        st.rerun()

    st.caption(
        "Accessibility: clear labels, keyboard-friendly Streamlit controls, "
        "high-level status indicators, and text alternatives for colour coding."
    )


# ---------------------------------------------------------
# Header
# ---------------------------------------------------------
st.title("🌱 EcoTravel Advisor")
st.write(
    "Plan a trip through a conversational interface, then compare sustainable "
    "travel options using the flight service."
)

chat_tab, flights_tab = st.tabs(["💬 Chatbot", "✈️ Flight recommendations"])


# =========================================================
# CHATBOT UI
# =========================================================
with chat_tab:
    st.subheader("Travel assistant")
    st.caption(
        "Use the quick replies when available, or type naturally. "
        "You can also change trip information or request a human advisor."
    )

    # Conversation transcript.
    for index, message in enumerate(st.session_state.messages):
        role = message["role"]
        avatar = "🤖" if role == "assistant" else "👤"
        with st.chat_message(role, avatar=avatar):
            if message["text"]:
                st.markdown(message["text"])

            buttons = message.get("buttons", [])
            if buttons:
                st.caption("Quick replies")
                columns = st.columns(min(len(buttons), 4))
                for button_index, button in enumerate(buttons):
                    title = button.get("title", "Choose")
                    payload = button.get("payload", title)
                    with columns[button_index % len(columns)]:
                        if st.button(
                            title,
                            key=f"reply_{index}_{button_index}",
                            use_container_width=True,
                        ):
                            send_to_rasa(payload)
                            st.rerun()

    user_input = st.chat_input("Type your message…")
    if user_input:
        send_to_rasa(user_input.strip())
        st.rerun()

    if st.session_state.get("last_error"):
        with st.expander("Connection details"):
            st.code(st.session_state.last_error)


# =========================================================
# FLIGHT RECOMMENDATION UI
# =========================================================
with flights_tab:
    st.subheader("✈️ Sustainable flight recommendations")
    st.caption(
        "Search results are filtered by budget and ranked using price and "
        "estimated carbon emissions."
    )

    col1, col2 = st.columns(2)
    with col1:
        departure = st.text_input(
            "Departure airport",
            value="BER",
            help="IATA airport code, for example BER or LHR.",
        )
    with col2:
        destination = st.text_input(
            "Destination airport",
            value="LHR",
            help="IATA airport code, for example BER or LHR.",
        )

    col3, col4, col5 = st.columns(3)
    with col3:
        travel_date = st.date_input("Travel date", value=date.today())
    with col4:
        sustainability_level = st.selectbox(
            "Sustainability preference",
            ["low", "medium", "high"],
            index=1,
        )
    with col5:
        budget = st.number_input(
            "Budget (€)", min_value=0.0, value=600.0, step=50.0
        )

    search = st.button(
        "🔎 Search flights",
        type="primary",
        use_container_width=True,
        key="flight_search",
    )

    if search:
        payload = {
            "departure": departure.strip().upper(),
            "destination": destination.strip().upper(),
            "date": travel_date.strftime("%Y-%m-%d"),
            "sustainability_level": sustainability_level,
            "budget": budget,
        }

        try:
            with st.spinner("Searching for flight options…"):
                response = requests.post(
                    f"{FLIGHT_API_URL}/flights/search",
                    json=payload,
                    timeout=30,
                )
            response.raise_for_status()
            data = response.json()
        except requests.RequestException as error:
            st.error(
                "Could not connect to the EcoTravel flight API. "
                "Make sure the FastAPI service is running on port 8000."
            )
            st.code(str(error))
        else:
            results = data.get("results", [])
            if not results:
                st.warning("No flight options were found within your budget.")
            else:
                st.success(
                    f"Found {len(results)} flight option(s) within your budget."
                )

                s1, s2, s3, s4 = st.columns(4)
                s1.metric("Flights", len(results))
                s2.metric(
                    "Route",
                    f"{data.get('departure', departure)} → "
                    f"{data.get('destination', destination)}",
                )
                s3.metric("Budget", f"€{data.get('budget', budget):,.0f}")
                s4.metric("Preference", sustainability_level.title())

                if sustainability_level == "high":
                    price_weight, carbon_weight = 0.30, 0.70
                    explanation = "Carbon emissions have greater influence on ranking than price."
                elif sustainability_level == "low":
                    price_weight, carbon_weight = 0.70, 0.30
                    explanation = "Price has greater influence on ranking than carbon emissions."
                else:
                    price_weight, carbon_weight = 0.50, 0.50
                    explanation = "Price and carbon emissions have equal influence on ranking."

                st.divider()
                st.subheader("⚖️ Ranking methodology")
                w1, w2 = st.columns(2)
                w1.metric("Price weight", f"{price_weight:.0%}")
                w2.metric("Carbon weight", f"{carbon_weight:.0%}")
                st.info(
                    f"Preference: **{sustainability_level.upper()}**. {explanation}"
                )

                st.divider()
                st.subheader("🏆 Ranked options")

                for index, flight in enumerate(results[:10], start=1):
                    carbon = float(flight.get("carbon_kg", 0) or 0)
                    if carbon <= 100:
                        carbon_class = "carbon-low"
                        carbon_label = "🟢 Low emissions"
                    elif carbon <= 250:
                        carbon_class = "carbon-medium"
                        carbon_label = "🟠 Moderate emissions"
                    else:
                        carbon_class = "carbon-high"
                        carbon_label = "🔴 High emissions"

                    ranking = flight.get("ranking", index)
                    score = flight.get("final_score")

                    st.markdown(
                        f'<div class="eco-card {carbon_class}">',
                        unsafe_allow_html=True,
                    )
                    h1, h2 = st.columns([4, 1])
                    with h1:
                        st.markdown(
                            f"### #{ranking} — {flight.get('airline', 'Unknown')} "
                            f"{flight.get('flight_number', '')}"
                        )
                        st.write(
                            f"**{flight.get('origin', departure)} → "
                            f"{flight.get('destination', destination)}**"
                        )
                    with h2:
                        st.metric(
                            "EcoTravel score",
                            f"{float(score):.3f}" if score is not None else "N/A",
                        )

                    i1, i2, i3, i4 = st.columns(4)
                    i1.write(f"**Price**\n\n{float(flight.get('price', 0)):.2f} {flight.get('currency', 'EUR')}")
                    i2.write(f"**Carbon**\n\n{carbon:.1f} kg CO₂e")
                    i3.write(f"**Departure**\n\n{flight.get('departure', 'N/A')}")
                    i4.write(f"**Arrival**\n\n{flight.get('arrival', 'N/A')}")
                    st.markdown(f"**{carbon_label}**")

                    price_score = float(flight.get("price_score", 0) or 0)
                    carbon_score = float(flight.get("carbon_score", 0) or 0)
                    b1, b2 = st.columns(2)
                    with b1:
                        st.progress(max(0.0, min(price_score, 1.0)))
                        st.caption(f"Price score: {price_score:.3f} × {price_weight:.0%}")
                    with b2:
                        st.progress(max(0.0, min(carbon_score, 1.0)))
                        st.caption(f"Carbon score: {carbon_score:.3f} × {carbon_weight:.0%}")

                    reason = flight.get("ranking_reason")
                    if reason:
                        st.info(f"**Why this option ranks here:** {reason}")
                    st.markdown("</div>", unsafe_allow_html=True)

                st.divider()
                st.subheader("ℹ️ Methodology")
                st.write(
                    "Lower price and lower estimated carbon emissions produce "
                    "higher normalized scores. The final score combines those "
                    "scores using the selected sustainability preference."
                )
                st.markdown(
                    "- **Low:** 70% price + 30% carbon\n"
                    "- **Medium:** 50% price + 50% carbon\n"
                    "- **High:** 30% price + 70% carbon"
                )
                st.caption(
                    f"Data source: {data.get('source', 'unknown')}. "
                    "Test/sandbox data is not production availability."
                )
