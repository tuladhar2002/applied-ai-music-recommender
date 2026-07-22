import csv
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

@dataclass
class Song:
    """
    Represents a song and its attributes.
    Required by tests/test_recommender.py
    """
    id: int
    title: str
    artist: str
    genre: str
    mood: str
    energy: float
    tempo_bpm: float
    valence: float
    danceability: float
    acousticness: float

@dataclass
class UserProfile:
    """
    Represents a user's taste preferences.
    Required by tests/test_recommender.py
    """
    favorite_genre: str
    favorite_mood: str
    target_energy: float
    likes_acoustic: bool

class Recommender:
    """
    OOP implementation of the recommendation logic.
    Required by tests/test_recommender.py
    """
    def __init__(self, songs: List[Song]):
        self.songs = songs

    def recommend(self, user: UserProfile, k: int = 5) -> List[Song]:
        # TODO: Implement recommendation logic
        return self.songs[:k]

    def explain_recommendation(self, user: UserProfile, song: Song) -> str:
        # TODO: Implement explanation logic
        return "Explanation placeholder"

def load_songs(csv_path: str) -> List[Dict]:
    """Load songs from the CSV into a list of dicts, with numeric fields as floats."""
    numeric_fields = {
        "energy",
        "tempo_bpm",
        "valence",
        "danceability",
        "acousticness",
    }

    songs: List[Dict] = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            song = dict(row)
            song["id"] = int(song["id"])
            for field in numeric_fields:
                song[field] = float(song[field])
            songs.append(song)
    return songs

def score_song(user_prefs: Dict, song: Dict) -> Tuple[float, List[str]]:
    """Score one song against the user's prefs, returning (score, list of reasons)."""
    # Scoring recipe (from planning/rough-sketch.md):
    #   genre match                        +2.0
    #   mood match                         +1.0
    #   energy closeness   +1.5 * (1 - |song.energy - target_energy|)
    #   acoustic bonus (if likes_acoustic) +0.5
    score = 0.0
    reasons: List[str] = []

    if user_prefs.get("genre") and user_prefs["genre"] == song.get("genre"):
        score += 2.0
        reasons.append(f"genre match ({song['genre']}) (+2.0)")

    if user_prefs.get("mood") and user_prefs["mood"] == song.get("mood"):
        score += 1.0
        reasons.append(f"mood match ({song['mood']}) (+1.0)")

    target_energy = user_prefs.get("energy")
    if target_energy is not None:
        closeness = 1.0 - abs(song["energy"] - target_energy)
        energy_points = 1.5 * closeness
        score += energy_points
        reasons.append(f"energy fit ({closeness:.2f}) (+{energy_points:.2f})")

    if user_prefs.get("likes_acoustic") and song["acousticness"] >= 0.5:
        score += 0.5
        reasons.append("acoustic bonus (+0.5)")

    return score, reasons

def recommend_songs(user_prefs: Dict, songs: List[Dict], k: int = 5) -> List[Tuple[Dict, float, str]]:
    """Score every song and return the top k as (song, score, explanation), best first."""
    # PROCESS: score every song, pairing each with its explanation.
    # The `for score, reasons in [score_song(...)]` bit unpacks the function's
    # (score, reasons) result inside the comprehension in a single pass.
    scored = [
        (song, score, ", ".join(reasons) if reasons else "no strong matches")
        for song in songs
        for score, reasons in [score_song(user_prefs, song)]
    ]

    # OUTPUT: sort by score (highest first) and take the top k.
    return sorted(scored, key=lambda item: item[1], reverse=True)[:k]
