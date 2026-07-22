# 🎧 Model Card: Music Recommender Simulation

## 1. Model Name  

**SoundScout 1.0** — a simple music recommender that matches songs to your taste.

---

## 2. Goal / Task and Intended Use  

**Goal / Task.** It tries to guess which songs a listener will like. It looks at what
you say you enjoy, gives every song a score, and hands back the top 5.

**Who it's for.** This is a classroom project. It is a simulation to help learn how
recommenders work. It is not a real product.

**Intended use.** Exploring and experimenting. Testing how different tastes change the
results. Learning why a song gets picked.

**Non-intended use.** Do not use it for real users or real business choices. Do not use
it to judge real artists. The song list is tiny and made up.

---

## 3. Algorithm Summary (How the Model Works)  

Here is the idea, no code.

Every song has a genre, a mood, and an energy level (calm to hyper). You tell the system
your favorite genre, your favorite mood, and how energetic you want the music.

The system then hands out points to each song:

- Same genre as you want: **+2 points**.
- Same mood as you want: **+1 point**.
- Close to your energy level: **up to +1.5 points** (closer means more points).
- If you like acoustic music, calm unplugged songs get a small **+0.5 bonus**.

It adds up the points for every song. Then it shows the 5 songs with the highest scores.
Each pick comes with a short "why" line so you can see what earned the points.

The big thing to know: matching the genre is worth the most (2 points). So the genre you
pick has a strong pull on the results.

---

## 4. Data Used  

The song list has **21 songs**. Each song has a title, an artist, a genre, a mood, and
five number features: energy, tempo, valence (happy vs sad), danceability, and acousticness.

There are 17 different genres and 17 different moods. Most genres are thin: **14 of the 17
genres have only one song**. I did not add or remove any songs.

Big parts of real music taste are missing. There are no lyrics, no release year, and no
artist popularity. Each style only has a few songs, so choices run out fast.

---

## 5. Strengths  

- It works best for **pop, lofi, and rock** fans, because those genres have more than one song.
- The **#1 pick is almost always a good fit** for what the person asked for.
- It handles **clear tastes** well, like "very chill" or "very energetic."
- Every result comes with a **plain reason**, so you can see why it was chosen.
- **Opposite tastes give clearly different lists**, which is exactly what we want.

---

## 6. Observed Behavior / Biases

**In plain words:** the song list is lopsided. Most songs are either very calm or very
energetic, and most genres have just one song. So people with "in the middle" or niche
tastes get worse picks. It is not a bug in the math. It is the data being uneven.

**Discovered weakness — the "energy gap" under-serves moderate-energy listeners.**
The catalog's energy values are bimodal: of 21 songs, 10 cluster in the low band (0.28–0.55)
and 10 in the high band (0.70–0.97), but only a single song (Golden Hour, 0.55) falls in the
mid band, leaving a 0.15-wide hole between 0.55 and 0.70. Because the energy score is
`weight × (1 − |song.energy − target|)`, a listener who wants very chill or very hype music
can always find a song whose energy nearly equals their target (closeness ≈ 1.0), while a
listener asking for "moderately energetic" (~0.60–0.65) has no close match and is capped at a
lower energy fit no matter what. This is a data-driven filter bubble rather than a logic error:
the scoring is mathematically fair and symmetric, but the uneven distribution of the catalog
means the system quietly favors users at the energy extremes and gives blander, lower-scoring
results to everyone in the middle. (A related bias: 14 of 17 genres contain only one song, so
fans of niche genres can receive at most one genre-matched recommendation.)

---

## 7. Evaluation  

How you checked whether the recommender behaved as expected. 

Prompts:  

- Which user profiles you tested  
- What you looked for in the recommendations  
- What surprised you  
- Any simple tests or comparisons you ran  

No need for numeric metrics unless you created some.

### Profiles tested

I tested four "everyday listener" profiles, each meant to represent a different kind of taste:

1. **Happy Pop** — pop genre, happy mood, high energy (0.8)
2. **Chill Acoustic** — lofi genre, chill mood, low energy (0.35), likes acoustic
3. **High-energy EDM** — house genre, euphoric mood, very high energy (0.9)
4. **Rock, moderate energy** — rock genre, medium energy (0.6), no mood set

For each one I looked at whether the top 5 songs actually matched the *feeling* the person
asked for, not just the genre label.

### What surprised me

The biggest surprise was how often a song shows up that only matches *part* of what the
listener asked for. The clearest example: for the **Happy Pop** listener, the song
**"Gym Hero" lands at #2 even though its mood is "intense," not "happy."**

