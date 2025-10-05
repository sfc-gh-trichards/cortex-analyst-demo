"""
BI Tile utilities with integrated Cortex Analyst chat.

This module provides a simplified BITile implementation that:
- Displays data with charts
- Integrates Cortex Analyst for follow-up questions
- Follows the pattern from bi_utils.py but simplified
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from typing import Literal

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from connection import get_dataframe


@dataclass
class SimpleTile:
    """
    A simplified BI Tile with Cortex Analyst integration.

    Example:
        ```python
        tile = SimpleTile(
            name="Monthly Revenue",
            description="Total revenue by month",
            query="SELECT month, SUM(revenue) as total_revenue FROM sales GROUP BY month",
            x="month",
            y="total_revenue",
            chart_type="line",
            enable_chat=True,
            semantic_model="db.schema.sales_view",
        )
        tile.show()
        ```
    """

    name: str
    description: str
    query: str
    x: str | None = None
    y: str | list[str] | None = None
    chart_type: Literal["line", "bar", "area", "scatter", None] = "line"
    enable_chat: bool = False
    semantic_model: str | None = None
    hide_index: bool = True

    def get_data(self) -> pd.DataFrame:
        """Execute the query and return data."""
        return get_dataframe(self.query)

    def visualize(self, df: pd.DataFrame):
        """Create a visualization based on chart_type."""
        if self.chart_type is None or self.x is None or self.y is None:
            return

        # Convert y to list if it's a string
        y_cols = [self.y] if isinstance(self.y, str) else self.y

        # Create chart based on type
        if self.chart_type == "line":
            fig = px.line(df, x=self.x, y=y_cols)
        elif self.chart_type == "bar":
            fig = px.bar(df, x=self.x, y=y_cols)
        elif self.chart_type == "area":
            fig = px.area(df, x=self.x, y=y_cols)
        elif self.chart_type == "scatter":
            fig = px.scatter(df, x=self.x, y=y_cols)
        else:
            return

        # Update layout for better appearance
        fig.update_layout(
            margin=dict(l=0, r=0, t=0, b=0),
            hovermode="x unified",
            showlegend=len(y_cols) > 1,
        )

        st.plotly_chart(fig, use_container_width=True)

    def show(self):
        """Display the tile with data, chart, SQL, and optional chat."""
        with st.container(border=True):
            # Title
            st.subheader(self.name, anchor=None)

            # Get data
            try:
                df = self.get_data()
            except Exception as e:
                st.error(f"Error loading data: {e}")
                return

            # Create tabs based on whether chat is enabled
            if self.enable_chat and self.semantic_model:
                tabs = st.tabs(["Chart", "Data", "SQL", "💬 Chat"])
                chart_tab, data_tab, sql_tab, chat_tab = tabs
            else:
                tabs = st.tabs(["Chart", "Data", "SQL"])
                chart_tab, data_tab, sql_tab = tabs
                chat_tab = None

            # Chart tab
            with chart_tab:
                if self.chart_type:
                    self.visualize(df)
                else:
                    st.info("No chart configured for this tile")

            # Data tab
            with data_tab:
                st.caption(self.description)
                st.dataframe(df, use_container_width=True, hide_index=self.hide_index)

            # SQL tab
            with sql_tab:
                st.code(self.query, language="sql")

            # Chat tab (if enabled)
            if chat_tab and self.semantic_model:
                with chat_tab:
                    _render_tile_chat(self.name, self.description, self.query, self.semantic_model)


@st.fragment
def _render_tile_chat(
    tile_name: str, tile_description: str, sql_query: str, semantic_model: str
):
    """
    Render a chat interface for asking questions about the tile using Cortex Analyst.

    This follows the pattern from formatting.py but uses Cortex Analyst instead of agents.
    """
    st.caption("Ask questions about this metric using natural language")

    # Create unique key for this tile's chat
    chat_key = f"tile_chat_{tile_name.lower().replace(' ', '_')}"

    # Initialize chat history
    if f"{chat_key}_messages" not in st.session_state:
        st.session_state[f"{chat_key}_messages"] = []

    # Display chat history
    for message in st.session_state[f"{chat_key}_messages"]:
        with st.chat_message(message["role"]):
            if message["role"] == "assistant" and message.get("sql"):
                # Show SQL in expandable section
                with st.expander("View generated SQL"):
                    st.code(message["sql"], language="sql")
                st.markdown(message["content"])
            else:
                st.markdown(message["content"])

    # Chat input
    if user_question := st.chat_input(
        "Ask a question about this metric...", key=f"{chat_key}_input"
    ):
        # Add user message
        st.session_state[f"{chat_key}_messages"].append({"role": "user", "content": user_question})

        # Display user message
        with st.chat_message("user"):
            st.markdown(user_question)

        # Get Cortex Analyst response
        with st.chat_message("assistant"):
            with st.spinner("Getting response from Cortex Analyst..."):
                try:
                    from demo_utils import send_analyst_request

                    # Build context message
                    context_message = _create_tile_context(
                        tile_name, tile_description, sql_query, user_question
                    )

                    # Build conversation for Cortex Analyst
                    messages = [
                        {"role": "user", "content": [{"type": "text", "text": context_message}]}
                    ]

                    # Call Cortex Analyst
                    response, error_msg = send_analyst_request(messages, semantic_model)

                    if error_msg:
                        st.error(error_msg)
                        st.session_state[f"{chat_key}_messages"].append(
                            {"role": "assistant", "content": error_msg}
                        )
                    else:
                        # Extract SQL and text from response
                        content = response["message"]["content"]
                        response_text = []
                        response_sql = None

                        for item in content:
                            if item["type"] == "text":
                                response_text.append(item["text"])
                            elif item["type"] == "sql":
                                response_sql = item["statement"]

                        # Display response
                        if response_sql:
                            with st.expander("View generated SQL"):
                                st.code(response_sql, language="sql")

                            # Execute the SQL and show results
                            try:
                                from connection import get_dataframe

                                result_df = get_dataframe(response_sql)
                                st.dataframe(result_df, use_container_width=True, hide_index=True)
                            except Exception as e:
                                st.error(f"Error executing query: {e}")

                        # Show text response
                        full_response = "\n".join(response_text)
                        st.markdown(full_response)

                        # Save to chat history
                        st.session_state[f"{chat_key}_messages"].append(
                            {
                                "role": "assistant",
                                "content": full_response,
                                "sql": response_sql,
                            }
                        )

                except Exception as e:
                    error_message = f"Sorry, I encountered an error: {str(e)}"
                    st.error(error_message)
                    st.session_state[f"{chat_key}_messages"].append(
                        {"role": "assistant", "content": error_message}
                    )


def _create_tile_context(
    tile_name: str, tile_description: str, sql_query: str, user_question: str
) -> str:
    """Create context for Cortex Analyst about the tile."""
    context = f"""I'm looking at a metric called "{tile_name}" in a dashboard.

