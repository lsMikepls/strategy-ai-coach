import streamlit as st
import os
import sys
import glob
import json
from datetime import datetime

sys.path.append(os.path.dirname(__file__))

from engine import analyze_strategy_text
from ingestion import extract_text_from_pdf
from storage import save_analysis, rename_plan
from display import show_plan

# --- Page Config ---
st.set_page_config(page_title="Horizon Strategy Coach", page_icon="🎯", layout="wide")
st.title("🎯 Horizon AI Strategy Coach")

# --- Sidebar ---
with st.sidebar:
    st.header("Project Controls")
    uploaded_pdf = st.file_uploader("Upload a Strategic Plan (PDF)", type="pdf")
    if uploaded_pdf:
        st.success(f"PDF ready: {uploaded_pdf.name}")

    st.divider()

    st.subheader("📁 Saved Plans")
    saved_files = sorted(glob.glob("data/processed/*.json"), key=os.path.getmtime, reverse=True)

    if saved_files:
        file_names = [os.path.basename(f) for f in saved_files]

        # Use plan_name stored inside each JSON as the display label
        display_labels = []
        for f in saved_files:
            try:
                with open(f) as fh:
                    d = json.load(fh)
                display_labels.append(d.get("plan_name") or os.path.basename(f))
            except Exception:
                display_labels.append(os.path.basename(f))

        selected_label = st.selectbox("Reload a previous plan:", display_labels)
        selected_filename = file_names[display_labels.index(selected_label)]

        if st.button("Load Selected Plan"):
            with open(os.path.join("data/processed", selected_filename)) as f:
                st.session_state["analysis_dict"] = json.load(f)
            st.session_state["loaded_filename"] = selected_filename
            st.rerun()

        st.divider()

        st.subheader("✏️ Rename a Plan")
        rename_label = st.selectbox("Plan to rename:", display_labels, key="rename_select")
        rename_filename = file_names[display_labels.index(rename_label)]
        new_name_input = st.text_input("New name:", key="rename_input")

        if st.button("Rename"):
            if new_name_input.strip():
                try:
                    new_filename = rename_plan(rename_filename, new_name_input)
                    if st.session_state.get("loaded_filename") == rename_filename:
                        st.session_state["loaded_filename"] = new_filename
                        st.session_state["analysis_dict"]["plan_name"] = new_name_input.strip()
                    st.success(f"Renamed to: {new_filename}")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
            else:
                st.warning("Please enter a new name.")

# --- Input ---
st.markdown("Paste your plan below **OR** upload a PDF in the sidebar.")
user_plan = st.text_area("Strategic Plan Text", height=200, placeholder="Our goal is to...")

pdf_default = os.path.splitext(uploaded_pdf.name)[0] if uploaded_pdf else ""
today_default = f"strategy_plan_{datetime.now().strftime('%Y_%m_%d')}"
default_name = pdf_default or (today_default if user_plan.strip() else "")

plan_name_input = st.text_input(
    "Plan name (optional):",
    value=default_name,
    placeholder="e.g. Legal Aid 2026 Strategy",
    help="Used as the filename. Defaults to PDF name or today's date.",
)

if st.button("Analyze Plan"):
    final_text = ""
    if uploaded_pdf:
        with st.spinner("Extracting text from PDF..."):
            final_text = extract_text_from_pdf(uploaded_pdf)
    elif user_plan:
        final_text = user_plan

    if final_text:
        with st.spinner("Structuring strategy — runs in 4 steps, may take ~30 seconds..."):
            analysis_dict = analyze_strategy_text(final_text)
            st.session_state["analysis_dict"] = analysis_dict
            path = save_analysis(analysis_dict, plan_name=plan_name_input.strip())
            st.session_state["loaded_filename"] = os.path.basename(path)
            st.toast(f"Saved as: {os.path.basename(path)}")
    else:
        st.warning("Please upload a PDF or paste text first.")

# --- Display ---
if "analysis_dict" in st.session_state:
    st.divider()
    show_plan(st.session_state["analysis_dict"])