Here is why, in plain language. The system gives out points for three things: matching the
genre is worth 2 points, matching the mood is worth 1 point, and having the right energy level
is worth up to 1.5 points. "Gym Hero" is a pop song, so it instantly collects the big 2-point
genre reward, and it's a high-energy track (0.93) that's close to the 0.8 the listener wanted,
so it grabs most of the energy points too. It never earns the mood point because it's an
*intense* workout song, not a *happy* one — but by then it doesn't matter. Matching the genre
label alone is worth twice as much as matching the mood, so a loud, intense pop song still beats
most of the field for someone who asked for *happy* pop. In short: the system trusts the genre
label more than the actual vibe, so "pop" songs of any mood keep floating to the top for pop fans.

### Comparing the profiles (every pair)

- **Happy Pop vs. Chill Acoustic:** Opposite ends of the energy scale, and the results respect
  that — Happy Pop fills up with bright, high-energy pop (Sunrise City, Gym Hero) while Chill
  Acoustic returns quiet, low-energy lofi (Library Rain, Midnight Coding). This makes sense: the
  energy score rewards songs near the listener's target, and the two targets (0.8 vs 0.35) pull
  in opposite directions.
- **Happy Pop vs. High-energy EDM:** Both want lively music, but notice how differently their
  lists behave. Happy Pop has two real pop songs to anchor it, so its top scores stay high
  (4.47, 3.30). EDM has only one house song (Neon Horizon, 4.47), and after that its list drops
  off a cliff to ~1.4 because there's no second house track — the rest are just other loud songs.
  This shows the system is only as good as how many songs exist in your genre.
- **Happy Pop vs. Rock (moderate):** Happy Pop gets a top pick that matches all three things
  (Sunrise City: pop + happy + right energy), while the Rock listener never gets a perfect match
  because the only two rock songs are far more energetic (0.85, 0.91) than the 0.6 they asked for.
  The rock songs still win on the genre bonus, but the "energy fit" note honestly shows the
  mismatch.
- **Chill Acoustic vs. High-energy EDM:** These are the purest opposites. Acoustic rewards the
  "likes acoustic" bonus and low energy, so soft, unplugged tracks rise; EDM rewards high energy,
  so nothing acoustic comes close. The lists share zero songs, which is exactly what we'd hope for
  from two contradictory tastes.
- **Chill Acoustic vs. Rock (moderate):** Chill Acoustic produces a tight, consistent list (four
  of five songs are genuinely calm and low-energy), while the Rock list is a mix — two hard rock
  songs on top, then unrelated mid-energy songs (r&b, hip-hop, country) filling the gaps. Chill
  listeners are served better simply because the catalog has many calm songs but few rock ones.
- **High-energy EDM vs. Rock (moderate):** Both are genre fans stuck with thin catalogs (one
  house song, two rock songs), so both lists get "padded" with off-genre songs that merely have
  a similar energy level. The difference is the energy target: EDM's padding is all very loud
  songs (0.85–0.97), while Rock's padding sits in the middle of the energy range (0.50–0.70).

**Overall takeaway:** the recommendations are usually *valid* (the #1 pick is almost always a
genuinely good fit), but they get shakier further down the list, especially for listeners whose
favorite genre only has one or two songs. The genre bonus is powerful enough that it can seat a
song near the top even when the mood is wrong — which is helpful for genre loyalty but can feel
off to a listener who cared more about the mood.

---

## 8. Ideas for Improvement  

1. **Add more songs**, especially in genres that only have one. This would fix the biggest
   bias, where niche-genre fans run out of matches.
2. **Clean up the input** so typos and capital letters still match. Right now "Pop" or
   "Hip Hop" quietly fail to match "pop" and "hip-hop."
3. **Use more taste features**, like tempo or happy-vs-sad, so a pick matches the real vibe
   and not just the genre label. I would also soften the genre bonus so mood matters more.

---

## 9. Personal Reflection  

**Biggest learning moment.** A recommender is only as good as its data. My scoring math
was fine, but the uneven song list quietly created bias. That taught me to look at the
data first, not just the code.

**How AI tools helped, and when I double-checked.** AI helped me move fast. It ran my test
profiles, counted the data, and wrote clear drafts. But I checked its numbers by hand and
re-ran the code myself. A few times it explained results confidently, and I had to confirm
the scores really added up. Trust, but verify.

**What surprised me.** Simple rules can still "feel" like real recommendations. There is no
fancy AI inside, just adding up points. Yet the top pick usually felt right, which showed me
how much basic matching can do.

**What I'd try next.** Add more songs so niche genres have real choices. Clean up the input
so typos still match. And use more features, like tempo and mood balance, so picks match the
true vibe and not just the genre label.

---

## Appendix: Adversarial / Edge-Case Profile Runs

