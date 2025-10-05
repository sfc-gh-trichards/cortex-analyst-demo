"""
Quickstart: Minimal example to get Cortex Analyst running in 5 minutes.

Prerequisites:
1. Snowflake account with Cortex enabled
2. A semantic view or YAML model created
3. Connection to Snowflake configured

Run this file directly:
    streamlit run quickstart.py
"""

from __future__ import annotations

import streamlit as st

from demo_utils import show_cortex_chat

# ============================================================================
# CONFIGURATION - Update these with your information
# ============================================================================

# Option 1: If you have a semantic view
SEMANTIC_MODELS = {
    "My Data": "YOUR_DATABASE.YOUR_SCHEMA.YOUR_SEMANTIC_VIEW",
}

# Option 2: If you have a YAML file on a stage
# SEMANTIC_MODELS = {
#     "My Data": "YOUR_DATABASE.YOUR_SCHEMA.YOUR_STAGE/your_model.yaml",
# }

# Option 3: Multiple models
# SEMANTIC_MODELS = {
#     "Sales": "my_db.my_schema.sales_view",
#     "Customers": "my_db.my_schema.customers_view",
#     "Products": "my_db.my_schema.stage/products.yaml",
# }

# ============================================================================
# APP CODE - No changes needed below this line!
# ============================================================================

st.set_page_config(page_title="Cortex Analyst", page_icon="✨", layout="wide")

# Show the chat interface
show_cortex_chat(
    semantic_models=SEMANTIC_MODELS,
    initial_message="👋 Hi! I'm Cortex Analyst. Ask me anything about your data!",
    include_charts=True,
    include_followups=True,
    include_data_summaries=True,
)

# That's it! The app is ready to use.
# Try asking questions like:
# - "What were total sales last month?"
# - "Show me the top 10 customers by revenue"
# - "What's the trend for Q4?"

