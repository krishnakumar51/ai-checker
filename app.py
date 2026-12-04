"""Streamlit interface for the grounded answer checker."""

import json
from pathlib import Path

import streamlit as st

from grounded_checker import check_grounding


EXAMPLES_DIR = Path(__file__).parent / "examples"
EXAMPLES = {
    "Supported policy answer": "supported.json",
    "Unsupported policy answer": "unsupported.json",
    "Mixed policy answer": "mixed.json",
}


def load_example() -> None:
    selected = st.session_state.example_case
    if selected:
        with (EXAMPLES_DIR / EXAMPLES[selected]).open(encoding="utf-8") as example_file:
            example = json.load(example_file)
        st.session_state.reference_text = example["reference"]
        st.session_state.answer_text = example["answer"]


st.set_page_config(page_title="Grounded Answer Checker", page_icon="✓", layout="wide")
st.title("Grounded Answer Checker")
st.write(
    "Compare an AI-generated answer with a reference document and review the evidence "
    "for each claim."
)

st.selectbox(
    "Load an example",
    options=[""] + list(EXAMPLES),
    format_func=lambda value: value or "Choose an example...",
    key="example_case",
    on_change=load_example,
)

reference_column, answer_column = st.columns(2)
with reference_column:
    st.text_area("Reference Document", height=240, key="reference_text")
with answer_column:
    st.text_area("AI-Generated Answer", height=240, key="answer_text")

if st.button("Check Grounding", type="primary"):
    answer = st.session_state.answer_text
    if not answer.strip():
        st.info("Enter an answer to check. The reference can be empty; claims will then be marked unsupported.")
    else:
        results = check_grounding(st.session_state.reference_text, answer)
        counts = {
            verdict: sum(result["verdict"] == verdict for result in results)
            for verdict in ("SUPPORTED", "UNSUPPORTED", "CONTRADICTED")
        }
        st.subheader("Summary")
        count_columns = st.columns(3)
        for column, verdict in zip(count_columns, counts):
            column.metric(verdict.title(), counts[verdict])

        st.subheader("Claim results")
        if not results:
            st.info("No claims were found in the answer.")
        for result in results:
            with st.container(border=True):
                status = {
                    "SUPPORTED": st.success,
                    "UNSUPPORTED": st.warning,
                    "CONTRADICTED": st.error,
                }[result["verdict"]]
                status(result["verdict"])
                st.markdown(f"**Claim:** {result['claim']}")
                st.markdown(f"**Evidence:** {result['evidence'] or 'No reference evidence available.'}")
                st.markdown(f"**Reason:** {result['reason']}")

st.caption(
    "This checker uses deterministic token matching with simple number, unit, and negation checks. "
    "It can miss paraphrases, context, and nuanced language; review its results before relying on them."
)