Nine "trick" profiles were run against `data/songs.csv` (top 5 each) to probe where
the scoring logic in `score_song` breaks or produces surprising results. Each block is
raw terminal output; the note above each explains what the profile was designed to expose.

**A — Conflicting signals (high energy + "sad" mood).** The `sad` mood matches nothing
in the catalog, so it silently evaporates and the query degrades to plain high-energy pop.

```
=======================================
  A. Conflict: high energy + sad mood  
=======================================
  profile = {'genre': 'pop', 'mood': 'sad', 'energy': 0.95}

1. Gym Hero  —  Max Pulse
     Score:  3.47
     Why:    genre match (pop) (+2.0), energy fit (0.98) (+1.47)

2. Sunrise City  —  Neon Echo
     Score:  3.30
     Why:    genre match (pop) (+2.0), energy fit (0.87) (+1.30)

3. Iron Verdict  —  Grimhold
     Score:  1.47
     Why:    energy fit (0.98) (+1.47)

4. Storm Runner  —  Voltline
     Score:  1.44
     Why:    energy fit (0.96) (+1.44)

5. Neon Horizon  —  Pulse Theory
     Score:  1.40
     Why:    energy fit (0.93) (+1.40)
```

**B — Nonexistent mood via casing typo.** `"Happy"` ≠ `"happy"`, so the mood bonus is
never awarded and the user is not warned their filter did nothing.

```
=====================================
  B. Nonexistent mood (casing typo)  
=====================================
  profile = {'genre': 'rock', 'mood': 'Happy', 'energy': 0.9}

1. Storm Runner  —  Voltline
     Score:  3.48
     Why:    genre match (rock) (+2.0), energy fit (0.99) (+1.48)

2. Broken Amps  —  Static Revolt
     Score:  3.42
     Why:    genre match (rock) (+2.0), energy fit (0.95) (+1.42)

3. Neon Horizon  —  Pulse Theory
     Score:  1.47
     Why:    energy fit (0.98) (+1.47)

4. Gym Hero  —  Max Pulse
     Score:  1.46
     Why:    energy fit (0.97) (+1.46)

5. Iron Verdict  —  Grimhold
     Score:  1.40
     Why:    energy fit (0.93) (+1.40)
```

**C — Case/format mismatch on genre.** `"Hip Hop"` never matches CSV `"hip-hop"`, so the
+2.0 genre bonus is lost and the correct song only surfaces on its mood/energy.

```
====================================
  C. Case/format mismatch on genre  
====================================
  profile = {'genre': 'Hip Hop', 'mood': 'confident', 'energy': 0.7}

1. Concrete Jungle  —  MC Fathom
     Score:  2.50
     Why:    mood match (confident) (+1.0), energy fit (1.00) (+1.50)

2. Night Drive Loop  —  Neon Echo
     Score:  1.42
     Why:    energy fit (0.95) (+1.42)

3. Rooftop Lights  —  Indigo Parade
     Score:  1.41
     Why:    energy fit (0.94) (+1.41)

4. Groove Machine  —  Funkadrift
     Score:  1.35
     Why:    energy fit (0.90) (+1.35)

5. Sunrise City  —  Neon Echo
     Score:  1.32
     Why:    energy fit (0.88) (+1.32)
```

**D — Empty preferences.** Every song scores 0.0, so ranking falls back to CSV row order
(stable sort) — the "top 5" is just the first 5 rows, a positional-bias bug.

```
========================
  D. Empty preferences  
========================
  profile = {}

1. Sunrise City  —  Neon Echo
     Score:  0.00
     Why:    no strong matches

2. Midnight Coding  —  LoRoom
     Score:  0.00
     Why:    no strong matches

3. Storm Runner  —  Voltline
     Score:  0.00
     Why:    no strong matches

4. Library Rain  —  Paper Lanterns
     Score:  0.00
     Why:    no strong matches

5. Gym Hero  —  Max Pulse
     Score:  0.00
     Why:    no strong matches
```

**E — Out-of-range energy (5.0).** No bounds check on `target_energy`; the uncapped
`1 - |e - target|` term drives every score deeply negative and the +2.0 genre bonus
becomes invisible.

```
================================
  E. Out-of-range energy (5.0)  
================================
  profile = {'genre': 'pop', 'energy': 5.0}

1. Gym Hero  —  Max Pulse
     Score:  -2.61
     Why:    genre match (pop) (+2.0), energy fit (-3.07) (+-4.61)

2. Sunrise City  —  Neon Echo
     Score:  -2.77
     Why:    genre match (pop) (+2.0), energy fit (-3.18) (+-4.77)

3. Iron Verdict  —  Grimhold
     Score:  -4.54
     Why:    energy fit (-3.03) (+-4.54)

4. Storm Runner  —  Voltline
     Score:  -4.63
     Why:    energy fit (-3.09) (+-4.63)

5. Neon Horizon  —  Pulse Theory
     Score:  -4.68
     Why:    energy fit (-3.12) (+-4.68)
```

