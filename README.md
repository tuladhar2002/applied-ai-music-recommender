# 🎵 Music Recommender Simulation

## Project Summary

In this project you will build and explain a small music recommender system.

Your goal is to:

- Represent songs and a user "taste profile" as data
- Design a scoring rule that turns that data into recommendations
- Evaluate what your system gets right and wrong
- Reflect on how this mirrors real world AI recommenders

Replace this paragraph with your own summary of what your version does.

---

## How The System Works

This is a content-based recommender. It scores each song against a user's stated taste, then ranks the results.

**Data flow:** `Input (user prefs)` → `Process (score every song in the loop)` → `Output (top-K ranking)`.

**Inputs**
- `UserProfile`: `favorite_genre`, `favorite_mood`, `target_energy`, `likes_acoustic`
- `songs.csv`: `genre`, `mood`, `energy`, `acousticness` (+ metadata)

**Algorithm Recipe** (points per song, higher = better fit):

| Signal | Points |
|---|---|
| genre match | +2.0 |
| mood match | +1.0 |
| energy closeness | +1.5 × (1 − \|song.energy − target_energy\|) |
| acoustic bonus (if `likes_acoustic` and `acousticness ≥ 0.6`) | +0.5 |

Genre is weighted highest (a match among ~17 genres is a strong, deliberate signal). Mood is discounted to 1.0 because energy already captures much of the same "vibe." Energy is graded (close counts), sitting between mood and genre. Acousticness is a small tie-breaker.

**Ranking:** sum the points, sort descending, take top-K.

**Expected biases**
- **Over-prioritizes genre.** A perfect mood + energy match with the "wrong" genre can still lose to a genre-only match — great cross-genre songs get buried.
- **Exact-match blind spots.** `indie pop` won't match `pop`; near-synonym genres/moods score zero.
- **Popularity/diversity are ignored.** No novelty or artist-variety logic, so results can cluster around one artist or sound.

---

## Getting Started

### Setup

1. Create a virtual environment (optional but recommended):

   ```bash
   python -m venv .venv
   source .venv/bin/activate      # Mac or Linux
   .venv\Scripts\activate         # Windows

2. Install dependencies

```bash
pip install -r requirements.txt
```

3. Run the app:

```bash
python -m src.main
```

### Running Tests

Run the starter tests with:

```bash
pytest
```

You can add more tests in `tests/test_recommender.py`.

---

## Sample Recommendation Output

Running `python -m src.main` with the profile `genre=pop, mood=happy, energy=0.8` produces:

```
=======================
  TOP RECOMMENDATIONS  
=======================

1. Sunrise City  —  Neon Echo
     Score:  4.47
     Why:    genre match (pop) (+2.0), mood match (happy) (+1.0), energy fit (0.98) (+1.47)

2. Gym Hero  —  Max Pulse
     Score:  3.30
     Why:    genre match (pop) (+2.0), energy fit (0.87) (+1.30)

3. Rooftop Lights  —  Indigo Parade
     Score:  2.44
     Why:    mood match (happy) (+1.0), energy fit (0.96) (+1.44)

4. Groove Machine  —  Funkadrift
     Score:  1.50
     Why:    energy fit (1.00) (+1.50)

5. Broken Amps  —  Static Revolt
     Score:  1.43
     Why:    energy fit (0.95) (+1.43)
```

**Screenshot or video** *(optional)*: <!-- Insert a screenshot or demo video link here -->

---

## Experiments You Tried

Use this section to document the experiments you ran. For example:

- What happened when you changed the weight on genre from 2.0 to 0.5
- What happened when you added tempo or valence to the score
- How did your system behave for different types of users

---

## Limitations and Risks

Summarize some limitations of your recommender.

Examples:

- It only works on a tiny catalog
- It does not understand lyrics or language
- It might over favor one genre or mood

You will go deeper on this in your model card.

---

## Reflection

Read and complete `model_card.md`:

[**Model Card**](model_card.md)

Write 1 to 2 paragraphs here about what you learned:

- about how recommenders turn data into predictions
- about where bias or unfairness could show up in systems like this



