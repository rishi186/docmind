import json
import os
import sys
import streamlit as st
import plotly.graph_objects as go
from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

st.set_page_config(
    page_title="Evaluation",
    page_icon="D",
    layout="centered",
    initial_sidebar_state="collapsed",
)

from shared_styles import inject_page_css, page_header
from src.security import escape_html, validate_test_questions_path

inject_page_css()
page_header(
    icon_bg="#F59E0B,#D97706",
    icon_char="E",
    title="RAGAS Evaluation",
    description="Measure retrieval and generation quality using the RAGAS framework.",
)

tab1, tab2 = st.tabs(["Run Evaluation", "Past Reports"])

with tab1:
    if not st.session_state.get("qa_chain"):
        st.markdown("")
        st.warning("No QA chain loaded. Process documents on the main page first.")
        st.stop()

    test_path = st.text_input(
        "Test questions JSON path",
        value="data/test_questions.json",
    )

    try:
        validate_test_questions_path(test_path)
    except ValueError as e:
        st.error(f"Invalid path: {e}")
        st.stop()

    st.info(
        "The test file should be a JSON array with objects: "
        '`{"question": "...", "ground_truth": "..."}`. '
        "Ground truth can be empty."
    )

    if st.button("Run RAGAS Evaluation", type="primary", use_container_width=True):
        from src.evaluation.ragas_eval import run_ragas_evaluation

        with st.spinner("Running RAGAS evaluation (this may take several minutes)..."):
            scores = run_ragas_evaluation(
                chain=st.session_state.qa_chain,
                llm=st.session_state.llm,
                test_questions_path=test_path,
            )

        if "error" in scores:
            st.error(f"Evaluation failed: {scores['error']}")
        else:
            st.success(f"Evaluation complete on {scores['num_questions']} questions!")
            st.session_state["last_eval"] = scores

            st.markdown(f"""<div class="metric-grid">
  <div class="mc"><div class="mc-val">{scores['faithfulness']:.0%}</div><div class="mc-label">Faithfulness</div></div>
  <div class="mc"><div class="mc-val">{scores['answer_relevancy']:.0%}</div><div class="mc-label">Answer Relevancy</div></div>
  <div class="mc"><div class="mc-val">{scores['context_recall']:.0%}</div><div class="mc-label">Context Recall</div></div>
  <div class="mc"><div class="mc-val">{scores['context_precision']:.0%}</div><div class="mc-label">Context Precision</div></div>
</div>""", unsafe_allow_html=True)

            fig = go.Figure(go.Bar(
                x=["Faithfulness", "Answer Relevancy", "Context Recall", "Context Precision"],
                y=[
                    scores["faithfulness"],
                    scores["answer_relevancy"],
                    scores["context_recall"],
                    scores["context_precision"],
                ],
                marker_color=["#7c3aed", "#6366F1", "#D97706", "#E11D48"],
                text=[
                    f"{v:.1%}" for v in [
                        scores["faithfulness"],
                        scores["answer_relevancy"],
                        scores["context_recall"],
                        scores["context_precision"],
                    ]
                ],
                textposition="outside",
            ))
            fig.update_layout(
                yaxis=dict(range=[0, 1.1], tickformat=".0%"),
                plot_bgcolor="#FAF9F6",
                paper_bgcolor="#FAF9F6",
                height=380,
                margin=dict(t=20, b=40, l=40, r=20),
                font=dict(family="system-ui, sans-serif"),
            )
            st.plotly_chart(fig, use_container_width=True)

with tab2:
    report_dir = "evaluation_results"
    if not os.path.exists(report_dir) or not os.listdir(report_dir):
        st.info("No evaluation reports yet. Run an evaluation first.")
    else:
        reports = sorted(os.listdir(report_dir), reverse=True)
        selected = st.selectbox("Select a report", reports)

        if selected:
            safe_selected = os.path.basename(selected)
            report_path = os.path.join(report_dir, safe_selected)
            if not os.path.exists(report_path):
                st.error("Report not found")
                st.stop()
            with open(report_path) as f:
                data = json.load(f)
            st.json(data)
