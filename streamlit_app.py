"""
Simplified Cortex Analyst Demo App

This is a streamlined version of Cortex Analyst that:
- Works without SPCS
- Includes smart chart suggestions
- Shows data summaries
- Provides follow-up question suggestions
- Demonstrates chat integration with tiles
"""

from __future__ import annotations

import streamlit as st

from demo_utils import show_cortex_chat, show_demo_tiles

st.set_page_config(page_title="Cortex Analyst Demo", page_icon="✨", layout="wide")

# Create tabs for different features
tab1, tab2 = st.tabs(["💬 Chat with Data", "📊 Tiles with Chat"])

with tab1:
    st.title("Chat with Your Data ✨")
    st.caption("Ask questions about your data using natural language")

    # Define your semantic models
    # These can be either semantic views or YAML files on stages
    semantic_models = {
        "Sales Data": "YOUR_DATABASE.YOUR_SCHEMA.SALES_SEMANTIC_VIEW",
        "Customer Analytics": "YOUR_DATABASE.YOUR_SCHEMA.CUSTOMER_SEMANTIC_VIEW",
    }

    show_cortex_chat(
        semantic_models=semantic_models,
        initial_message="Hi! I'm Cortex Analyst. Ask me anything about your data.",
        include_charts=True,
        include_followups=True,
        include_data_summaries=True,
    )

with tab2:
    st.title("BI Tiles with Integrated Chat 📊")
    st.caption("Explore metrics and ask follow-up questions directly in the tile")

    show_demo_tiles()

