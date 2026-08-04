# 🎵 SoundScout RAG — A Natural-Language Music Recommender

## My Original Project (Modules 1–3): *SoundScout*

I built **SoundScout**, a content-based music recommender, in Modules 1–3. I gave it a fixed taste
profile (`genre`, `mood`, `target_energy`, `likes_acoustic`) and a simple scoring rule (genre match
+2.0, mood +1.0, energy closeness ×1.5, acoustic bonus +0.5), and it ranked a small catalog and told
me *why* it picked each song. I think of it as a tiny, transparent version of how Spotify suggests music.

---

## Title and Summary

**SoundScout RAG** lets me type anything in plain English — "something chill for late-night studying",
"high energy rock for the gym" — instead of filling in a fixed profile. A Gemini agent reads my
request, searches the song catalog by *meaning* (a vector search), and then my **original scoring
rule — untouched — ranks the results**. Finally Gemini gives a verdict on how good the batch is.

I believe this matters because people don't think in exact genre labels. This way I get natural,
human input but still keep the explainable scoring from my first project.

---

## Architecture Overview

The full diagram is in [`diagrams/architecture.mmd`](diagrams/architecture.mmd). There are four parts:

- **Agent (Gemini):** understands my text, turns songs and my query into vectors, and judges the result.
- **Retriever (vector search):** each song is turned into a vector once and cached; my query becomes a
  vector too, and I match them with cosine similarity to get the closest songs.
- **Evaluator (my original scorer):** `score_song()` from Modules 1–3 ranks those songs. I did not
  change it — it still has the final say.
- **Tester / human check:** `pytest`, me looking at the Streamlit output, and Gemini's verdict.

**Flow:** `my text → Gemini understands + embeds → cosine search → top matches → my scorer ranks →
top picks → Gemini verdict`. Everything is logged, and if Gemini is unavailable it falls back to a
simple keyword mode so it never crashes.

---

## Setup Instructions

You need Python 3.10+.

1. **Make a virtual environment:**

   ```bash
   python -m venv .venv
   source .venv/bin/activate      # macOS / Linux
   .venv\Scripts\activate         # Windows
   ```

2. **Install the requirements:**

   ```bash
   pip install -r requirements.txt
   ```

