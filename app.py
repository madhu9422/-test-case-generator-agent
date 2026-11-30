"""Streamlit user interface. Run: streamlit run app.py"""
import pandas as pd
import streamlit as st

import database as db
from agent import AgentError, ollama_llm, run_agent
from export_utils import to_csv
from test_case_generator import CATEGORIES, FIELDS, PRIORITIES, validate_cases

st.set_page_config(page_title="AI Test Case Generator", page_icon="🧪", layout="wide")
state = st.session_state
for key, value in {"rows": None, "req_id": None, "source": "", "analysis": None,
                   "version": 0, "requirement": ""}.items():
    state.setdefault(key, value)


def show(rows, req_id, source, analysis=None):
    state.rows, state.req_id, state.source, state.analysis = rows, req_id, source, analysis
    state.version += 1  # resets the table editor


def open_record(req_id, text):
    state.requirement = text
    show(db.load(req_id), req_id, text)


def delete_record(req_id):
    db.delete(req_id)
    if state.req_id == req_id:
        show(None, None, "")


with st.sidebar:
    model = st.text_input("Ollama model", "qwen2.5-coder:7b")
    st.header("History")
    records = db.history()
    if not records:
        st.caption("Saved test cases appear here.")
    for req_id, text, created in records:
        with st.expander(f"#{req_id} {text[:40]}"):
            st.caption(created)
            st.text(text)
            st.button("Open", key=f"o{req_id}", on_click=open_record, args=(req_id, text))
            st.button("Delete record", key=f"d{req_id}", on_click=delete_record, args=(req_id,))

st.title("AI Test Case Generator Agent")
st.write("Turn a plain-English requirement into test cases you can review, edit and export.")

requirement = st.text_area("Software requirement", key="requirement", height=130, max_chars=4000,
                           placeholder="A user should be able to register using name, email, and password.")

if st.button("Generate test cases", type="primary"):
    try:
        with st.status("Working with the local model") as status:
            result = run_agent(requirement, ollama_llm(model),
                               lambda message: status.update(label=message))
            status.update(label="Finished", state="complete")
        if result["action"] == "clarify":
            show(None, None, "")
            st.info("Please clarify your requirement: " + result["message"])
        else:
            show(result["cases"], None, requirement.strip(), result["analysis"])
            if result["warnings"]:
                st.warning("Some model rows were skipped. " + " ".join(result["warnings"]))
    except AgentError as error:
        st.error(str(error))
    except ImportError:
        st.error("Missing packages. Run: pip install -r requirements.txt")

if state.rows is not None:
    if state.analysis:
        a = state.analysis
        with st.expander("Requirement analysis", expanded=True):
            st.text(f"Feature: {a.get('feature', '')}\nPurpose: {a.get('purpose', '')}\n"
                    f"Scenario types: {', '.join(a['categories'])}")
            for label in ("conditions", "assumptions"):
                if a[label]:
                    st.text(label.capitalize() + ":\n" + "\n".join("- " + x for x in a[label]))

    st.subheader("Test cases")
    st.text("Requirement: " + state.source)
    st.caption("Double-click a cell to edit. To delete, select rows and press the bin icon. "
               "Review every case before using it.")
    edited = st.data_editor(
        pd.DataFrame(state.rows, columns=["id"] + FIELDS),
        key=f"editor{state.version}", num_rows="dynamic", hide_index=True,
        use_container_width=True,
        column_config={
            "id": st.column_config.TextColumn("ID", disabled=True),
            "category": st.column_config.SelectboxColumn("category", options=CATEGORIES),
            "priority": st.column_config.SelectboxColumn("priority", options=PRIORITIES),
        })

    cases, problems = validate_cases(edited.to_dict("records"))
    if problems:
        st.error("Fix these rows before saving or exporting. " + " ".join(problems))
    left, right = st.columns(2)
    if left.button("Save", disabled=bool(problems) or not cases):
        state.req_id = db.save(state.source, cases, state.req_id)
        state.rows = cases
        state.version += 1
        st.toast("Saved")
        st.rerun()
    right.download_button("Download CSV", to_csv(pd.DataFrame(cases, columns=["id"] + FIELDS)),
                          "test_cases.csv", "text/csv", disabled=bool(problems) or not cases)
