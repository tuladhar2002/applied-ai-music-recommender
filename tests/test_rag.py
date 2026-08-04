"""
Tests for the Phase 2 RAG layer.

These cover the pieces that must stay trustworthy: the scoring algorithm is
unchanged, guardrails coerce bad model output, cosine similarity is correct, the
offline keyword parser works without any API, and recommendations never contain
songs outside the real catalog (no hallucinated IDs).
"""

import os

import numpy as np
import pytest

from src.recommender import load_songs, score_song
from src.embeddings import cosine_similarity, song_to_text
from src.gemini_agent import GeminiAgent, keyword_fallback_parse
from src.rag_pipeline import RagRecommender, _offline_verdict

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SONGS_CSV = os.path.join(PROJECT_ROOT, "data", "songs.csv")

GENRES = ["pop", "lofi", "rock", "jazz", "metal"]
MOODS = ["happy", "chill", "focused", "intense", "relaxed"]


# ---------------------------------------------------------------------------
# Scoring algorithm stays intact (regression guard on the Phase 1 engine)
# ---------------------------------------------------------------------------

def test_scoring_algorithm_unchanged():
    song = {"genre": "pop", "mood": "happy", "energy": 0.8, "acousticness": 0.2}
    prefs = {"genre": "pop", "mood": "happy", "energy": 0.8}
    score, reasons = score_song(prefs, song)
    # genre (+2.0) + mood (+1.0) + energy 1.5*(1-0) (+1.5) = 4.5
    assert score == pytest.approx(4.5)
    assert any("genre match" in r for r in reasons)


def test_acoustic_bonus_threshold_intact():
    # No energy target in prefs, so only the acoustic term can contribute.
    prefs = {"likes_acoustic": True}
    assert score_song(prefs, {"energy": 0.5, "acousticness": 0.5})[0] == pytest.approx(0.5)
    # Just below the 0.5 threshold: no bonus.
    assert score_song(prefs, {"energy": 0.5, "acousticness": 0.49})[0] == pytest.approx(0.0)


# ---------------------------------------------------------------------------
# Cosine similarity
# ---------------------------------------------------------------------------

def test_cosine_similarity_matches_expected():
    query = np.array([1.0, 0.0])
    matrix = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])
    sims = cosine_similarity(query, matrix)
    assert sims[0] == pytest.approx(1.0)          # identical direction
    assert sims[1] == pytest.approx(0.0, abs=1e-6)  # orthogonal
    assert sims[2] == pytest.approx(1 / np.sqrt(2))  # 45 degrees


def test_song_to_text_contains_key_fields():
    song = load_songs(SONGS_CSV)[0]
    text = song_to_text(song)
    assert song["title"] in text and song["genre"] in text


# ---------------------------------------------------------------------------
# Offline keyword parser (no API)
# ---------------------------------------------------------------------------

def test_keyword_parser_detects_genre_and_high_energy():
    prefs = keyword_fallback_parse("high energy rock for the gym", GENRES, MOODS)
    assert prefs["genre"] == "rock"
    assert prefs["energy"] == 0.9


def test_keyword_parser_detects_acoustic_and_low_energy():
    # No literal mood word here, so the "study" -> focused synonym should fire.
    prefs = keyword_fallback_parse("acoustic study session", GENRES, MOODS)
    assert prefs["likes_acoustic"] is True
    assert prefs["energy"] == 0.3
    assert prefs["mood"] == "focused"  # "study" -> focused synonym


# ---------------------------------------------------------------------------
# Guardrails: coercion of raw model output (needs an agent, but no network)
# ---------------------------------------------------------------------------

@pytest.fixture
def agent(monkeypatch):
    # A dummy key lets us construct the client without any network call.
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-used")
    return GeminiAgent()


def test_coerce_prefs_rejects_unknown_and_clamps_energy(agent):
    prefs = agent._coerce_prefs(
        {"genre": "reggaeton", "mood": "HAPPY", "energy": 3.5, "likes_acoustic": "yes"},
        GENRES, MOODS,
    )
    assert prefs["genre"] is None          # unknown genre dropped
    assert prefs["mood"] == "happy"        # case-insensitive match
    assert prefs["energy"] == 1.0          # clamped into [0, 1]
    assert prefs["likes_acoustic"] is True


def test_coerce_verdict_clamps_and_coerces(agent):
    v = agent._coerce_verdict({"relevance_score": 250, "verdict": "amazing",
                               "reasoning": "x"})
    assert v["relevance_score"] == 100     # clamped to [0, 100]
    assert v["verdict"] in {"good", "mediocre", "poor"}


def test_offline_verdict_shape():
    v = _offline_verdict([{"score": 4.5}])
    assert set(v) == {"relevance_score", "verdict", "reasoning"}
    assert 0 <= v["relevance_score"] <= 100


# ---------------------------------------------------------------------------
# Full pipeline offline: never hallucinates song IDs
# ---------------------------------------------------------------------------

def test_pipeline_offline_recommends_only_real_songs(monkeypatch):
    # Force offline mode so the test is deterministic and needs no API.
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    rec = RagRecommender(csv_path=SONGS_CSV)
    assert rec.status == "offline"

    result = rec.recommend_from_text("happy pop songs", top_n=10, k=5)
    valid_ids = {s["id"] for s in rec.songs}
    assert result["recommendations"], "expected at least one recommendation"
    for r in result["recommendations"]:
        assert r["id"] in valid_ids       # no hallucinated songs
    # Verdict is always present and well-formed.
    assert result["verdict"]["verdict"] in {"good", "mediocre", "poor"}
