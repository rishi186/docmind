import os
import sys
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

st.set_page_config(
    page_title="Document Manager",
    page_icon="D",
    layout="centered",
    initial_sidebar_state="collapsed",
)

from shared_styles import inject_page_css, page_header
from src.security import escape_html

inject_page_css()
page_header(
    icon_bg="#6366F1,#818CF8",
    icon_char="D",
    title="Document Manager",
    description="Inspect indexed chunks, browse content, and manage your collections.",
)

if "vectorstore" not in st.session_state or not st.session_state.get("vectorstore"):
    st.markdown("")
    st.warning("No documents indexed yet. Upload and process documents on the main page first.")
    st.stop()

from src.vectorstore.embedder import get_collection_stats

vectorstore = st.session_state.vectorstore
stats = get_collection_stats(vectorstore)
ing_stats = st.session_state.get("ingestion_stats", {})

st.markdown(f"""<div class="metric-grid">
  <div class="mc"><div class="mc-val">{stats['total_chunks']}</div><div class="mc-label">Total Chunks</div></div>
  <div class="mc"><div class="mc-val">{ing_stats.get('files_loaded', 0)}</div><div class="mc-label">Files Loaded</div></div>
  <div class="mc"><div class="mc-val">{escape_html(st.session_state.get('collection_name', 'default'))}</div><div class="mc-label">Collection</div></div>
</div>""", unsafe_allow_html=True)

if st.session_state.get("all_docs"):
    search_term = st.text_input("Filter chunks by keyword", placeholder="Type to search...")

    docs_to_show = st.session_state.all_docs
    if search_term:
        docs_to_show = [
            d for d in docs_to_show
            if search_term.lower() in d.page_content.lower()
        ]

    st.caption(f"Showing {len(docs_to_show)} of {len(st.session_state.all_docs)} chunks")

    for i, doc in enumerate(docs_to_show[:50]):
        fname = doc.metadata.get("source_filename", "unknown")
        page = doc.metadata.get("page_number", "N/A")
        preview = doc.page_content[:300]
        if len(doc.page_content) > 300:
            preview += "..."

        st.markdown(
            f'<div class="chunk-card">'
            f'<div class="chunk-meta">'
            f'<span class="chunk-tag">{escape_html(fname)}</span>'
            f'<span class="chunk-tag">Page {escape_html(str(page))}</span>'
            f'<span style="color:#9C9690">Chunk {i + 1}</span>'
            f'</div>'
            f'<div class="chunk-text">{escape_html(preview)}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    if len(docs_to_show) > 50:
        st.caption("Showing first 50 chunks. Use the filter to narrow results.")
else:
    st.info("No chunk data available in session.")
