"""
Command line runner for the Music Recommender Simulation.

Two modes:
- Default (Phase 1): prints recommendations for a fixed example profile.
      python -m src.main
- RAG (Phase 2): free-text query routed through the Gemini + vector-search
  pipeline (falls back to offline scoring when there is no GEMINI_API_KEY).
      python -m src.main --rag "high energy rock for the gym"
      python -m src.main --rag "chill acoustic study music" --k 5 --top-n 12
"""

import argparse
import os

from dotenv import load_dotenv

try:
    # Works when run as a module: `python -m src.main`
    from src.recommender import load_songs, recommend_songs
except ImportError:
    # Works when run as a script from src/: `python main.py`
    from recommender import load_songs, recommend_songs

# Resolve data path relative to this file so main.py works from any directory.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SONGS_CSV = os.path.join(PROJECT_ROOT, "data", "songs.csv")


def run_default() -> None:
    """Phase 1 behaviour: fixed example profile over the whole catalog."""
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


def run_rag(query: str, top_n: int, k: int) -> None:
    """Phase 2 behaviour: free-text query through the RAG pipeline."""
    # Imported lazily so the default mode has zero AI dependencies.
    try:
        from src.rag_pipeline import RagRecommender
    except ImportError:
        from rag_pipeline import RagRecommender

    rec = RagRecommender()
    result = rec.recommend_from_text(query, top_n=top_n, k=k)

    print()
    print(f'Query:  "{result["query"]}"   (mode: {result["mode"]})')
    prefs = result["prefs"]
    print(f"Understood: genre={prefs.get('genre')}, mood={prefs.get('mood')}, "
          f"energy={prefs.get('energy')}, likes_acoustic={prefs.get('likes_acoustic')}")
    for note in result["fallbacks"]:
        print(f"  [note] {note}")

    header = "  TOP RECOMMENDATIONS  "
    print()
    print("=" * len(header))
    print(header)
    print("=" * len(header))
    print()
    for rank, r in enumerate(result["recommendations"], start=1):
        cosine = f", similarity {r['cosine']:.3f}" if r["cosine"] is not None else ""
        print(f"{rank}. {r['title']}  —  {r['artist']}")
        print(f"     Score:  {r['score']:.2f}{cosine}")
        print(f"     Why:    {r['reasons']}")
        print()

    if result["explanation"]:
        print("Why this set:")
        print(f"  {result['explanation']}")
        print()

    v = result["verdict"]
    print(f"Final verdict: {v['verdict'].upper()} ({v['relevance_score']}/100)")
    print(f"  {v['reasoning']}")
    print()


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Music Recommender Simulation")
    parser.add_argument(
        "--rag", metavar="QUERY",
        help="Free-text request routed through the Gemini + vector-search pipeline.",
    )
    parser.add_argument("--top-n", type=int, default=10,
                        help="Candidates to retrieve via vector search (default 10).")
    parser.add_argument("--k", type=int, default=5,
                        help="Recommendations to show (default 5).")
    args = parser.parse_args()

    if args.rag:
        run_rag(args.rag, top_n=args.top_n, k=args.k)
    else:
        run_default()


if __name__ == "__main__":
    main()
