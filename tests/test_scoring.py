import pytest

from graph import nodes
from graph.nodes import (
    FACTOR_WEIGHTS,
    _extract_number,
    _parse_scores,
    _suggest_numeric_score,
    calculate_probability,
)
from tools.cache_utils import _looks_like_error


def all_scores(value):
    return {factor: value for factor in FACTOR_WEIGHTS}


# --- calculate_probability ---

def test_weights_match_the_normalisation_constant():
    # calculate_probability assumes a max weighted sum of 1000 (score 10 x weight 100).
    assert len(FACTOR_WEIGHTS) == 18
    assert sum(FACTOR_WEIGHTS.values()) == 100


@pytest.mark.parametrize("score, expected", [
    (0, (50, 50)),
    (2, (60, 40)),
    (-2, (40, 60)),
    (10, (85, 15)),   # capped
    (-10, (15, 85)),  # floored
])
def test_probability(score, expected):
    assert calculate_probability(all_scores(score)) == expected


def test_heavier_factor_moves_probability_more():
    heavy = calculate_probability({**all_scores(0), "geopolitics": 10})[0]
    light = calculate_probability({**all_scores(0), "beta": 10})[0]
    assert heavy > light


# --- _extract_number ---

@pytest.mark.parametrize("raw, expected", [
    ("CPI: 336.3", 336.3),
    ("10Y Treasury: 4.25", 4.25),  # the 10 in the label is ignored
    ("Change: -1.5%", -1.5),
    ("3.88", 3.88),
    ("CPI: unavailable", None),
    (None, None),
])
def test_extract_number(raw, expected):
    assert _extract_number(raw) == expected


# --- _suggest_numeric_score ---

@pytest.mark.parametrize("factor, raw, expected", [
    ("cpi", "CPI: 279.9", 4),
    ("cpi", "CPI: 280", 2),
    ("cpi", "CPI: 360", -4),
    ("ppi", "PPI: 295.71", -1),
    ("fed_rate", "Fed Rate: 3.88", 1),
    ("fed_rate", "Fed Rate: 5.25", -4),
    ("usd_index", "USD Index: 101.42", -2),
    ("beta", "Beta: 2.5", -3),
])
def test_numeric_bands(factor, raw, expected):
    assert _suggest_numeric_score(factor, raw) == expected


def test_no_suggestion_for_text_factors_or_missing_numbers():
    assert _suggest_numeric_score("geopolitics", "Risk: 7") is None
    assert _suggest_numeric_score("cpi", "CPI: unavailable") is None


# --- _parse_scores ---

SCORE_MAP = {"CPI_SCORE": "cpi", "BETA_SCORE": "beta"}


@pytest.mark.parametrize("line, expected", [
    ("CPI_SCORE: 4", {"cpi": 4}),
    ("- **CPI_SCORE: -3**", {"cpi": -3}),
    ("1. CPI_SCORE: +5", {"cpi": 5}),
    ("CPI_SCORE: 99", {"cpi": 10}),
    ("CPI_SCORE: -99", {"cpi": -10}),
    ("CPI_SCORE: n/a", {"cpi": 0}),
    ("Some commentary", {}),
])
def test_parse_scores(line, expected):
    assert _parse_scores(line, SCORE_MAP) == expected


# --- _looks_like_error ---

@pytest.mark.parametrize("raw, expected", [
    ("", True),
    (None, True),
    ("CPI: Data unavailable (timeout)", True),
    ("N/A, N/A, N/A", True),
    ("CPI: 336.3", False),
    ("Market Cap: $1T (ADR N/A)", False),
])
def test_looks_like_error(raw, expected):
    assert _looks_like_error(raw) is expected


# --- resolve_ticker ---

@pytest.mark.parametrize("text, expected", [
    ("Nvidia", "NVDA"),
    ("  micron ", "MU"),
    ("SK Hynix", "000660.KS"),
    ("AVGO", "AVGO"),
])
def test_resolve_ticker_without_calling_the_llm(monkeypatch, text, expected):
    def fail(*args, **kwargs):
        pytest.fail("LLM should not be called")

    monkeypatch.setattr(nodes, "llm", type("NoLLM", (), {"invoke": fail})())
    assert nodes.resolve_ticker(text) == expected
