import json
import os
import sys
import time
import streamlit as st
from dotenv import load_dotenv

from src.security import escape_html, sanitize_filename, validate_file_extension, validate_file_size, validate_file_count

load_dotenv()
sys.path.insert(0, os.path.dirname(__file__))

st.set_page_config(
    page_title="DocMind",
    page_icon="D",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown("""<style>
/* -- Hide Streamlit chrome -- */
#MainMenu {display:none !important;}
footer {display:none !important;}
header[data-testid="stHeader"] {background:transparent !important; backdrop-filter:none !important;}

/* -- App shell -- */
.stApp {background:#FAF9F6 !important;}
.main .block-container {
    padding:0 2rem 6rem !important;
    max-width:760px !important;
}

/* -- Sidebar (collapsed by default) -- */
section[data-testid="stSidebar"] {
    background:#fff !important;
    border-right:1px solid #EBE8E3 !important;
}
section[data-testid="stSidebar"] > div:first-child {padding:1.5rem 1.25rem !important;}
[data-testid="stSidebarNav"] a {
    border-radius:8px !important; padding:7px 12px !important;
    font-size:0.84rem !important; font-weight:500 !important;
    color:#6B6560 !important; transition:all 0.12s ease !important;
}
[data-testid="stSidebarNav"] a:hover {background:#F0EDE8 !important; color:#1A1816 !important;}
[data-testid="stSidebarNav"] a[aria-current="page"] {
    background:#F0EDE8 !important; color:#1A1816 !important; font-weight:600 !important;
}

/* -- Top bar -- */
.topbar {
    display:flex; justify-content:space-between; align-items:center;
    padding:20px 0 18px; border-bottom:1px solid #EBE8E3;
    margin-bottom:0;
}
.topbar-left {display:flex; align-items:center; gap:10px;}
.topbar-logo {
    width:32px; height:32px;
    background:linear-gradient(135deg,#D4A574,#B8956E);
    border-radius:9px; display:inline-flex;
    align-items:center; justify-content:center;
    color:#fff; font-size:15px; font-weight:800;
    letter-spacing:-0.02em;
}
.topbar-title {
    font-size:1.05rem; font-weight:700; color:#1A1816;
    letter-spacing:-0.02em;
}
.topbar-right {display:flex; align-items:center; gap:8px;}
.topbar-model {
    font-size:0.74rem; color:#9C9690; font-weight:500;
    background:#F0EDE8; padding:4px 12px; border-radius:20px;
}

/* -- Welcome hero -- */
.welcome-wrap {padding:72px 0 28px; text-align:center;}
.welcome-greeting {
    font-size:2.1rem; font-weight:700; color:#1A1816;
    letter-spacing:-0.04em; margin-bottom:10px; line-height:1.2;
}
.welcome-sub {
    font-size:0.95rem; color:#6B6560; line-height:1.65;
    max-width:400px; margin:0 auto;
}

/* -- Quick-action chips (welcome screen) -- */
.qa-row {display:flex; gap:8px; justify-content:center; flex-wrap:wrap; margin:28px 0 4px;}
.qa-chip {
    background:#fff; border:1px solid #E8E4DF; border-radius:12px;
    padding:12px 18px; font-size:0.84rem; color:#44403C;
    font-weight:500; cursor:default; transition:all 0.15s ease;
    line-height:1.35; text-align:left; flex:1; min-width:140px; max-width:220px;
}
.qa-chip:hover {border-color:#C4B5FD; background:#FDFCFB;}
.qa-chip-icon {font-size:1.1rem; margin-bottom:4px; display:block;}
.qa-chip-text {color:#6B6560; font-size:0.78rem; font-weight:400;}

/* -- File chips -- */
.file-chip {
    display:inline-flex; align-items:center; gap:7px;
    background:#fff; border:1px solid #E8E4DF; border-radius:8px;
    padding:6px 13px; margin:3px; font-size:0.83rem;
    font-weight:500; color:#1A1816; transition:all 0.12s ease;
}
.file-chip:hover {border-color:#C4B5FD;}
.file-chip-size {color:#A39E98; font-size:0.72rem;}

/* -- Chat badge -- */
.chat-badge {
    font-size:0.78rem; color:#9C9690; font-weight:500;
    display:inline-flex; align-items:center; gap:6px;
}
.chat-badge-dot {
    width:7px; height:7px; background:#7c3aed;
    border-radius:50%; display:inline-block;
}

/* -- Chat messages -- */
[data-testid="stChatMessage"] {
    background:transparent !important;
    border:none !important;
    padding:12px 0 !important;
    border-radius:0 !important;
    margin-bottom:2px !important;
}

/* -- Source cards -- */
.src-card {
    background:#fff; border:1px solid #E8E4DF;
    border-radius:10px; padding:12px 15px; margin:5px 0;
    transition:all 0.15s ease;
}
.src-card:hover {border-color:#C4B5FD; box-shadow:0 2px 12px rgba(124,58,237,0.06);}
.src-name {font-weight:600; color:#1A1816; font-size:0.84rem; margin-bottom:5px;}
.src-tags {display:flex; gap:5px; margin-bottom:6px;}
.src-tag {
    background:#F5F3FF; color:#7c3aed; font-size:0.68rem;
    font-weight:600; padding:2px 8px; border-radius:20px;
    border:1px solid #DDD6FE;
}
.src-text {
    color:#6B6560; font-size:0.8rem; line-height:1.55;
    border-top:1px solid #F0EDE8; padding-top:7px;
}

/* -- Buttons -- */
.stButton > button {
    border-radius:10px !important; font-weight:500 !important;
    font-size:0.85rem !important; padding:0.48rem 1rem !important;
    border:1px solid #E8E4DF !important; background:#fff !important;
    color:#1A1816 !important; transition:all 0.15s ease !important;
    box-shadow:none !important;
}
.stButton > button:hover {
    background:#F0EDE8 !important; border-color:#D4CFC8 !important;
    transform:translateY(-1px) !important;
    box-shadow:0 2px 8px rgba(0,0,0,0.06) !important;
}
[data-testid="baseButton-primary"],
.stButton > button[kind="primary"] {
    background:#1A1816 !important; color:#F7F5F2 !important;
    border-color:#1A1816 !important;
    box-shadow:0 1px 3px rgba(0,0,0,0.12) !important;
}
[data-testid="baseButton-primary"]:hover,
.stButton > button[kind="primary"]:hover {
    background:#2D2B28 !important; color:#fff !important;
    box-shadow:0 4px 14px rgba(0,0,0,0.15) !important;
    transform:translateY(-1px) !important;
}

/* -- Text inputs -- */
.stTextInput input,
.stTextInput input[type="text"],
.stTextInput input[type="password"] {
    border-radius:10px !important; border:1px solid #E8E4DF !important;
    background:#fff !important; font-size:0.88rem !important;
    color:#1A1816 !important; padding:0.55rem 0.85rem !important;
    transition:all 0.15s ease !important;
}
.stTextInput input:focus {
    border-color:#7c3aed !important;
    box-shadow:0 0 0 2px rgba(124,58,237,0.08) !important;
    outline:none !important;
}

/* -- Chat input -- */
[data-testid="stChatInput"],
[data-testid="stChatInput"] textarea {
    border-radius:24px !important; border:1px solid #E8E4DF !important;
    background:#fff !important;
    box-shadow:0 1px 8px rgba(0,0,0,0.04) !important;
    font-size:0.9rem !important; color:#1A1816 !important;
    transition:all 0.15s ease !important;
}
[data-testid="stChatInput"]:focus-within {
    border-color:#7c3aed !important;
    box-shadow:0 0 0 2px rgba(124,58,237,0.08), 0 1px 8px rgba(0,0,0,0.04) !important;
}

/* -- Labels -- */
label,
[data-testid="stWidgetLabel"],
[data-testid="stWidgetLabel"] p,
.stTextInput label p,
.stSelectbox label p,
.stSlider label p,
.stFileUploader label p {
    color:#44403C !important; font-weight:500 !important;
    font-size:0.84rem !important;
}

/* -- Expander -- */
details > summary {
    border-radius:10px !important; font-weight:500 !important;
    font-size:0.85rem !important; color:#6B6560 !important;
    background:transparent !important; padding:10px 14px !important;
    border:1px solid #E8E4DF !important; transition:all 0.15s ease !important;
    list-style:none !important;
}
details > summary:hover {color:#1A1816 !important; background:#F0EDE8 !important;}
details[open] > summary {color:#1A1816 !important; background:#F0EDE8 !important;}

/* -- Upload zone -- */
[data-testid="stFileUploader"] section > div {
    border-radius:14px !important; border:2px dashed #D4CFC8 !important;
    background:#FDFCFB !important; transition:all 0.15s ease !important;
}
[data-testid="stFileUploader"] section > div:hover {
    border-color:#7c3aed !important; background:#FAF8FF !important;
}

/* -- Progress bar -- */
.stProgress > div > div > div > div {
    background:linear-gradient(90deg,#7c3aed,#a78bfa) !important;
    border-radius:99px !important;
}
.stProgress > div > div {
    background:#EBE8E3 !important; border-radius:99px !important; height:5px !important;
}

/* -- Selectbox -- */
.stSelectbox [data-baseweb="select"] > div {
    border-radius:10px !important; border:1px solid #E8E4DF !important;
    background:#fff !important;
}

/* -- Slider -- */
[data-testid="stSlider"] [role="slider"] {
    background:#7c3aed !important; border-color:#7c3aed !important;
}
[data-testid="stSlider"] [data-baseweb="slider"] div[role="progressbar"] > div {
    background:#7c3aed !important;
}

/* -- Toggle -- */
[data-testid="stToggle"] span {color:#44403C !important; font-size:0.85rem !important;}

/* -- Alerts -- */
.stAlert {border-radius:12px !important;}
[data-testid="stNotification"] {border-radius:12px !important;}

/* -- Scrollbar -- */
::-webkit-scrollbar {width:5px; height:5px;}
::-webkit-scrollbar-track {background:transparent;}
::-webkit-scrollbar-thumb {background:#D4CFC8; border-radius:99px;}
::-webkit-scrollbar-thumb:hover {background:#A39E98;}

/* -- Spinner -- */
.stSpinner > div {color:#7c3aed !important;}

/* -- Dividers -- */
hr {border:none !important; border-top:1px solid #EBE8E3 !important; margin:10px 0 !important;}

/* -- Download button -- */
.stDownloadButton > button {border-radius:10px !important; font-weight:500 !important;}

/* -- Caption -- */
.stCaption, .stCaption p {color:#A39E98 !important; font-size:0.78rem !important;}
</style>""", unsafe_allow_html=True)


def init_session():
    defaults = {
        "messages": [],
        "vectorstore": None,
        "qa_chain": None,
        "llm": None,
        "streaming_llm": None,
        "retriever": None,
        "bm25_index": None,
        "all_docs": [],
        "collection_name": "default",
        "ingestion_stats": {},
        "model_name": "llama-3.1-8b-instant",
        "temperature": 0.2,
        "use_hybrid": True,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def _process_documents(uploaded_files):
    from src.ingestion.loader import load_documents_from_files, chunk_documents
    from src.vectorstore.embedder import build_vectorstore, get_retriever
    from src.chains.qa_chain import build_qa_chain, build_streaming_llm, BM25Index

    prog = st.progress(0, text="Loading documents...")
    raw_docs, load_stats = load_documents_from_files(uploaded_files)
    prog.progress(20, text="Documents loaded")
    time.sleep(0.2)

    if not raw_docs:
        st.error("No documents could be loaded. Check your file formats.")
        prog.empty()
        return False

    chunks, chunk_stats = chunk_documents(raw_docs)
    prog.progress(40, text=f"Split into {chunk_stats['unique_chunks']} chunks")
    time.sleep(0.2)

    st.session_state.ingestion_stats = {**load_stats, **chunk_stats}
    st.session_state.all_docs = chunks

    vectorstore = build_vectorstore(chunks, collection_name=st.session_state.collection_name)
    prog.progress(70, text="Embedded and indexed")
    st.session_state.vectorstore = vectorstore

    retriever = get_retriever(vectorstore, k=5, fetch_k=20)
    st.session_state.retriever = retriever

    chain, llm = build_qa_chain(
        retriever,
        model_name=st.session_state.model_name,
        temperature=st.session_state.temperature,
    )
    st.session_state.qa_chain = chain
    st.session_state.llm = llm

    # Build streaming LLM for token-by-token output
    st.session_state.streaming_llm = build_streaming_llm(
        model_name=st.session_state.model_name,
        temperature=st.session_state.temperature,
    )

    # Pre-build BM25 index (cached, not rebuilt per query)
    prog.progress(90, text="Building search index...")
    st.session_state.bm25_index = BM25Index(chunks)

    prog.progress(100, text="Ready!")
    time.sleep(0.3)
    prog.empty()

    if load_stats.get("errors"):
        for err in load_stats["errors"]:
            st.warning(err)

    return True


def _clear_database():
    from src.vectorstore.embedder import delete_collection
    try:
        delete_collection(st.session_state.collection_name)
    except Exception:
        pass
    for key in ["vectorstore", "qa_chain", "llm", "streaming_llm", "retriever", "bm25_index"]:
        st.session_state[key] = None
    st.session_state.all_docs = []
    st.session_state.messages = []
    st.session_state.ingestion_stats = {}
    st.rerun()


def _render_topbar():
    model = st.session_state.get("model_name", "llama-3.1-8b-instant")
    st.markdown(f"""<div class="topbar">
  <div class="topbar-left">
    <div class="topbar-logo">D</div>
    <div class="topbar-title">DocMind</div>
  </div>
  <div class="topbar-right">
    <span class="topbar-model">{model}</span>
  </div>
</div>""", unsafe_allow_html=True)


def _render_welcome():
    hour = time.localtime().tm_hour
    if hour < 12:
        greeting = "Good morning"
    elif hour < 17:
        greeting = "Good afternoon"
    else:
        greeting = "Good evening"

    st.markdown(f"""<div class="welcome-wrap">
  <div class="welcome-greeting">{greeting}</div>
  <div class="welcome-sub">Upload your documents and ask me anything. I'll give you precise, cited answers grounded in your files.</div>
</div>""", unsafe_allow_html=True)

    # Suggestion chips
    st.markdown("""<div class="qa-row">
  <div class="qa-chip"><span class="qa-chip-icon">&#128196;</span>Summarize<br><span class="qa-chip-text">Get a quick overview of your docs</span></div>
  <div class="qa-chip"><span class="qa-chip-icon">&#128269;</span>Deep dive<br><span class="qa-chip-text">Ask detailed technical questions</span></div>
  <div class="qa-chip"><span class="qa-chip-icon">&#128202;</span>Compare<br><span class="qa-chip-text">Find differences across files</span></div>
</div>""", unsafe_allow_html=True)

    st.markdown("")

    # Upload zone
    uploaded_files = st.file_uploader(
        "Upload documents",
        type=["pdf", "docx", "doc", "txt", "md"],
        accept_multiple_files=True,
        label_visibility="collapsed",
    )

    if uploaded_files:
        try:
            validate_file_count(len(uploaded_files))
        except ValueError as e:
            st.error(str(e))
            return

        chips_html = ""
        for uf in uploaded_files:
            try:
                safe_name = sanitize_filename(uf.name)
                validate_file_extension(safe_name)
                content = uf.read()
                uf.seek(0)
                validate_file_size(content)
                size_kb = len(content) / 1024
                chips_html += f'<div class="file-chip">{escape_html(safe_name)} <span class="file-chip-size">{size_kb:.0f} KB</span></div>'
            except ValueError as e:
                chips_html += f'<div class="file-chip" style="border-color:#ef4444;">{escape_html(uf.name)} <span class="file-chip-size" style="color:#ef4444;">{escape_html(str(e))}</span></div>'
        st.markdown(chips_html, unsafe_allow_html=True)
        st.markdown("")

        if st.button("Process Documents", type="primary", use_container_width=True):
            if not os.getenv("GROQ_API_KEY"):
                st.error("Add your GROQ_API_KEY to the .env file or enter it in Settings below.")
                return
            if _process_documents(uploaded_files):
                st.rerun()

    # Settings accordion
    with st.expander("Settings"):
        groq_key = st.text_input(
            "Groq API Key",
            value=os.getenv("GROQ_API_KEY", ""),
            type="password",
            help="Get a free key at console.groq.com",
        )
        if groq_key:
            os.environ["GROQ_API_KEY"] = groq_key

        c1, c2 = st.columns(2)
        with c1:
            model = st.selectbox(
                "Model",
                ["llama-3.1-8b-instant", "llama-3.3-70b-versatile", "mixtral-8x7b-32768"],
            )
            st.session_state.model_name = model
        with c2:
            temp = st.slider("Temperature", 0.0, 1.0, 0.2, 0.05)
            st.session_state.temperature = temp

        col_name = st.text_input("Collection name", value=st.session_state.collection_name)
        try:
            from src.security import sanitize_collection_name
            col_name = sanitize_collection_name(col_name)
            st.session_state.collection_name = col_name
        except ValueError as e:
            st.warning(f"Invalid collection name: {e}")
        st.session_state.use_hybrid = st.toggle("Hybrid retrieval (BM25 + Dense)", value=True)


def _render_chat():
    # Toolbar
    stats = st.session_state.ingestion_stats
    c1, c2, c3, c4 = st.columns([5, 1, 1, 1])
    with c1:
        if stats:
            st.markdown(
                f'<div class="chat-badge">'
                f'<span class="chat-badge-dot"></span>'
                f'{stats.get("unique_chunks", 0)} chunks &middot; {stats.get("files_loaded", 0)} files'
                f'</div>',
                unsafe_allow_html=True,
            )
    with c2:
        if st.button("New", use_container_width=True):
            st.session_state.messages = []
            if st.session_state.qa_chain:
                st.session_state.qa_chain.memory.clear()
            st.rerun()
    with c3:
        if st.session_state.messages:
            chat_md = json.dumps(st.session_state.messages, indent=2, ensure_ascii=False)
            st.download_button(
                "Export",
                data=chat_md,
                file_name="chat.json",
                mime="application/json",
                use_container_width=True,
            )
    with c4:
        if st.button("Reset", use_container_width=True):
            _clear_database()

    # Messages
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("sources"):
                with st.expander(f"{len(msg['sources'])} sources"):
                    for src in msg["sources"]:
                        st.markdown(
                            f'<div class="src-card">'
                            f'<div class="src-name">{escape_html(src["filename"])}</div>'
                            f'<div class="src-tags">'
                            f'<span class="src-tag">p.{escape_html(str(src["page"]))}</span>'
                            f'<span class="src-tag">#{escape_html(str(src["chunk_index"]))}</span>'
                            f'</div>'
                            f'<div class="src-text">{escape_html(src["preview"])}</div>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )

    # Chat input
    if prompt := st.chat_input("Message DocMind..."):
        st.session_state.messages.append({
            "role": "user",
            "content": prompt,
            "original_query": prompt,
        })

        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            from src.chains.qa_chain import run_streaming_query

            result = run_streaming_query(
                llm=st.session_state.streaming_llm,
                retriever=st.session_state.retriever,
                query=prompt,
                chat_history=st.session_state.messages[:-1],
                all_docs=st.session_state.all_docs,
                use_hybrid=st.session_state.get("use_hybrid", True),
                bm25_index=st.session_state.bm25_index,
            )

            # Stream the answer token by token
            full_answer = st.write_stream(result["stream"])

            if result["sources"]:
                with st.expander(f"{len(result['sources'])} sources"):
                    for src in result["sources"]:
                        st.markdown(
                            f'<div class="src-card">'
                            f'<div class="src-name">{escape_html(src["filename"])}</div>'
                            f'<div class="src-tags">'
                            f'<span class="src-tag">p.{escape_html(str(src["page"]))}</span>'
                            f'<span class="src-tag">#{escape_html(str(src["chunk_index"]))}</span>'
                            f'</div>'
                            f'<div class="src-text">{escape_html(src["preview"])}</div>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )

        st.session_state.messages.append({
            "role": "assistant",
            "content": full_answer,
            "sources": result["sources"],
            "rewritten_query": result["rewritten_query"],
            "original_query": prompt,
        })


def main():
    init_session()
    _render_topbar()
    if not st.session_state.vectorstore:
        _render_welcome()
    else:
        _render_chat()


if __name__ == "__main__":
    main()
