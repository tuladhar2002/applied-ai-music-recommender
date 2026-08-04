"""
Gemini agent for the RAG music recommender.

Responsibilities (all guard-railed and logged):
- parse_query : turn free text into structured prefs {genre, mood, energy, likes_acoustic}
- embed_texts / embed_query : produce vectors for the vector search
- explain     : a short natural-language blurb over the REAL recommended songs
- judge       : a final verdict (relevance /100 + good/mediocre/poor) on the batch


Guardrails baked in here:
- Missing key -> clear RuntimeError (caller decides to fall back to offline mode).
- Structured output is parsed as JSON and *coerced* to the catalog vocabulary;
  unknown genre/mood become None (the scorer simply skips that term, never crashes).
- Energy is clamped to [0, 1]; the verdict score is clamped to [0, 100].
- Every model call is wrapped: on error we retry once, then fall back safely.
- The model never invents songs; explain/judge only describe the real results.
"""

import json
import os
import re
from typing import Dict, List, Optional

from google import genai
from google.genai import types

from src.logging_config import get_logger

log = get_logger()

# Central place to swap models later.
GEMINI_MODEL_NAME = "gemini-flash-lite-latest"
EMBED_MODEL_NAME = "gemini-embedding-001"

VALID_VERDICTS = {"good", "mediocre", "poor"}

# Lightweight synonym maps used ONLY by the offline keyword fallback parser.
_ENERGY_HIGH = {"high", "hype", "gym", "workout", "intense", "pump", "energetic",
                "party", "banger", "fast", "upbeat"}
_ENERGY_LOW = {"chill", "relax", "relaxing", "calm", "study", "studying", "sleep",
               "mellow", "slow", "quiet", "soft", "ambient", "focus"}
_MOOD_SYNONYMS = {
    "study": "focused", "studying": "focused", "focus": "focused",
    "relax": "relaxed", "relaxing": "relaxed", "calm": "calm",
    "sad": "melancholic", "down": "melancholic", "gym": "intense",
    "workout": "intense", "hype": "euphoric", "party": "euphoric",
    "angry": "aggressive", "cozy": "warm",
}


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def keyword_fallback_parse(
    text: str, genres: List[str], moods: List[str]
) -> Dict[str, Optional[object]]:
    """
    Parse free text into prefs WITHOUT any API call.

    Used when there is no API key (offline) or when the model call fails. It is
    deliberately simple: match catalog words in the text, infer an energy target
    from mood words, and detect an acoustic hint.
    """
    lowered = text.lower()
    tokens = set(re.findall(r"[a-z0-9]+", lowered))

    # Genre / mood: pick the first catalog value that appears in the text.
    genre = next((g for g in genres if g.lower() in lowered), None)

    mood = next((m for m in moods if m.lower() in lowered), None)
    if mood is None:
        for word, mapped in _MOOD_SYNONYMS.items():
            if word in tokens and mapped in moods:
                mood = mapped
                break

    # Energy: infer from high/low vibe words, else a neutral mid target.
    if tokens & _ENERGY_HIGH:
        energy = 0.9
    elif tokens & _ENERGY_LOW:
        energy = 0.3
    else:
        energy = 0.5

    likes_acoustic = any(
        w in tokens for w in ("acoustic", "unplugged", "guitar", "organic")
    )

    prefs = {
        "genre": genre,
        "mood": mood,
        "energy": energy,
        "likes_acoustic": likes_acoustic,
    }
    log.info("keyword fallback parse -> %s", prefs)
    return prefs


