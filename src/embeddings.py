"""
Vector search over the song catalog ("the CSV as a vector database").

Each song is turned into a short text description, embedded with Gemini's
embedding model, and the vectors are cached to disk so we only pay for
embeddings once (reproducibility + speed). At query time we embed the user's
text and rank songs by cosine similarity.

The cache (``data/song_embeddings.json``) is keyed by a hash of (model + the
exact song descriptions). If the catalog changes, the hash changes and the
index rebuilds automatically.
"""

import hashlib
import json
import os
from typing import Dict, List, Optional, Tuple

import numpy as np

from src.logging_config import get_logger

log = get_logger()

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CACHE_PATH = os.path.join(PROJECT_ROOT, "data", "song_embeddings.json")

# Human-readable energy buckets make the embedding text richer than a bare number.
def _energy_word(energy: float) -> str:
    if energy >= 0.75:
        return "high energy"
    if energy >= 0.5:
        return "medium energy"
    return "low energy"


def _acoustic_word(acousticness: float) -> str:
    return "acoustic" if acousticness >= 0.5 else "electric"


def song_to_text(song: Dict) -> str:
    """Build the text we embed for a song (title, artist, and vibe words)."""
    return (
        f"{song['title']} by {song['artist']}. "
        f"Genre {song['genre']}, mood {song['mood']}, "
        f"{_energy_word(song['energy'])}, "
        f"{'danceable' if song['danceability'] >= 0.6 else 'not very danceable'}, "
        f"{_acoustic_word(song['acousticness'])}."
    )


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Cosine similarity between vector `a` and each row of matrix `b`."""
    a_norm = a / (np.linalg.norm(a) + 1e-12)
    b_norm = b / (np.linalg.norm(b, axis=1, keepdims=True) + 1e-12)
    return b_norm @ a_norm


class EmbeddingIndex:
    """Builds/caches song embeddings and runs cosine-similarity search."""

    def __init__(self, agent, cache_path: str = DEFAULT_CACHE_PATH) -> None:
        # `agent` is a GeminiAgent (needs .embed_texts / .embed_query).
        self.agent = agent
        self.cache_path = cache_path
        self.songs: List[Dict] = []
        self.matrix: Optional[np.ndarray] = None  # shape (n_songs, dim)
        self._catalog_hash: str = ""

    # ------------------------------------------------------------------
    # Build / load
    # ------------------------------------------------------------------

    @staticmethod
    def _hash(texts: List[str]) -> str:
        joined = "\n".join(texts)
        payload = f"{joined}".encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    def load_or_build(self, songs: List[Dict], rebuild: bool = False) -> None:
        """Populate the index, reusing the disk cache when it is still valid."""
        self.songs = songs
        texts = [song_to_text(s) for s in songs]
        self._catalog_hash = self._hash(texts)

        if not rebuild and self._load_cache():
            log.info("Loaded %d song embeddings from cache", len(self.songs))
            return

        log.info("Building embeddings for %d songs (model call)...", len(songs))
        vectors = self.agent.embed_texts(texts, task_type="RETRIEVAL_DOCUMENT")
        self.matrix = np.array(vectors, dtype=np.float32)
        self._save_cache()
        log.info("Built and cached %d embeddings (dim=%d)",
                 self.matrix.shape[0], self.matrix.shape[1])

    def _load_cache(self) -> bool:
        if not os.path.exists(self.cache_path):
            return False
        try:
            with open(self.cache_path, "r", encoding="utf-8") as f:
                blob = json.load(f)
        except (OSError, json.JSONDecodeError) as exc:
            log.warning("Could not read embedding cache: %s", exc)
            return False

        if blob.get("model_hash") != self._catalog_hash:
            log.info("Embedding cache is stale (catalog changed); will rebuild")
            return False

        self.matrix = np.array(blob["vectors"], dtype=np.float32)
        return self.matrix.shape[0] == len(self.songs)

    def _save_cache(self) -> None:
        try:
            with open(self.cache_path, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "model_hash": self._catalog_hash,
                        "vectors": self.matrix.tolist(),
                    },
                    f,
                )
        except OSError as exc:
            log.warning("Could not write embedding cache: %s", exc)

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------

    def search(self, query_text: str, top_n: int = 10) -> List[Tuple[Dict, float]]:
        """Return the top_n (song, cosine_similarity) pairs for the query text."""
        if self.matrix is None:
            raise RuntimeError("Index not built. Call load_or_build() first.")

        query_vec = np.array(self.agent.embed_query(query_text), dtype=np.float32)
        sims = cosine_similarity(query_vec, self.matrix)
        # argsort descending; take top_n.
        order = np.argsort(-sims)[:top_n]
        results = [(self.songs[i], float(sims[i])) for i in order]
        log.info("vector search top %d cosines: %s",
                 top_n, [round(s, 3) for _, s in results])
        return results