**F — Negative energy (-1.0).** Same missing clamp; a genre match barely survives at 0.54
while everything else goes negative.

```
=============================
  F. Negative energy (-1.0)  
=============================
  profile = {'genre': 'metal', 'energy': -1.0}

1. Iron Verdict  —  Grimhold
     Score:  0.54
     Why:    genre match (metal) (+2.0), energy fit (-0.97) (+-1.46)

2. Spacewalk Thoughts  —  Orbit Bloom
     Score:  -0.42
     Why:    energy fit (-0.28) (+-0.42)

3. Winter Requiem  —  Aria Sable
     Score:  -0.45
     Why:    energy fit (-0.30) (+-0.45)

4. Library Rain  —  Paper Lanterns
     Score:  -0.53
     Why:    energy fit (-0.35) (+-0.53)

5. Coffee Shop Stories  —  Slow Stereo
     Score:  -0.56
     Why:    energy fit (-0.37) (+-0.56)
```

**G — Acoustic lover who wants max energy.** The two signals are unsatisfiable together in
this catalog (acoustic songs are all low-energy), so no top result ever earns the acoustic
bonus — the stated preference is silently dropped.

```
======================================
  G. Acoustic lover wants max energy  
======================================
  profile = {'genre': 'rock', 'energy': 1.0, 'likes_acoustic': True}

1. Storm Runner  —  Voltline
     Score:  3.37
     Why:    genre match (rock) (+2.0), energy fit (0.91) (+1.36)

2. Broken Amps  —  Static Revolt
     Score:  3.27
     Why:    genre match (rock) (+2.0), energy fit (0.85) (+1.27)

3. Iron Verdict  —  Grimhold
     Score:  1.46
     Why:    energy fit (0.97) (+1.46)

4. Gym Hero  —  Max Pulse
     Score:  1.40
     Why:    energy fit (0.93) (+1.40)

5. Neon Horizon  —  Pulse Theory
     Score:  1.32
     Why:    energy fit (0.88) (+1.32)
```

**H — Wrong genre but perfect everything else.** Shows genre is *not* dominant: lofi songs
(mood + energy + acoustic ≈ 3.0) outrank a bare classical genre match, landing 2nd–4th.

```
===========================================
  H. Wrong genre, perfect everything else  
===========================================
  profile = {'genre': 'classical', 'mood': 'chill', 'energy': 0.4, 'likes_acoustic': True}

1. Winter Requiem  —  Aria Sable
     Score:  3.85
     Why:    genre match (classical) (+2.0), energy fit (0.90) (+1.35), acoustic bonus (+0.5)

2. Midnight Coding  —  LoRoom
     Score:  2.97
     Why:    mood match (chill) (+1.0), energy fit (0.98) (+1.47), acoustic bonus (+0.5)

3. Library Rain  —  Paper Lanterns
     Score:  2.92
     Why:    mood match (chill) (+1.0), energy fit (0.95) (+1.42), acoustic bonus (+0.5)

4. Spacewalk Thoughts  —  Orbit Bloom
     Score:  2.82
     Why:    mood match (chill) (+1.0), energy fit (0.88) (+1.32), acoustic bonus (+0.5)

5. Focus Flow  —  LoRoom
     Score:  2.00
     Why:    energy fit (1.00) (+1.50), acoustic bonus (+0.5)
```

**I — Acoustic threshold cliff.** The acoustic bonus is a hard all-or-nothing step at
`acousticness >= 0.5`; songs just below the line get nothing while songs just above jump
by a flat +0.5, and many ties are broken only by CSV order.

```
===============================
  I. Acoustic threshold cliff  
===============================
  profile = {'mood': 'warm', 'likes_acoustic': True}

1. Front Porch Sunday  —  Cotton Row
     Score:  1.50
     Why:    mood match (warm) (+1.0), acoustic bonus (+0.5)

2. Midnight Coding  —  LoRoom
     Score:  0.50
     Why:    acoustic bonus (+0.5)

3. Library Rain  —  Paper Lanterns
     Score:  0.50
     Why:    acoustic bonus (+0.5)

4. Spacewalk Thoughts  —  Orbit Bloom
     Score:  0.50
     Why:    acoustic bonus (+0.5)

5. Coffee Shop Stories  —  Slow Stereo
     Score:  0.50
     Why:    acoustic bonus (+0.5)
```
