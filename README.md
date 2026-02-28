# Horse Racing Analysis Tipster App

Streamlit app that:

- Scrapes **At The Races** racecard pages.
- Extracts runner-level fields (horse, trainer, jockey, form, odds, and tip snippets where present).
- Scores each horse using pro-tipster style factors:
  - recent form
  - trainer profile
  - jockey profile
  - course record
  - distance record
  - age profile
  - carried weight
- Converts odds to implied probabilities and computes **Expected Value (EV)** per horse.
- Ranks runners by EV to surface potential value bets.

## Run locally

```bash
pip install -r requirements.txt
streamlit run main.py
```

## Notes

- ATR page markup can vary by meeting/race type; scraper uses flexible selectors and best-effort extraction.
- This is an analytics aid, not guaranteed betting advice.
