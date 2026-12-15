# mac_tahmin
# Süper Lig Match Outcome Predictor ⚽

Predicts the outcome of Turkish Süper Lig matches (home win / draw / away win) from recent team form, using a Random Forest classifier.
🔗 **Live demo:** https://mactahminv1.streamlit.app/
## How it works
1. **Data:** 5 seasons of Süper Lig results (2022–2027) loaded directly from football-data.co.uk.
2. **Features:** For each team, average goals scored, goals conceded and points over the last 5 matches, plus separate home-only and away-only form. All features use only matches played *before* the one being predicted (no data leakage).
3. **Model:** `RandomForestClassifier` (scikit-learn) with probability outputs via `predict_proba`.
4. **Evaluation:** Time-based split (train on the earliest 80% of matches, test on the most recent 20%).

## Results
| Approach | Accuracy |
|---|---|
| Random guess | ~33% |
| **This model (time-based test)** | **53%** |
| Bookmakers (typical) | ~55% |

Adding home/away-specific form improved accuracy from 49% to 53%.

## Example
```
Galatasaray - Fenerbahce
  Galatasaray wins : 45%
  Draw             : 24%
  Fenerbahce wins  : 31%
```

## Tech stack
Python, pandas, scikit-learn, Google Colab

## Next steps
- Support more leagues (Premier League, La Liga, Serie A, Bundesliga)
- Web app with Streamlit
