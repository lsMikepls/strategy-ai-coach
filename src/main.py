# from src.engine import analyze_strategy_text

# sample_plan = """
# Our goal is to become the leading sustainable coffee roaster in Seattle.
# Pillar 1: Sourcing. Deliverable: Signed contracts with 3 fair-trade farms.
# Pillar 2: Distribution. We need to get into 50 local grocery stores by December.
# Pillar 3: Brand. Build a website.
# """

# if __name__ == "__main__":
#     print("--- Starting AI Strategy Analysis ---")
#     result = analyze_strategy_text(sample_plan)
#     print(result)

import streamlit as st
import os
import sys

# Ensure local modules are findable
sys.path.append(os.path.dirname(__file__))

from engine import analyze_strategy_text
from ingestion import extract_text_from_pdf

# 1. Page Configuration
st.set_page_config(page_title="Horizon Strategy Coach", page_icon="🎯")

# 2. UI Header
st.title("🎯 Horizon AI Strategy Coach")

# --- NEW: Sidebar for File Uploads ---
with st.sidebar:
    st.header("Upload Document")
    uploaded_pdf = st.file_uploader("Upload a Strategic Plan (PDF)", type="pdf")
    
    if uploaded_pdf:
        st.success("PDF Uploaded Successfully!")

# 3. Input Section (Now with logic to handle PDF or Text)
st.markdown("Paste your plan below **OR** upload a PDF in the sidebar.")
user_plan = st.text_area("Strategic Plan Text", height=300, placeholder="Our goal is to...")

# 4. Action Button Logic
if st.button("Analyze Plan"):
    final_text = ""

    # Check if we should use the PDF or the Text Area
    if uploaded_pdf:
        with st.spinner("Extracting text from PDF..."):
            final_text = extract_text_from_pdf(uploaded_pdf)
    elif user_plan:
        final_text = user_plan
    
    # Run the analysis if we have text from either source
    if final_text:
        with st.spinner("Analyzing with Horizon DNA..."):
            analysis = analyze_strategy_text(final_text)
            st.divider()
            st.subheader("Coach's Feedback")
            st.markdown(analysis)
    else:
        st.warning("Please upload a PDF or paste text first!")