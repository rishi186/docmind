import streamlit as st

PAGE_CSS = """<style>
/* -- Hide Streamlit chrome -- */
#MainMenu {display:none !important;}
footer {display:none !important;}
header[data-testid="stHeader"] {background:transparent !important; backdrop-filter:none !important;}

/* -- App shell -- */
.stApp {background:#FAF9F6 !important;}
.main .block-container {
    padding:0 2rem 4rem !important;
    max-width:760px !important;
}

/* -- Sidebar -- */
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

/* -- Page header -- */
.page-header {
    padding:24px 0 20px; border-bottom:1px solid #EBE8E3; margin-bottom:24px;
}
.page-header-row {display:flex; align-items:center; gap:10px;}
.page-header-icon {
    width:32px; height:32px; border-radius:9px;
    display:inline-flex; align-items:center; justify-content:center;
    color:#fff; font-size:15px; font-weight:800;
}
.page-header-title {
    font-size:1.15rem; font-weight:700; color:#1A1816; letter-spacing:-0.02em;
}
.page-header-desc {
    font-size:0.88rem; color:#6B6560; margin-top:6px; line-height:1.5;
}

/* -- Metric cards -- */
.metric-grid {display:flex; gap:10px; margin:16px 0 24px;}
.mc {
    flex:1; background:#fff; border:1px solid #E8E4DF;
    border-radius:14px; padding:18px 14px; text-align:center;
    transition:all 0.15s ease;
}
.mc:hover {box-shadow:0 4px 16px rgba(0,0,0,0.04); transform:translateY(-1px);}
.mc-val {font-size:1.5rem; font-weight:700; color:#1A1816; letter-spacing:-0.03em; line-height:1;}
.mc-label {font-size:0.7rem; color:#9C9690; text-transform:uppercase; letter-spacing:0.06em; font-weight:600; margin-top:6px;}

/* -- Chunk card -- */
.chunk-card {
    background:#fff; border:1px solid #E8E4DF;
    border-radius:12px; padding:14px 16px; margin:8px 0;
    transition:all 0.15s ease;
}
.chunk-card:hover {border-color:#C4B5FD; box-shadow:0 2px 12px rgba(124,58,237,0.05);}
.chunk-meta {
    font-size:0.76rem; color:#9C9690; font-weight:500;
    margin-bottom:8px; display:flex; gap:8px; align-items:center;
}
.chunk-tag {
    background:#F5F3FF; color:#7c3aed; font-size:0.68rem;
    font-weight:600; padding:2px 8px; border-radius:20px; border:1px solid #DDD6FE;
}
.chunk-text {
    font-size:0.84rem; color:#44403C; line-height:1.6;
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

/* -- Inputs -- */
.stTextInput input {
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

/* -- Labels -- */
label,
[data-testid="stWidgetLabel"],
[data-testid="stWidgetLabel"] p {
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

/* -- Selectbox -- */
.stSelectbox [data-baseweb="select"] > div {
    border-radius:10px !important; border:1px solid #E8E4DF !important;
    background:#fff !important;
}

/* -- Tabs -- */
.stTabs [data-baseweb="tab-list"] {
    gap:0 !important; border-bottom:1px solid #EBE8E3 !important;
}
.stTabs [data-baseweb="tab"] {
    border-radius:0 !important; border-bottom:2px solid transparent !important;
    color:#9C9690 !important; font-weight:500 !important; font-size:0.88rem !important;
    padding:10px 20px !important; background:transparent !important;
    transition:all 0.12s ease !important;
}
.stTabs [data-baseweb="tab"]:hover {color:#1A1816 !important;}
.stTabs [aria-selected="true"] {
    color:#1A1816 !important; border-bottom-color:#1A1816 !important; font-weight:600 !important;
}
.stTabs [data-baseweb="tab-panel"] {padding-top:20px !important;}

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

/* -- Caption -- */
.stCaption, .stCaption p {color:#A39E98 !important; font-size:0.78rem !important;}

/* -- Metric widget -- */
[data-testid="stMetric"] {
    background:#fff !important; border:1px solid #E8E4DF !important;
    border-radius:14px !important; padding:16px !important;
    box-shadow:none !important;
}
[data-testid="stMetricValue"] {color:#1A1816 !important; font-weight:700 !important;}
[data-testid="stMetricLabel"] {color:#9C9690 !important; font-weight:500 !important;}

/* -- JSON viewer -- */
.stJson {border-radius:10px !important;}
</style>"""


def inject_page_css():
    st.markdown(PAGE_CSS, unsafe_allow_html=True)


def page_header(icon_bg, icon_char, title, description):
    st.markdown(f"""<div class="page-header">
  <div class="page-header-row">
    <div class="page-header-icon" style="background:linear-gradient(135deg,{icon_bg});">{icon_char}</div>
    <div class="page-header-title">{title}</div>
  </div>
  <div class="page-header-desc">{description}</div>
</div>""", unsafe_allow_html=True)
