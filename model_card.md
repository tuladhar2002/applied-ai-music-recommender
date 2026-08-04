# Model Card — SoundScout RAG

## Overview

| | |
|---|---|
| **System** | SoundScout RAG — natural-language music recommender |
| **Base project** | SoundScout, a content-based scoring recommender (Modules 1–3) |
| **What it does** | Free text → Gemini understands + embeds → vector search over a 50-song catalog → the original `score_song()` ranks the matches → Gemini gives a relevance verdict |
| **Models used** | `gemini-flash-lite-latest` (understanding, explanation, verdict) · `gemini-embedding-001` (embeddings, 3072-dim) |
| **Intended use** | A classroom demonstration of retrieval-augmented recommendation — not a production system |
| **Out of scope** | Real music libraries, audio analysis, personalization/history, any high-stakes use |

---

## Evaluation & Reliability

I measure reliability two ways, both reproducible without watching a demo:

**1. Unit tests** — `pytest` → **12/12 passed**. They lock in the invariants that matter: my
scoring rule is unchanged, cosine similarity is correct, the offline parser works, bad model
output is coerced safely, and every recommended song is a real catalog song (no hallucinated IDs).

**2. End-to-end evaluation** — `python -m evaluation.evaluate` runs realistic requests through the
full pipeline and scores measurable pass/fail criteria (returns exactly K real songs · a valid
verdict · a top pick whose genre matches what the agent understood · empty input handled without
crashing). Latest live run (mode: RAG, 50-song catalog):

| Test Input | Evaluation Criteria | Result | Detail |
|---|---|---|---|
| "something chill for late-night studying" | K real songs · valid verdict · relevant top pick | Pass | verdict good(75), top genre=ambient=wanted |
| "high energy rock for the gym" | K real songs · valid verdict · relevant top pick | Pass | verdict good(85), top genre=rock=wanted |
| "heartbreak and rain" | K real songs · valid verdict · relevant top pick | Pass | verdict mediocre(65), top genre=folk=wanted |
| "upbeat pop to dance to" | K real songs · valid verdict · relevant top pick | Pass | verdict good(75), top genre=pop=wanted |
| "smooth late night jazz" | K real songs · valid verdict · relevant top pick | Pass | verdict good(75), top genre=jazz=wanted |
| (empty input) | Empty input handled gracefully | Pass | valid, non-crashing result |

**Summary:** 6/6 evaluation cases passed and 12/12 unit tests passed. The AI's own verdict averaged
about **75/100** and honestly dropped to **mediocre (65)** on the vague "heartbreak and rain" request,
where the picks drifted from folk into classical/jazz — exactly the kind of weak batch the verdict is
meant to flag. Note the relevance check is skipped in offline mode (no API key), since without vector
search there is no "understood genre" to match against.

---

## Responsible-AI Reflection

### How I collaborated with AI

I built this project in a paired workflow with an AI coding assistant (Claude Code). I set the
direction and the hard constraints — most importantly, "keep the Modules 1–3 scoring algorithm
untouched; the LLM may sit *in front of* it as a retriever, but must not replace it as the ranker."
The AI helped me scaffold the new modules (the Gemini agent, the embedding index, the pipeline
orchestrator, the Streamlit UI, and the tests), and I reviewed and steered each step: I approved
the architecture diagram before any code was written, chose retrieve-then-re-rank over a blended
score, asked for the AI "verdict" step, and had features removed when they didn't earn their place.
I treated the AI's output as a draft to verify — running the app, reading the logs, and running the
tests — rather than as an answer to trust blindly.

### One helpful AI suggestion

The most valuable suggestion was to **design for failure from the start** — graceful offline
fallback, structured-output guardrails, and logging. Concretely, when the app couldn't reach the
embedding model it dropped to keyword parsing + full-catalog scoring instead of crashing, and the
guardrails coerce the model's JSON to the real catalog (unknown genre/mood → `None`, energy clamped
to [0,1], verdict clamped to [0,100]) so a weird model response can never corrupt the ranking. This
directly produced the reproducibility and "handle errors safely" qualities the project needed, and
it's the part I'm most confident about because the tests exercise it.

### One flawed AI suggestion

The AI initially chose **`text-embedding-004`** as the embedding model. On my API key that model
returned a **404 (not found for this API version)**, so the whole vector-search feature silently
fell back to offline mode — it *looked* like it was working because the fallback kicked in, but the
"RAG" part wasn't actually running. I caught it by reading the logs, then listed the models my key
actually supports and switched to **`gemini-embedding-001`**. A second, smaller example: the AI
proposed a "before vs. after" comparison view; once I thought about it, a 50-song catalog makes the
two sides agree too often for the comparison to be meaningful, so I had it removed. Both are
reminders that AI suggestions can be plausible but wrong for *my* environment or goals, and need
verification against reality.

### System limitations

- **Tiny, synthetic catalog.** 50 hand-made songs with no real audio or popularity data; results
  won't generalize to a real library, and semantic search often agrees with plain scoring simply
  because the pool is small.
- **Retriever can over-narrow.** If Gemini infers a genre the request didn't really imply, good
  cross-genre songs can be filtered out before the scorer ever sees them.
- **Dependence on one provider.** Both understanding and embeddings rely on Gemini; quota limits or
  model-availability changes force the weaker offline mode. (A free-tier `gemini-2.0-flash` call
  even returned a hard quota error during development.)
- **The verdict is advisory, not ground truth.** The AI self-check can be optimistic; it flags drift
  but shouldn't be read as an objective quality score. The Streamlit human-review view exists
  precisely to keep a person in the loop.
- **Inherited scoring biases.** Because the original algorithm is intentionally unchanged, its known
  biases remain — it over-weights exact genre match and ignores popularity/diversity.
