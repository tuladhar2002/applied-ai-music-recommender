"""
Command line runner for the Music Recommender Simulation.

This file helps you quickly run and test your recommender.

You will implement the functions in recommender.py:
- load_songs
- score_song
- recommend_songs
"""

import os

try:
    # Works when run as a module: `python -m src.main`
    from src.recommender import load_songs, recommend_songs
except ImportError:
    # Works when run as a script from src/: `python main.py`
    from recommender import load_songs, recommend_songs

# Resolve data path relative to this file so main.py works from any directory.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SONGS_CSV = os.path.join(PROJECT_ROOT, "data", "songs.csv")


def main() -> None:
    songs = load_songs(SONGS_CSV)

    # Starter example profile
    user_prefs = {"genre": "pop", "mood": "happy", "energy": 0.8}

    recommendations = recommend_songs(user_prefs, songs, k=5)

    header = "  TOP RECOMMENDATIONS  "
    print()
    print("=" * len(header))
    print(header)
    print("=" * len(header))
    print()

    for rank, (song, score, explanation) in enumerate(recommendations, start=1):
        print(f"{rank}. {song['title']}  —  {song['artist']}")
        print(f"     Score:  {score:.2f}")
        print(f"     Why:    {explanation}")
        print()


if __name__ == "__main__":
    main()
