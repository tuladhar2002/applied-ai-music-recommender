"""
Streamlit frontend for the RAG music recommender.

Type anything ("something chill for late-night studying", "high-energy gym
songs", "sad acoustic rainy day") and the Gemini agent turns it into a vector
search over the song catalog; the original scoring algorithm ranks the matches;
and Gemini gives a final verdict on the batch.

Run:
    streamlit run app.py
"""

import os
import sys

import streamlit as st
from dotenv import load_dotenv

# Make `src` importable when Streamlit runs this file directly.
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.rag_pipeline import RagRecommender  # noqa: E402

load_dotenv()

st.set_page_config(page_title="RAG Music Recommender", page_icon="🎵", layout="wide")


@st.cache_resource(show_spinner="Loading catalog and building vector index...")
def get_recommender(rebuild_token: int) -> RagRecommender:
    # rebuild_token participates in the cache key so the sidebar button can force
    # a rebuild by incrementing it.
    return RagRecommender(rebuild=bool(rebuild_token))


VERDICT_COLOR = {"good": "🟢", "mediocre": "🟡", "poor": "🔴"}


def main() -> None:
    st.title("🎵 RAG Music Recommender")
    st.caption(
        "Free text → Gemini understanding → vector search → the original scoring "
        "algorithm → an AI verdict on the batch."
    )

    if "rebuild_token" not in st.session_state:
        st.session_state.rebuild_token = 0

    rec = get_recommender(st.session_state.rebuild_token)

    # ---- Sidebar: status + controls ----
    with st.sidebar:
        st.header("Status")
        if rec.has_ai:
            st.success("AI features ON")
        else:
            st.warning("OFFLINE fallback (no GEMINI_API_KEY)")
        st.write(f"**Songs:** {len(rec.songs)}")

        st.header("Controls")
        top_n = st.slider("Candidates from vector search (top-N)", 3, 25, 10)
        k = st.slider("Recommendations to show (top-k)", 1, 10, 5)
        if st.button("♻️ Rebuild vector index"):
            st.session_state.rebuild_token += 1
            st.cache_resource.clear()
            st.rerun()

    query = st.text_input(
        "What do you want to listen to?",
        placeholder="e.g. something chill for late-night studying",
    )
    go = st.button("Recommend", type="primary")

    if not go:
        return
    if not query.strip():
        st.info("Type a request first.")
        return

    with st.spinner("Thinking..."):
        result = rec.recommend_from_text(query, top_n=top_n, k=k)

    # ---- What Gemini understood ----
    st.subheader("What the agent understood")
    prefs = result["prefs"]
    cols = st.columns(4)
    cols[0].metric("Genre", prefs.get("genre") or "—")
    cols[1].metric("Mood", prefs.get("mood") or "—")
    cols[2].metric("Energy", f"{prefs.get('energy'):.2f}"
                   if prefs.get("energy") is not None else "—")
    cols[3].metric("Acoustic?", "yes" if prefs.get("likes_acoustic") else "no")
    st.caption(f"Mode: **{result['mode']}**")
    for note in result["fallbacks"]:
        st.warning(note)

    # ---- Recommendations ----
    st.subheader("Recommendations")
    for rank, r in enumerate(result["recommendations"], start=1):
        cosine = f" · similarity {r['cosine']:.3f}" if r["cosine"] is not None else ""
        st.markdown(
            f"**{rank}. {r['title']} — {r['artist']}**  \n"
            f"score `{r['score']:.2f}`{cosine}  \n"
            f"_{r['reasons']}_"
        )

    # ---- Explanation ----
    if result["explanation"]:
        st.subheader("Why this set")
        st.write(result["explanation"])

    # ---- Final verdict ----
    st.subheader("Final verdict (AI self-check)")
    v = result["verdict"]
    badge = VERDICT_COLOR.get(v["verdict"], "⚪")
    st.markdown(f"### {badge} {v['verdict'].upper()} — {v['relevance_score']}/100")
    st.progress(v["relevance_score"] / 100)
    st.write(v["reasoning"])

    # ---- Retrieved candidates (transparency) ----
    with st.expander("Vector-search candidates (before scoring)"):
        st.dataframe(result["candidates"], use_container_width=True)


if __name__ == "__main__":
    main()
