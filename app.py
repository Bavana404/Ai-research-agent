"""Streamlit web interface for the AI Research Agent.

Launch with::

    streamlit run app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure the project root is on sys.path
_PROJECT_ROOT = Path(__file__).resolve().parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import streamlit as st

from src.agent import run_research
from src.config import settings

# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="AI Research Agent",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Sidebar — configuration
# ---------------------------------------------------------------------------

with st.sidebar:
    st.header("⚙️ Configuration")
    st.markdown("---")

    api_key = st.text_input(
        "OpenAI API Key",
        value=settings.OPENAI_API_KEY,
        type="password",
        help="Your OpenAI API key.",
    )
    tavily_key = st.text_input(
        "Tavily API Key",
        value=settings.TAVILY_API_KEY,
        type="password",
        help="Your Tavily Search API key.",
    )

    st.markdown("---")
    model = st.selectbox(
        "Model",
        ["gpt-4o-mini", "gpt-4o", "gpt-4-turbo", "gpt-3.5-turbo"],
        index=0,
    )
    temperature = st.slider("Temperature", 0.0, 1.0, 0.3, 0.1)
    max_articles = st.slider("Max articles", 3, 20, settings.MAX_ARTICLES)
    top_results = st.slider("Results per query", 2, 10, settings.TOP_RESULTS)

    st.markdown("---")
    st.caption("Settings are applied to the next research run.")

# Override config with sidebar values at runtime
import os  # noqa: E402

os.environ["OPENAI_API_KEY"] = api_key
os.environ["TAVILY_API_KEY"] = tavily_key
os.environ["MODEL_NAME"] = model
os.environ["TEMPERATURE"] = str(temperature)
os.environ["MAX_ARTICLES"] = str(max_articles)
os.environ["TOP_RESULTS"] = str(top_results)

# Reload config to pick up sidebar changes
from src.config import Settings  # noqa: E402

settings_override = Settings()

# ---------------------------------------------------------------------------
# Main page
# ---------------------------------------------------------------------------

st.title("🔬 AI Research Agent")
st.markdown(
    "Autonomously research any topic and generate a structured report "
    "with citations."
)

# Input
question = st.text_area(
    "Enter your research question:",
    placeholder="What are the latest advances in multimodal AI?",
    height=80,
)

col1, col2 = st.columns([1, 5])
with col1:
    run_button = st.button("🚀 Research", type="primary", use_container_width=True)
with col2:
    if st.button("📋 Load example"):
        question = "What are the latest advances in multimodal AI?"
        st.rerun()

# ---------------------------------------------------------------------------
# Run research
# ---------------------------------------------------------------------------

if run_button and question.strip():
    # Progress display
    status_container = st.status("Researching...", expanded=True)
    progress_bar = st.progress(0)

    def _streamlit_progress(step: str, current: int, total: int) -> None:
        progress_bar.progress(current / total)
        status_container.update(label=f"Step {current}/{total}: {step}")

    with status_container:
        result = run_research(
            question.strip(),
            on_progress=_streamlit_progress,
            max_articles=max_articles,
        )
        status_container.update(label="Research complete!", state="complete")

    # Summary metrics
    st.markdown("---")
    cols = st.columns(4)
    cols[0].metric("Sources found", result.search_results_count)
    cols[1].metric("Pages scraped", result.successful_scrapes)
    cols[2].metric("Summaries", len(result.summaries))
    cols[3].metric("Elapsed", f"{result.elapsed_seconds:.1f}s")

    # Intermediate data (expandable)
    with st.expander("📋 Research Plan", expanded=False):
        if result.plan:
            for i, item in enumerate(result.plan.plan_items, 1):
                st.markdown(f"{i}. {item}")
            st.markdown("**Search Queries:**")
            for q in result.plan.search_queries:
                st.markdown(f"- `{q}`")

    with st.expander("📑 Source Summaries", expanded=False):
        for i, s in enumerate(result.summaries, 1):
            st.markdown(f"**{i}. {s.title}**")
            st.markdown(f"_{s.url}_")
            st.markdown(s.summary)
            st.divider()

    # Final report
    if result.report:
        st.markdown("---")
        st.markdown("## 📄 Research Report")
        st.markdown(result.report.to_markdown())

        # Download buttons
        st.markdown("---")
        dl_cols = st.columns(3)
        with dl_cols[0]:
            st.download_button(
                "📥 Download Markdown",
                data=result.report.to_markdown(),
                file_name=f"report-{result.question[:40].strip()}.md",
                mime="text/markdown",
            )
        with dl_cols[1]:
            st.download_button(
                "📥 Download Plain Text",
                data=result.report.to_plain_text(),
                file_name=f"report-{result.question[:40].strip()}.txt",
                mime="text/plain",
            )
        with dl_cols[2]:
            import json as _json

            st.download_button(
                "📥 Download JSON",
                data=_json.dumps(result.report.to_dict(), indent=2, default=str),
                file_name=f"report-{result.question[:40].strip()}.json",
                mime="application/json",
            )
    else:
        st.error("No report was generated. Check logs for details.")

elif run_button:
    st.warning("Please enter a research question.")