class GeminiAgent:
    """Thin, guard-railed wrapper around Gemini for the recommender."""

    def __init__(self) -> None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError(
                "Missing GEMINI_API_KEY environment variable. "
                "Set it in your shell or .env file to enable AI features "
                "(the app still runs in offline fallback mode without it)."
            )
        self.client = genai.Client(api_key=api_key)
        log.info("GeminiAgent ready (model=%s, embed=%s)",
                 GEMINI_MODEL_NAME, EMBED_MODEL_NAME)

    # ------------------------------------------------------------------
    # Embeddings (vector search)
    # ------------------------------------------------------------------

    def embed_texts(self, texts: List[str], task_type: str) -> List[List[float]]:
        """Embed a batch of texts. task_type is RETRIEVAL_DOCUMENT or RETRIEVAL_QUERY."""
        response = self.client.models.embed_content(
            model=EMBED_MODEL_NAME,
            contents=texts,
            config=types.EmbedContentConfig(task_type=task_type),
        )
        return [list(e.values) for e in response.embeddings]

    def embed_query(self, text: str) -> List[float]:
        """Embed a single user query for similarity search."""
        return self.embed_texts([text], task_type="RETRIEVAL_QUERY")[0]

    # ------------------------------------------------------------------
    # Structured query understanding
    # ------------------------------------------------------------------

    def parse_query(
        self, text: str, genres: List[str], moods: List[str]
    ) -> Dict[str, Optional[object]]:
        """
        Convert free text into {genre, mood, energy, likes_acoustic}.

        The prompt constrains genre/mood to the catalog vocabulary. Output is
        validated and coerced; on any failure we fall back to the keyword parser.
        """
        prompt = f"""
You translate a listener's free-text music request into a compact search filter.

Allowed genres (choose the single closest one, or null if none fits):
{", ".join(genres)}

Allowed moods (choose the single closest one, or null if none fits):
{", ".join(moods)}

Return ONLY a JSON object with exactly these keys:
- "genre": one of the allowed genres, or null
- "mood": one of the allowed moods, or null
- "energy": a number from 0.0 (very calm) to 1.0 (very energetic)
- "likes_acoustic": true if the listener wants acoustic/organic sound, else false

Listener request: "{text}"
"""
        data = self._generate_json(prompt)
        if data is None:
            log.warning("parse_query: model returned no valid JSON; using fallback")
            return keyword_fallback_parse(text, genres, moods)

        prefs = self._coerce_prefs(data, genres, moods)
        log.info("parse_query -> %s", prefs)
        return prefs

    def _coerce_prefs(
        self, data: Dict, genres: List[str], moods: List[str]
    ) -> Dict[str, Optional[object]]:
        """Validate/coerce raw model JSON into safe prefs (guardrail)."""
        genre_lookup = {g.lower(): g for g in genres}
        mood_lookup = {m.lower(): m for m in moods}

        raw_genre = data.get("genre")
        genre = genre_lookup.get(str(raw_genre).lower()) if raw_genre else None

        raw_mood = data.get("mood")
        mood = mood_lookup.get(str(raw_mood).lower()) if raw_mood else None

        energy = data.get("energy")
        try:
            energy = _clamp(float(energy), 0.0, 1.0) if energy is not None else 0.5
        except (TypeError, ValueError):
            energy = 0.5

        likes_acoustic = bool(data.get("likes_acoustic", False))

        return {
            "genre": genre,
            "mood": mood,
            "energy": energy,
            "likes_acoustic": likes_acoustic,
        }

    # ------------------------------------------------------------------
    # Explanation over the REAL recommended songs
    # ------------------------------------------------------------------

    def explain(self, query: str, songs: List[Dict]) -> str:
        """Write a short blurb about why these real songs fit. Never invents songs."""
        if not songs:
            return ""
        listing = "\n".join(
            f"- {s['title']} by {s['artist']} ({s['genre']}, {s['mood']})"
            for s in songs
        )
        prompt = f"""
A listener asked: "{query}"

Our recommender selected these songs (do NOT mention any song not listed here,
and do not invent new songs):
{listing}

In 2-3 sentences, warmly explain why this set fits the request. Refer only to
the songs above.
"""
        try:
            response = self.client.models.generate_content(
                model=GEMINI_MODEL_NAME,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.4),
            )
            return (response.text or "").strip()
        except Exception as exc:  # noqa: BLE001 - surface, don't crash
            log.warning("explain failed (%s): %s", type(exc).__name__, exc)
            return ""

    # ------------------------------------------------------------------
    # Final verdict on the batch (AI self-check)
    # ------------------------------------------------------------------

    def judge(self, query: str, prefs: Dict, results: List[Dict]) -> Dict:
        """
        Assess whether this batch is a genuinely good answer to the request.

        Returns {relevance_score: 0-100, verdict: good|mediocre|poor, reasoning: str}.
        Only evaluates the real batch; never adds or renames songs.
        """
        if not results:
            return self._fallback_verdict("No songs were returned to evaluate.")

        listing = "\n".join(
            f"- {r['title']} by {r['artist']} "
            f"({r['genre']}, {r['mood']}, energy {r['energy']:.2f}) "
            f"[rule score {r['score']:.2f}]"
            for r in results
        )
        prompt = f"""
A listener asked: "{query}"
We understood their preferences as: {json.dumps(prefs)}

The recommender returned this batch:
{listing}

Judge how well this batch actually satisfies the listener's request. Consider
relevance to the request, variety, and whether the top picks make sense.

Return ONLY a JSON object with exactly these keys:
- "relevance_score": an integer from 0 to 100
- "verdict": one of "good", "mediocre", "poor"
- "reasoning": one or two sentences justifying the score
"""
        data = self._generate_json(prompt)
        if data is None:
            return self._fallback_verdict("Verdict unavailable (model error).")
        return self._coerce_verdict(data)

    def _coerce_verdict(self, data: Dict) -> Dict:
        """Validate/coerce the raw verdict JSON (guardrail)."""
        try:
            score = int(round(float(data.get("relevance_score", 50))))
        except (TypeError, ValueError):
            score = 50
        score = int(_clamp(score, 0, 100))

        verdict = str(data.get("verdict", "")).strip().lower()
        if verdict not in VALID_VERDICTS:
            # Derive a sensible verdict from the score if the label is bad.
            verdict = "good" if score >= 70 else "mediocre" if score >= 40 else "poor"

        reasoning = str(data.get("reasoning", "")).strip() or "No reasoning provided."
        result = {"relevance_score": score, "verdict": verdict, "reasoning": reasoning}
        log.info("judge -> %s", result)
        return result

    @staticmethod
    def _fallback_verdict(reason: str) -> Dict:
        return {"relevance_score": 50, "verdict": "mediocre", "reasoning": reason}

    # ------------------------------------------------------------------
    # Shared JSON generation helper (retry once, then give up)
    # ------------------------------------------------------------------

    def _generate_json(self, prompt: str) -> Optional[Dict]:
        """Call Gemini asking for JSON; parse and return a dict, or None on failure."""
        config = types.GenerateContentConfig(
            temperature=0.0,
            response_mime_type="application/json",
        )
        for attempt in (1, 2):
            try:
                response = self.client.models.generate_content(
                    model=GEMINI_MODEL_NAME, contents=prompt, config=config
                )
                raw = (response.text or "").strip()
                return json.loads(raw)
            except json.JSONDecodeError as exc:
                log.warning("JSON parse failed (attempt %d): %s", attempt, exc)
            except Exception as exc:  # noqa: BLE001
                log.warning("Gemini call failed (attempt %d, %s): %s",
                            attempt, type(exc).__name__, exc)
        return None
