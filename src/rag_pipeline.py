"""
RAG pipeline: free text -> Gemini understanding -> vector search -> UNCHANGED
scoring -> ranked recommendations -> AI verdict.

This module only *orchestrates*. The scoring algorithm lives untouched in
`recommender.py` (`score_song` / `recommend_songs`); the vector search is a
retrieval layer in front of it, and the scorer always has the final say on
ranking.

Graceful degradation is central:
- No GEMINI_API_KEY (or the agent can't be created) -> OFFLINE mode: keyword
  parsing + scoring over the whole catalog. The app never hard-fails.
- A mid-run API error during retrieval -> fall back to scoring the whole catalog
  for that query, logged and surfaced.
"""

import os
from typing import Dict, List, Optional

try:  # module vs script import flexibility (matches src/main.py)
    from src.recommender import load_songs, recommend_songs
    from src.gemini_agent import GeminiAgent, keyword_fallback_parse
    from src.embeddings import EmbeddingIndex
    from src.logging_config import get_logger
except ImportError:  # pragma: no cover
    from recommender import load_songs, recommend_songs
    from gemini_agent import GeminiAgent, keyword_fallback_parse
    from embeddings import EmbeddingIndex
    from logging_config import get_logger

log = get_logger()

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SONGS_CSV = os.path.join(PROJECT_ROOT, "data", "songs.csv")


def _vocab(songs: List[Dict], field: str) -> List[str]:
    """Sorted unique values for a catalog field (the allowed genre/mood set)."""
    return sorted({s[field] for s in songs})


def _offline_verdict(recommendations: List[Dict]) -> Dict:
    """Heuristic verdict used when the AI agent is unavailable."""
    if not recommendations:
        return {"relevance_score": 0, "verdict": "poor",
                "reasoning": "No matching songs were found (offline mode)."}
    # Max possible rule score is 5.0; use the top pick as a confidence proxy.
    top = recommendations[0]["score"]
    score = int(max(0, min(100, round(top / 5.0 * 100))))
    verdict = "good" if score >= 70 else "mediocre" if score >= 40 else "poor"
    return {
        "relevance_score": score,
        "verdict": verdict,
        "reasoning": "Offline heuristic based on the top rule-based score "
                     "(no AI verdict available without a Gemini API key).",
    }


class RagRecommender:
    """Holds the loaded catalog, optional Gemini agent, and vector index."""

    def __init__(self, csv_path: str = SONGS_CSV, rebuild: bool = False) -> None:
        self.songs = load_songs(csv_path)
        self.genres = _vocab(self.songs, "genre")
        self.moods = _vocab(self.songs, "mood")

        self.agent: Optional[GeminiAgent] = None
        self.index: Optional[EmbeddingIndex] = None
        self.status = "offline"  # becomes "rag" if the agent + index come up

        try:
            self.agent = GeminiAgent()
            self.index = EmbeddingIndex(self.agent)
            self.index.load_or_build(self.songs, rebuild=rebuild)
            self.status = "rag"
            log.info("RagRecommender ready in RAG mode (%d songs)", len(self.songs))
        except Exception as exc:  # noqa: BLE001 - any setup issue -> offline
            log.warning("AI features disabled, running OFFLINE (%s): %s",
                        type(exc).__name__, exc)
            self.agent = None
            self.index = None
            self.status = "offline"

    @property
    def has_ai(self) -> bool:
        return self.agent is not None and self.index is not None

    def recommend_from_text(
        self, text: str, top_n: int = 10, k: int = 5
    ) -> Dict:
        """Run the full pipeline for one free-text query."""
        text = (text or "").strip()
        log.info("query received: %r (mode=%s)", text, self.status)
        fallbacks: List[str] = []

        # --- (1) Understand the query --------------------------------------
        if self.agent is not None:
            prefs = self.agent.parse_query(text, self.genres, self.moods)
        else:
            prefs = keyword_fallback_parse(text, self.genres, self.moods)
            fallbacks.append("Used offline keyword parsing (no Gemini API key).")

        # --- (2) Retrieve candidates via vector search ---------------------
        cosine_by_id: Dict[int, float] = {}
        candidates: List[Dict] = self.songs
        mode = self.status
        if self.index is not None and text:
            try:
                hits = self.index.search(text, top_n=top_n)
                candidates = [song for song, _ in hits]
                cosine_by_id = {song["id"]: sim for song, sim in hits}
            except Exception as exc:  # noqa: BLE001 - retrieval failed mid-run
                log.warning("Vector search failed (%s): %s; scoring full catalog",
                            type(exc).__name__, exc)
                fallbacks.append("Vector search failed; scored the whole catalog.")
                candidates = self.songs
                mode = "offline"
        elif self.index is None:
            fallbacks.append("Vector search unavailable; scored the whole catalog.")

        # --- (3) Rank candidates with the UNCHANGED scorer -----------------
        ranked = recommend_songs(prefs, candidates, k=k)
        recommendations = [
            {
                "id": song["id"],
                "title": song["title"],
                "artist": song["artist"],
                "genre": song["genre"],
                "mood": song["mood"],
                "energy": song["energy"],
                "score": round(score, 2),
                "reasons": reasons,
                "cosine": cosine_by_id.get(song["id"]),
            }
            for song, score, reasons in ranked
        ]

        # --- (4) Explanation over the REAL results -------------------------
        explanation = ""
        if self.agent is not None and recommendations:
            explanation = self.agent.explain(text, recommendations)

        # --- (5) Final verdict (AI self-check) -----------------------------
        if self.agent is not None:
            verdict = self.agent.judge(text, prefs, recommendations)
        else:
            verdict = _offline_verdict(recommendations)

        result = {
            "query": text,
            "mode": mode,
            "prefs": prefs,
            "candidates": [
                {**{key: song[key] for key in
                    ("id", "title", "artist", "genre", "mood", "energy")},
                 "cosine": sim}
                for song, sim in (
                    [(s, cosine_by_id.get(s["id"])) for s in candidates]
                    if not cosine_by_id else
                    sorted(
                        [(s, cosine_by_id[s["id"]]) for s in candidates
                         if s["id"] in cosine_by_id],
                        key=lambda pair: pair[1], reverse=True,
                    )
                )
            ],
            "recommendations": recommendations,
            "explanation": explanation,
            "verdict": verdict,
            "fallbacks": fallbacks,
        }
        return result