3. **Add your Gemini API key** (free key: https://aistudio.google.com/app/apikey):

   ```bash
   cp .env.example .env
   # then edit .env:  GEMINI_API_KEY=your_key_here
   ```

   No key? It still runs in offline mode (keyword matching), just without vector search or the verdict.

4. **Run it:**

   ```bash
   streamlit run app.py                                   # the UI — type a request
   python -m src.main --rag "high energy rock for the gym"  # the CLI
   python -m src.main                                     # original fixed-profile version
   ```

5. **Run the tests:**

   ```bash
   pytest
   ```

The song vectors are built once and cached in `data/song_embeddings.json`.

---

## Sample Interactions

**1. "something chill for late-night studying"**

```
Understood: genre=ambient, mood=focused, energy=0.2

1. Spacewalk Thoughts — Orbit Bloom   score 3.38, similarity 0.733
2. Glass Cathedral — Orbit Bloom      score 3.35, similarity 0.720
3. Study Hours — Paper Lanterns       score 2.21, similarity 0.784

Verdict: GOOD (75/100) — fits the calm, ambient study vibe.
```

**2. "high energy rock for the gym"**

```
Understood: genre=rock, mood=aggressive, energy=0.9

1. Storm Runner — Voltline       score 3.48, similarity 0.738
2. Broken Amps — Static Revolt   score 3.42, similarity 0.739
3. Riptide Runner — Voltline     score 3.35, similarity 0.728

Verdict: GOOD (85/100) — strong, high-energy rock picks.
```

**3. "heartbreak and rain"**

```
Understood: genre=folk, mood=melancholic, energy=0.2, likes_acoustic=True

1. Dust Road Home — Willow Fenn   (folk, nostalgic)
2. Wheat Fields — Willow Fenn     (folk, warm)
3. Winter Requiem — Aria Sable    (classical, melancholic)

Verdict: MEDIOCRE (65/100) — good folk picks, but it drifts into classical/jazz.
```

---

## Reproducible Execution Evidence

Everything below is copy-pasted from a real run so this can be graded without a video. Outputs may
vary slightly between runs because the Gemini model is non-deterministic, but the commands and the
pass/fail results are reproducible.

### 1. Unit tests — `pytest`

```text
$ pytest -q
............                                                              [100%]
12 passed, 1 warning in 1.02s
```

### 2. A real request — `python -m src.main --rag "high energy rock for the gym" --k 3`

Logs (INFO lines) show each pipeline step; the block below them is the user-facing output.

```text
$ python -m src.main --rag "high energy rock for the gym" --k 3
INFO [recommender] GeminiAgent ready (model=gemini-flash-lite-latest, embed=gemini-embedding-001)
INFO [recommender] Loaded 50 song embeddings from cache
INFO [recommender] RagRecommender ready in RAG mode (50 songs)
INFO [recommender] query received: 'high energy rock for the gym' (mode=rag)
INFO [recommender] parse_query -> {'genre': 'rock', 'mood': 'aggressive', 'energy': 0.9, 'likes_acoustic': False}
INFO [recommender] vector search top 10 cosines: [0.75, 0.739, 0.738, 0.728, 0.718, 0.715, 0.698, ...]
INFO [recommender] judge -> {'relevance_score': 90, 'verdict': 'good', 'reasoning': '...'}

Query:  "high energy rock for the gym"   (mode: rag)
Understood: genre=rock, mood=aggressive, energy=0.9, likes_acoustic=False

=======================
  TOP RECOMMENDATIONS
=======================

1. Storm Runner  —  Voltline
     Score:  3.48, similarity 0.738
     Why:    genre match (rock) (+2.0), energy fit (0.99) (+1.48)
2. Broken Amps  —  Static Revolt
     Score:  3.42, similarity 0.739
     Why:    genre match (rock) (+2.0), energy fit (0.95) (+1.42)
3. Riptide Runner  —  Voltline
     Score:  3.35, similarity 0.728
     Why:    genre match (rock) (+2.0), energy fit (0.90) (+1.35)

Final verdict: GOOD (90/100)
  The recommended tracks strongly align with the high-energy, aggressive rock request for a gym
  setting. While there is slight repetition with the artist Voltline, the mood is an excellent fit.
```

### 3. Reliability evaluation — `python -m evaluation.evaluate`

```text
$ python -m evaluation.evaluate

Mode: RAG  |  Catalog: 50 songs

| Test Input | Evaluation Criteria | Result | Detail |
|---|---|---|---|
| "something chill for late-night studying" | K real songs · valid verdict · relevant top pick | Pass | verdict=good(85), top genre=lofi=wanted |
| "high energy rock for the gym"            | K real songs · valid verdict · relevant top pick | Pass | verdict=good(85), top genre=rock=wanted |
| "heartbreak and rain"                     | K real songs · valid verdict · relevant top pick | Pass | verdict=mediocre(65), top genre=folk=wanted |
| "upbeat pop to dance to"                  | K real songs · valid verdict · relevant top pick | Pass | verdict=good(85), top genre=pop=wanted |
| "smooth late night jazz"                  | K real songs · valid verdict · relevant top pick | Pass | verdict=good(75), top genre=jazz=wanted |
| (empty input)                             | Empty input handled gracefully                   | Pass | valid, non-crashing result |

Summary: 6/6 cases passed (mode: rag).
```

### 4. Guardrail evidence — offline fallback (no `GEMINI_API_KEY`)

Proves the app degrades gracefully instead of crashing, and never returns a made-up song.

```text
$ env -u GEMINI_API_KEY python -c "...run pipeline..."
WARNING [recommender] AI features disabled, running OFFLINE (RuntimeError): Missing GEMINI_API_KEY ...
INFO    [recommender] query received: 'high energy rock for the gym' (mode=offline)
INFO    [recommender] keyword fallback parse -> {'genre': 'rock', 'mood': 'intense', 'energy': 0.9, ...}

mode: offline
note: Used offline keyword parsing (no Gemini API key).
note: Vector search unavailable; scored the whole catalog.
understood: {'genre': 'rock', 'mood': 'intense', 'energy': 0.9, 'likes_acoustic': False}
  1. Storm Runner — Voltline  score 4.48
  2. Broken Amps — Static Revolt  score 3.42
  3. Riptide Runner — Voltline  score 3.35
verdict: good 90
all recommended songs are real catalog songs: True   <-- guardrail: no hallucinated songs
```

---

## Design Decisions

- **I kept my original scoring rule untouched.** The vector search only *finds* songs; my scorer still
  *ranks* them. Trade-off: sometimes the search filters out a good song before the scorer sees it.
- **I chose "search, then score" over blending the two.** Mixing cosine similarity into the score
  would have quietly changed my original ranking, and I wanted it to stay explainable.
- **I used Gemini for three small jobs** (understand, embed, judge) to keep the code simple. Trade-off:
  I now depend on one provider's limits.
- **I made it fall back instead of fail.** No key or an API error → keyword mode. Trade-off: offline
  results are weaker, but I always get something.
- **I grew the catalog from 21 → 50 songs** so there's more variety and the mid-energy gap is filled.
- **I added guardrails on Gemini's output** so it can never invent a song or break the ranking.

---

## Testing Summary

I test it two ways so it *proves* it works, not just seems to:

- **Unit tests:** `pytest` → **12/12 passed** (scoring unchanged, cosine correct, offline parser works,
  bad model output cleaned up, and no made-up songs).
- **End-to-end eval:** `python -m evaluation.evaluate` → **6/6 cases passed**. The AI's verdict
  averaged about **75/100** and honestly dropped to **mediocre (65)** on the vague "heartbreak and
  rain" request. Full results table is in [model_card.md](model_card.md).

**What didn't (at first):** my first embedding model, `text-embedding-004`, returned a 404 on my key,
so it silently fell back to offline mode until I switched to `gemini-embedding-001`. A couple of my
early test expectations were also just wrong — the bug was in my tests, not my code.

**What I learned:** the vector search helps most on vague requests, and I'm pretty sure the AI verdict
is useful mainly because it honestly says "mediocre" when the picks drift off-topic.

---

## Reflection

I learned that "adding AI" didn't mean replacing my logic — it meant wrapping it. I kept my simple,
transparent scorer as the source of truth and let Gemini do what it's good at: understanding messy
human input. I also learned to plan for failure first, with fallbacks, logging, and guardrails.

> My graded responsible-AI reflection is in **[model_card.md](model_card.md)**.