Metric Information:
- Name: {tile_name}
- Description: {tile_description}
- SQL Query: {sql_query}

My question: {user_question}

Please help me understand this metric or answer my question about it."""

    return context


@contextmanager
def tile_context(
    df: pd.DataFrame,
    description: str,
    sql: str | None = None,
    skip_chart: bool = False,
    hide_index: bool = False,
    enable_chat: bool = False,
    metric_name: str | None = None,
    semantic_model: str | None = None,
):
    """
    Context manager for rendering a tile with tabs.

    This is similar to tile_ctx from formatting.py but simplified.

    Usage:
        ```python
        with tile_context(
            df=data,
            description="Sales by month",
            sql=query,
            enable_chat=True,
            metric_name="Monthly Sales",
            semantic_model="db.schema.sales_view"
        ):
            st.line_chart(data, x="month", y="sales")
        ```
    """
    # Create tabs based on whether chat is enabled
    if enable_chat and semantic_model and metric_name:
        tabs = st.tabs(["Chart", "Data", "SQL", "💬 Chat"])
        chart_tab, data_tab, sql_tab, chat_tab = tabs
    else:
        tabs = st.tabs(["Chart", "Data", "SQL"])
        chart_tab, data_tab, sql_tab = tabs
        chat_tab = None

    # Chart tab
    with chart_tab:
        if not skip_chart:
            yield  # This is where the chart rendering happens

    # Data tab
    with data_tab:
        st.caption(description)
        st.dataframe(df, use_container_width=True, hide_index=hide_index)

    # SQL tab
    if sql_tab and sql:
        with sql_tab:
            st.code(sql, language="sql")

    # Chat tab
    if chat_tab and semantic_model and metric_name:
        with chat_tab:
            _render_tile_chat(metric_name, description, sql or "", semantic_model)

