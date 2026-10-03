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

            st.warning(
                "No flight options were found within your budget."
            )

        else:

            st.success(
                f"Found {len(results)} flight options within your budget."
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
                    f"€{data.get('budget', budget):,.0f}",
                )

            with summary4:
                st.metric(
                    "Preference",
                    sustainability_level.title(),
                )

            st.divider()

            # -------------------------------------------------
            # Ranking explanation
            # -------------------------------------------------

            st.subheader("⚖️ Ranking methodology")

            if sustainability_level == "high":

                price_weight = 0.30
                carbon_weight = 0.70

                explanation = (
                    "Carbon emissions have greater influence on the "
                    "ranking than price."
                )

            elif sustainability_level == "low":

                price_weight = 0.70
                carbon_weight = 0.30

                explanation = (
                    "Price has greater influence on the ranking "
                    "than carbon emissions."
                )

            else:

                price_weight = 0.50
                carbon_weight = 0.50

                explanation = (
                    "Price and carbon emissions have equal influence "
                    "on the ranking."
                )

            weight1, weight2 = st.columns(2)

            with weight1:

                st.metric(
                    "Price weight",
                    f"{price_weight * 100:.0f}%",
                )

            with weight2:

                st.metric(
                    "Carbon weight",
                    f"{carbon_weight * 100:.0f}%",
                )

            st.info(
                f"Your sustainability preference is "
                f"**{sustainability_level.upper()}**. "
                f"{explanation}"
            )

            st.caption(
                "The final EcoTravel score combines the normalized "
                "price score and carbon score using these weights."
            )

            st.divider()

            # -------------------------------------------------
            # Ranked results
            # -------------------------------------------------

            st.subheader("🏆 Ranked flight options")

            st.caption(
                "Flights are ordered by EcoTravel score. "
                "Higher scores indicate better performance according "
                "to your selected preference."
            )

            for index, flight in enumerate(
                results[:10],
                start=1,
            ):

                with st.container(border=True):

                    # -----------------------------------------
                    # Header
                    # -----------------------------------------

                    header_col, score_col = st.columns(
                        [4, 1]
                    )

                    with header_col:

                        ranking = flight.get(
                            "ranking",
                            index,
                        )

                        st.markdown(
                            f"### #{ranking} — "
                            f"{flight['airline']} "
                            f"{flight['flight_number']}"
                        )

                        st.write(
                            f"**{flight['origin']} → "
                            f"{flight['destination']}**"
                        )

                    with score_col:

                        final_score = flight.get(
                            "final_score",
                            None,
                        )

                        if final_score is not None:

                            st.metric(
                                "EcoTravel score",
                                f"{float(final_score):.3f}",
                            )

                        else:

                            st.metric(
                                "EcoTravel score",
                                "N/A",
                            )

                    # -----------------------------------------
                    # Main flight information
                    # -----------------------------------------

                    info1, info2, info3, info4 = st.columns(4)

                    with info1:

                        st.write("**Departure**")
                        st.write(
                            flight.get(
                                "departure",
                                "N/A",
                            )
                        )

                    with info2:

                        st.write("**Arrival**")
                        st.write(
                            flight.get(
                                "arrival",
                                "N/A",
                            )
                        )

                    with info3:

                        st.write("**Price**")

                        st.write(
                            f"{float(flight['price']):.2f} "
                            f"{flight['currency']}"
                        )

                    with info4:

                        st.write("**Estimated carbon**")

                        st.write(
                            f"{flight['carbon_kg']} kg CO₂"
                        )

                    # -----------------------------------------
                    # Duration
                    # -----------------------------------------

                    duration_minutes = flight.get(
                        "duration_minutes"
                    )

                    if duration_minutes is not None:

                        hours = int(
                            duration_minutes // 60
                        )

                        minutes = int(
                            duration_minutes % 60
                        )

                        if hours > 0:

                            duration_text = (
                                f"{hours}h {minutes}m"
                            )

                        else:

                            duration_text = (
                                f"{minutes}m"
                            )

                    else:

                        duration_text = "N/A"

                    st.write(
                        f"**Flight duration:** "
                        f"{duration_text}"
                    )

                    # -----------------------------------------
                    # Score breakdown
                    # -----------------------------------------

                    st.markdown(
                        "**Score breakdown**"
                    )

                    score1, score2 = st.columns(2)

                    with score1:

                        price_score = float(
                            flight.get(
                                "price_score",
                                0,
                            )
                        )

                        st.progress(
                            min(
                                max(
                                    price_score,
                                    0.0,
                                ),
                                1.0,
                            )
                        )

                        st.caption(
                            f"Price score: "
                            f"{price_score:.3f} "
                            f"× {price_weight:.0%} weight"
                        )

                    with score2:

                        carbon_score = float(
                            flight.get(
                                "carbon_score",
                                0,
                            )
                        )

                        st.progress(
                            min(
                                max(
                                    carbon_score,
                                    0.0,
                                ),
                                1.0,
                            )
                        )

                        st.caption(
                            f"Carbon score: "
                            f"{carbon_score:.3f} "
                            f"× {carbon_weight:.0%} weight"
                        )

                    # -----------------------------------------
                    # Ranking reason
                    # -----------------------------------------

                    ranking_reason = flight.get(
                        "ranking_reason"
                    )

                    if ranking_reason:

                        st.info(
                            f"**Why this flight ranks here:** "
                            f"{ranking_reason.capitalize()}."
                        )

            # -------------------------------------------------
            # Transparency
            # -------------------------------------------------

            st.divider()

            st.subheader(
                "ℹ️ How the EcoTravel ranking works"
            )

            st.write(
                "Each flight receives a normalized price score "
                "and carbon score. Lower prices and lower estimated "
                "carbon emissions produce higher scores."
            )

            st.write(
                "The two scores are then combined according to "
                "your sustainability preference:"
            )

            st.markdown(
                """
                - **Low:** 70% price + 30% carbon
                - **Medium:** 50% price + 50% carbon
                - **High:** 30% price + 70% carbon
                """
            )

            st.caption(
                f"Data source: "
                f"{data.get('source', 'unknown')}. "
                "Duffel test/sandbox data is not production availability."
            )
