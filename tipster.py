from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class ModelWeights:
    form: float = 0.30
    trainer: float = 0.15
    jockey: float = 0.15
    course: float = 0.10
    distance: float = 0.10
    age: float = 0.10
    weight: float = 0.10


def fractional_to_decimal(odds_fractional: str | None) -> float | None:
    if not odds_fractional or "/" not in odds_fractional:
        return None
    top, bottom = odds_fractional.split("/", maxsplit=1)
    try:
        return float(top) / float(bottom) + 1.0
    except (ValueError, ZeroDivisionError):
        return None


def implied_probability(decimal_odds: float | None) -> float | None:
    if not decimal_odds or decimal_odds <= 1:
        return None
    return 1 / decimal_odds


def _form_score(form: str | None) -> float:
    if not form:
        return 0.5

    points = []
    for c in form:
        if c.isdigit():
            pos = int(c)
            points.append(max(0.0, (10 - pos) / 9))
        elif c.upper() in {"P", "U", "R", "F"}:
            points.append(0.0)
    return float(np.mean(points)) if points else 0.5



def _age_score(age: float | None) -> float:
    if age is None:
        return 0.5
    # generic broad peak around 4-6
    if 4 <= age <= 6:
        return 1.0
    if age in (3, 7):
        return 0.75
    if age in (8, 9):
        return 0.5
    return 0.3



def _normalize(series: pd.Series, neutral: float = 0.5, invert: bool = False) -> pd.Series:
    s = pd.to_numeric(series, errors="coerce")
    if s.notna().sum() == 0:
        return pd.Series([neutral] * len(series), index=series.index)

    mn, mx = s.min(skipna=True), s.max(skipna=True)
    if mn == mx:
        norm = pd.Series([neutral] * len(series), index=series.index)
    else:
        norm = (s - mn) / (mx - mn)
        norm = norm.fillna(neutral)

    if invert:
        norm = 1 - norm
    return norm



def analyse_runners(df: pd.DataFrame, weights: ModelWeights | None = None) -> pd.DataFrame:
    weights = weights or ModelWeights()
    result = df.copy()

    result["decimal_odds"] = result["odds_fractional"].apply(fractional_to_decimal)
    result["market_prob"] = result["decimal_odds"].apply(implied_probability)

    result["score_form"] = result["form"].apply(_form_score)
    result["score_trainer"] = _normalize(result.get("trainer_win_pct", pd.Series(dtype=float)))
    result["score_jockey"] = _normalize(result.get("jockey_win_pct", pd.Series(dtype=float)))
    result["score_course"] = _normalize(result.get("course_win_pct", pd.Series(dtype=float)))
    result["score_distance"] = _normalize(result.get("distance_win_pct", pd.Series(dtype=float)))
    result["score_age"] = result["age"].apply(_age_score)
    result["score_weight"] = _normalize(result.get("weight_lbs", pd.Series(dtype=float)), invert=True)

    result["raw_model_score"] = (
        result["score_form"] * weights.form
        + result["score_trainer"] * weights.trainer
        + result["score_jockey"] * weights.jockey
        + result["score_course"] * weights.course
        + result["score_distance"] * weights.distance
        + result["score_age"] * weights.age
        + result["score_weight"] * weights.weight
    )

    total = result["raw_model_score"].sum()
    if total > 0:
        result["model_prob"] = result["raw_model_score"] / total
    else:
        result["model_prob"] = 1 / max(len(result), 1)

    # EV for 1 unit stake: p*(odds-1) - (1-p)
    result["ev"] = (
        result["model_prob"] * (result["decimal_odds"].fillna(1) - 1)
        - (1 - result["model_prob"])
    )

    result["value_edge"] = result["model_prob"] - result["market_prob"].fillna(0)
    result = result.sort_values(["ev", "model_prob"], ascending=False)
    return result
