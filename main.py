import pandas as pd
import streamlit as st

from atr_scraper import scrape_atr_racecard
from tipster import ModelWeights, analyse_runners

st.set_page_config(page_title="Horse Racing Tipster", layout="wide")
st.title("🐎 Pro Tipster Race Analysis")
st.caption(
    "Scrape an At The Races racecard, score runners using key pro-tipster factors, and rank by EV."
)

with st.sidebar:
    st.header("Model Weights")
    form_w = st.slider("Form", 0.0, 1.0, 0.30, 0.05)
    trainer_w = st.slider("Trainer", 0.0, 1.0, 0.15, 0.05)
    jockey_w = st.slider("Jockey", 0.0, 1.0, 0.15, 0.05)
    course_w = st.slider("Course", 0.0, 1.0, 0.10, 0.05)
    distance_w = st.slider("Distance", 0.0, 1.0, 0.10, 0.05)
    age_w = st.slider("Age profile", 0.0, 1.0, 0.10, 0.05)
    weight_w = st.slider("Weight", 0.0, 1.0, 0.10, 0.05)

racecard_url = st.text_input(
    "At The Races racecard URL",
    placeholder="https://www.attheraces.com/racecard/...",
)

if st.button("Analyse Race"):
    if not racecard_url.strip():
        st.error("Please enter a racecard URL.")
    else:
        try:
            with st.spinner("Scraping racecard and computing value analysis..."):
                runners = scrape_atr_racecard(racecard_url.strip())

            if not runners:
                st.warning(
                    "No runners were extracted. ATR page structure may vary; try another racecard page."
                )
            else:
                df = pd.DataFrame([r.to_dict() for r in runners])
                weights = ModelWeights(
                    form=form_w,
                    trainer=trainer_w,
                    jockey=jockey_w,
                    course=course_w,
                    distance=distance_w,
                    age=age_w,
                    weight=weight_w,
                )
                scored = analyse_runners(df, weights)

                st.subheader("Top Value Bets")
                st.dataframe(
                    scored[
                        [
                            "name",
                            "odds_fractional",
                            "decimal_odds",
                            "model_prob",
                            "market_prob",
                            "value_edge",
                            "ev",
                            "trainer",
                            "jockey",
                            "form",
                            "atr_tip",
                        ]
                    ],
                    use_container_width=True,
                )

                best = scored.iloc[0]
                st.success(
                    f"Best model value: {best['name']} | EV: {best['ev']:.3f} | "
                    f"Model probability: {best['model_prob']:.1%}"
                )

                with st.expander("Methodology"):
                    st.markdown(
                        """
- **Model probability** is derived from a weighted score using form, trainer, jockey,
  course, distance, age profile, and carried weight.
- **Market probability** is computed from fractional odds (`1 / decimal_odds`).
- **Expected value (EV)** for 1 unit stake is: `p*(odds-1) - (1-p)`.
- Positive EV indicates a theoretical value bet.
                        """
                    )
        except Exception as exc:
            st.exception(exc)

st.divider()
st.subheader("Manual Runner Data (optional)")
st.caption(
    "Paste CSV if you want to override or test with your own runners. Required columns: name, odds_fractional."
)
manual = st.text_area(
    "CSV input",
    placeholder=(
        "name,odds_fractional,form,trainer_win_pct,jockey_win_pct,course_win_pct,distance_win_pct,age,weight_lbs\n"
        "Horse A,5/1,2312,18,14,20,25,5,126"
    ),
    height=140,
)

if st.button("Analyse Manual CSV"):
    try:
        from io import StringIO

        data = pd.read_csv(StringIO(manual))
        scored = analyse_runners(data)
        st.dataframe(scored, use_container_width=True)
    except Exception as exc:
        st.exception(exc)
