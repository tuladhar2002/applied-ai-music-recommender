# Rough Sketch — Data Flow

A quick map of how a set of user preferences turns into a ranked list of songs.
This is the plan the logic in `recommender.py` should follow.

```
   INPUT                    PROCESS                          OUTPUT
   (User Prefs)             (The Loop: judge every song)     (The Ranking)

  ┌───────────────┐        ┌──────────────────────────┐     ┌────────────────┐
  │ favorite_genre│        │ for song in songs:       │     │ Top K          │
  │ favorite_mood │  ───▶  │   score, reasons =       │ ──▶ │ recommendations│
  │ target_energy │        │       score_song(prefs,  │     │                │
  │ likes_acoustic│        │                   song)  │     │ 1. Sunrise City│
  └───────────────┘        │   keep (song, score,     │     │ 2. Gym Hero    │
                           │         reasons)         │     │ 3. ...         │
        +                  └──────────────────────────┘     └────────────────┘
  ┌───────────────┐                    │
  │ songs.csv     │                    ▼
  │ (21 songs)    │  ───▶     sort by score DESC
  │ load_songs()  │           take first K
  └───────────────┘
```

## Step-by-step

### 1. INPUT — gather the two data sources
- **User Prefs** — a profile: `{genre, mood, energy, likes_acoustic}`.
- **Song catalog** — `load_songs("data/songs.csv")` reads the 21 rows into a
  list of dicts (id, title, artist, genre, mood, energy, tempo_bpm, valence,
  danceability, acousticness).

### 2. PROCESS — the loop (judge every individual song)
Walk the whole catalog, one song at a time. For each song call
`score_song(prefs, song)`, which returns:
- `score` — a number (higher = better fit)
- `reasons` — list of strings explaining *why* it scored (for the explanation)

**Scoring recipe applied per song:**
| Signal | Points |
|---|---|
| genre match | +2.0 |
| mood match | +1.0 |
| energy closeness | +1.5 × (1 − \|song.energy − target_energy\|) |
| acoustic bonus (if likes_acoustic) | +0.5 |

Collect every result as a `(song, score, reasons)` tuple.

### 3. OUTPUT — the ranking (Top K)
- **Sort** all scored songs by `score`, descending.
- **Slice** the first `k` (default 5).
- **Return / print** each as `(song, score, explanation)` where the explanation
  is built from the `reasons` list — e.g. "Because: genre match (pop),
  energy fits."

## Where each piece lives
| Stage | Function |
|---|---|
| INPUT | `load_songs()` |
| PROCESS | `score_song()` called inside `recommend_songs()` |
| OUTPUT | sort + slice inside `recommend_songs()`, printed by `main()` |
