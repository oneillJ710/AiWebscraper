from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from typing import Any

import requests
from bs4 import BeautifulSoup


DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    )
}


@dataclass
class HorseRunner:
    name: str
    trainer: str | None = None
    jockey: str | None = None
    form: str | None = None
    age: int | None = None
    weight_lbs: int | None = None
    odds_fractional: str | None = None
    atr_tip: str | None = None
    course_win_pct: float | None = None
    distance_win_pct: float | None = None
    trainer_win_pct: float | None = None
    jockey_win_pct: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)



def _first_text(block: BeautifulSoup, selectors: list[str]) -> str | None:
    for selector in selectors:
        match = block.select_one(selector)
        if match and match.get_text(strip=True):
            return match.get_text(" ", strip=True)
    return None



def _parse_age(text: str | None) -> int | None:
    if not text:
        return None
    m = re.search(r"\b(\d{1,2})\s?(?:yo|y\/o|yrs?)\b", text.lower())
    if m:
        return int(m.group(1))
    if text.isdigit():
        return int(text)
    return None



def _parse_weight_to_lbs(text: str | None) -> int | None:
    if not text:
        return None
    m = re.search(r"(\d+)\s*-\s*(\d+)", text)
    if m:
        st = int(m.group(1))
        lb = int(m.group(2))
        return st * 14 + lb
    m2 = re.search(r"(\d+)\s*st\s*(\d+)\s*lb", text.lower())
    if m2:
        return int(m2.group(1)) * 14 + int(m2.group(2))
    return None



def _parse_fractional_odds(text: str | None) -> str | None:
    if not text:
        return None
    m = re.search(r"\b(\d+\/?\d*)\s*\/\s*(\d+)\b", text)
    if m:
        return f"{m.group(1)}/{m.group(2)}"
    return None



def _parse_pct(text: str | None) -> float | None:
    if not text:
        return None
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", text)
    return float(m.group(1)) if m else None



def _extract_runner_blocks(soup: BeautifulSoup) -> list[BeautifulSoup]:
    candidates = soup.select(
        ".runner-row, .racecard-runner, .cards-runner, [data-test='runner'], .card-runner"
    )
    if candidates:
        return candidates

    # fallback: try table rows with horse names
    rows = []
    for row in soup.select("tr"):
        text = row.get_text(" ", strip=True)
        if re.search(r"\b(trainer|jockey|form|odds)\b", text.lower()):
            rows.append(row)
    return rows



def scrape_atr_racecard(url: str, timeout: int = 20) -> list[HorseRunner]:
    response = requests.get(url, headers=DEFAULT_HEADERS, timeout=timeout)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    runners: list[HorseRunner] = []
    for block in _extract_runner_blocks(soup):
        name = _first_text(
            block,
            [
                ".runner-name",
                ".name",
                "[data-test='runner-name']",
                "a[href*='/profile/horse']",
                "td.horse a",
            ],
        )

        if not name:
            continue

        trainer = _first_text(block, [".trainer", "[data-test='trainer']", ".trainer-name"])
        jockey = _first_text(block, [".jockey", "[data-test='jockey']", ".jockey-name"])
        form = _first_text(block, [".form", "[data-test='form']", ".horse-form"])
        age_raw = _first_text(block, [".age", "[data-test='age']", ".horse-age"])
        weight_raw = _first_text(block, [".weight", "[data-test='weight']", ".horse-weight"])
        odds_raw = _first_text(
            block,
            [
                ".odds",
                "[data-test='odds']",
                ".decimal-price",
                ".fractional-price",
            ],
        )
        atr_tip = _first_text(block, [".tip", ".spotlight", "[data-test='spotlight']"])

        text_blob = block.get_text(" ", strip=True)
        runner = HorseRunner(
            name=name,
            trainer=trainer,
            jockey=jockey,
            form=form,
            age=_parse_age(age_raw or text_blob),
            weight_lbs=_parse_weight_to_lbs(weight_raw or text_blob),
            odds_fractional=_parse_fractional_odds(odds_raw or text_blob),
            atr_tip=atr_tip,
            course_win_pct=_parse_pct(_first_text(block, [".course", ".course-record"])),
            distance_win_pct=_parse_pct(_first_text(block, [".distance", ".distance-record"])),
            trainer_win_pct=_parse_pct(
                _first_text(block, [".trainer-stat", ".trainer-record", ".trainer"])
            ),
            jockey_win_pct=_parse_pct(
                _first_text(block, [".jockey-stat", ".jockey-record", ".jockey"])
            ),
        )
        runners.append(runner)

    # De-duplicate by name while preserving order
    seen: set[str] = set()
    unique: list[HorseRunner] = []
    for runner in runners:
        key = runner.name.strip().lower()
        if key not in seen:
            seen.add(key)
            unique.append(runner)

    return unique
