import requests
import streamlit as st


API_URL = "http://127.0.0.1:8000"


st.set_page_config(
    page_title="EcoTravel Advisor",
    page_icon="✈️",
    layout="wide",
)


st.title("✈️ EcoTravel Advisor")
st.write(
    "Find flight options based on price, estimated carbon emissions, "
    "and your sustainability preference."
)


# ---------------------------------------------------------
# Search form
# ---------------------------------------------------------

st.subheader("Search for a flight")

col1, col2 = st.columns(2)

with col1:
    departure = st.text_input(
        "Departure airport",
        value="BER",
        help="Use an IATA airport code, e.g. BER, LHR, CDG.",
    )

with col2:
    destination = st.text_input(
        "Destination airport",
        value="LHR",
        help="Use an IATA airport code, e.g. BER, LHR, CDG.",
    )


col3, col4, col5 = st.columns(3)

with col3:
    travel_date = st.date_input(
        "Travel date"
    )

with col4:
    sustainability_level = st.selectbox(
        "Sustainability preference",
        ["low", "medium", "high"],
        index=1,
    )

with col5:
    budget = st.number_input(
        "Budget (€)",
        min_value=0.0,
        value=600.0,
        step=50.0,
    )


search = st.button(
    "🔎 Search flights",
    type="primary",
    use_container_width=True,
)


# ---------------------------------------------------------
# Search API
# ---------------------------------------------------------

if search:

    payload = {
        "departure": departure.strip().upper(),
        "destination": destination.strip().upper(),
        "date": travel_date.strftime("%Y-%m-%d"),
        "sustainability_level": sustainability_level,
        "budget": budget,
    }
    # Ranking weights
    if sustainability_level == "high":
        price_weight = 0.30
        carbon_weight = 0.70

    elif sustainability_level == "low":
        price_weight = 0.70
        carbon_weight = 0.30

    else:
        price_weight = 0.50
        carbon_weight = 0.50

    try:
        with st.spinner("Searching for flight options..."):

            response = requests.post(
                f"{API_URL}/flights/search",
                json=payload,
                timeout=30,
            )

        response.raise_for_status()

        data = response.json()

    except requests.RequestException as error:

        st.error(
            "Could not connect to the EcoTravel API. "
            "Make sure FastAPI is running on port 8000."
        )

        st.code(str(error))

    else:

        results = data.get("results", [])

        if not results:
            st.warning("No flight options were found.")
        else:

            st.success(
                f"Found {len(results)} flight options."
            )

            # -------------------------------------------------
            # Summary
            # -------------------------------------------------

            summary1, summary2, summary3, summary4 = st.columns(4)

            with summary1:
                st.metric(
                    "Flights",
                    len(results),
                )

            with summary2:
                st.metric(
                    "Route",
                    f"{data['departure']} → {data['destination']}",
                )

            with summary3:
                st.metric(
                    "Budget",
                    f"€{budget:,.0f}",
                )

            with summary4:
                st.metric(
                    "Preference",
                    sustainability_level.title(),
                )

            st.divider()

            # -------------------------------------------------
            # Ranked results
            # -------------------------------------------------

            st.subheader("Ranked flight options")

            for index, flight in enumerate(results[:10], start=1):

                with st.container(border=True):

                    header_col, score_col = st.columns([4, 1])

                    with header_col:

                        st.markdown(
                            f"### #{index} — "
                            f"{flight['airline']} "
                            f"{flight['flight_number']}"
                        )

                        st.write(
                            f"**{flight['origin']} → "
                            f"{flight['destination']}**"
                        )

                    with score_col:

                        st.metric(
                            "EcoTravel score",
                            flight.get("final_score", "N/A"),
                        )

                    info1, info2, info3, info4 = st.columns(4)

                    with info1:
                        st.write("**Departure**")
                        st.write(flight["departure"])

                    with info2:
                        st.write("**Arrival**")
                        st.write(flight["arrival"])

                    with info3:
                        st.write("**Price**")
                        st.write(
                            f"{flight['price']} "
                            f"{flight['currency']}"
                        )

                    with info4:
                        st.write("**Estimated carbon**")
                        st.write(
                            f"{flight['carbon_kg']} kg CO₂"
                        )

                    score1, score2 = st.columns(2)

                    with score1:
                        st.progress(
                            min(
                                max(
                                    float(
                                        flight.get(
                                            "price_score",
                                            0,
                                        )
                                    ),
                                    0.0,
                                ),
                                1.0,
                            )
                        )
                        st.caption(
                            f"Price contribution: "
                            f"{flight.get('price_score', 'N/A')} "
                            f"× {price_weight:.0%}"
                        )

                    with score2:
                        st.progress(
                            min(
                                max(
                                    float(
                                        flight.get(
                                            "carbon_score",
                                            0,
                                        )
                                    ),
                                    0.0,
                                ),
                                1.0,
                            )
                        )
                        st.caption(
                            f"Carbon score: "
                            f"{flight.get('carbon_score', 'N/A')}"
                            f"× {carbon_weight:.0%}"
                        )

            st.divider()

            # -------------------------------------------------
            # Transparency
            # -------------------------------------------------

            st.divider()

            st.subheader("How the EcoTravel ranking works")

            st.write(
                "Flights are ranked using two transparent components: "
                "ticket price and estimated carbon emissions. "
                "The sustainability preference determines how much each component contributes."
            )

            # Determine the weights used by the ranking function
            if sustainability_level == "high":
                price_weight = 0.30
                carbon_weight = 0.70
                preference_text = (
                    "Carbon emissions have a higher weight than price."
                )

            elif sustainability_level == "low":
                price_weight = 0.70
                carbon_weight = 0.30
                preference_text = (
                    "Price has a higher weight than carbon emissions."
                )

            else:
                price_weight = 0.50
                carbon_weight = 0.50
                preference_text = (
                    "Price and carbon emissions have equal weight."
                )

            # Display weighting
            weight1, weight2 = st.columns(2)

            with weight1:
                st.metric(
                    "Price weight",
                    f"{price_weight:.0%}",
                )

            with weight2:
                st.metric(
                    "Carbon weight",
                    f"{carbon_weight:.0%}",
                )

            st.info(
                f"**{sustainability_level.title()} sustainability preference:** "
                f"{preference_text}"
            )

            st.markdown(
                """
            ### Score calculation

            Each flight receives two normalized scores:

            - **Price score:** lower price → higher score
            - **Carbon score:** lower estimated emissions → higher score

            The final EcoTravel score is calculated as:

            **Final score = (Price score × Price weight) + "
            " (Carbon score × Carbon weight)**

            This means the ranking is based on an explicit and reproducible formula.
            """
            )

            # -------------------------------------------------
            # Data source
            # -------------------------------------------------

            st.caption(
                f"Data source: {data.get('source', 'unknown')}. "
                "Duffel test/sandbox data is not production availability."
            )
