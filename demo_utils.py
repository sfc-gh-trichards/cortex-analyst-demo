"""
Simplified utility functions for Cortex Analyst demo.

This module provides easy-to-use functions for integrating Cortex Analyst
into your Streamlit apps without requiring SPCS.
"""

from __future__ import annotations

import json
from typing import Any, cast

import pandas as pd
import streamlit as st

from connection import get_dataframe, get_session


@st.cache_data(ttl="1h", show_spinner=False)
def cortex_complete(model: str, prompt: str) -> str:
    """
    Use Snowflake Cortex Complete to get a response from an LLM.
    
    Results are cached for 1 hour to improve performance.
    """
    query = "select snowflake.cortex.complete(?, ?) as response;"
    response = get_dataframe(query, params=(model, prompt))
    return response.iloc[0].astype(str).iloc[0]


@st.cache_data(ttl="6h", show_spinner=False)
def send_analyst_request(
    messages: list[dict], semantic_model_path: str
) -> tuple[dict[str, Any], str | None]:
    """
    Send a request to Cortex Analyst using the REST API.

    Args:
        messages: Conversation history
        semantic_model_path: Path to semantic model (db.schema.view or db.schema.stage/file.yaml)

    Returns:
        Tuple of (response dict, error message if any)
    
    Note:
        Results are cached for 6 hours to improve performance and reduce API calls.
    """
    import requests

    session = get_session()

    # Build request body
    request_body: dict[str, Any] = {"messages": messages}

    # Determine if it's a YAML file or a semantic view
    if semantic_model_path.endswith(".yaml") or semantic_model_path.endswith(".yml"):
        request_body["semantic_model_file"] = f"@{semantic_model_path}"
    else:
        request_body["semantic_view"] = semantic_model_path

    try:
        # Get connection details
        host_name = session.conf.get("host")
        token = session.conf.get("rest").token

        # Call Cortex Analyst REST API
        resp = requests.post(
            url=f"https://{host_name}/api/v2/cortex/analyst/message",
            json=request_body,
            headers={
                "Authorization": f'Snowflake Token="{token}"',
                "Content-Type": "application/json",
            },
        )

        request_id = resp.headers.get("X-Snowflake-Request-Id")

        try:
            out_obj = {**resp.json(), "request_id": request_id}
        except requests.exceptions.JSONDecodeError:
            return {"request_id": request_id}, _build_error_msg_str(
                str(resp.status_code),
                str(request_id),
                None,
                "Could not parse response content.",
            )

        if resp.status_code < 400:
            return out_obj, None
        else:
            error_code = int(out_obj["error_code"]) if out_obj.get("error_code") else None
            return out_obj, _build_error_msg_str(
                str(resp.status_code), str(request_id), error_code, str(resp.text)
            )

    except Exception as e:
        error_msg = f"Error calling Cortex Analyst: {str(e)}"
        return {"request_id": "error", "message": {"content": []}}, error_msg


def _build_error_msg_str(status: str, request_id: str, error_code: int | None, message: str) -> str:
    """Build a readable error message."""
    return f"""
🚨 An Analyst API error has occurred 🚨

* response code: `{status}`
* request-id: `{request_id}`
* error code: `{error_code}`

Message:
```
{message}
```
    """


def determine_if_chart_is_appropriate(df: pd.DataFrame, question: str) -> bool:
    """Determine if a chart visualization is appropriate for the data."""
    model_input = f"""Given the following data sample, determine if it is appropriate to display
    a chart. If it is, respond with "yes". If it is not, respond with "no". Do not include any other
    text.

    Note that if the chart is not appropriate, then the data will just be shown as a table. This is
    probably especially true if there is only a single data point.

    The question is: {question}
    The entire dataset is {df.shape[0]} rows.
    {df.head(5).to_markdown()}
    """
    response = cortex_complete(model="claude-4-sonnet", prompt=model_input)
    return response.lower().strip() == "yes"


def get_vega_lite_chart_spec(
    df: pd.DataFrame, question: str, custom_prompt: str | None = None
) -> dict:
    """Generate a Vega-Lite chart specification using Cortex Complete."""
    data = df.head(5).to_markdown()

    if custom_prompt is None:
        model_input = f"""Provide a vega-lite json spec compatible
        with the following data sample\n\n
        {data}
        and the following question: {question}
        that I can then use to generate a chart in Streamlit using st.vega_lite_chart
        Only use fields that exist as columns in the data sample.
        Respond with a vega-lite spec between ```json and ``` identifiers.
        """
    else:
        model_input = f"""Provide a vega-lite json spec compatible
        with the following data sample\n\n
        {data}
        and the following custom prompt: {custom_prompt}
        and the following question: {question}
        that I can then use to generate a chart in Streamlit using st.vega_lite_chart
        Only use fields that exist as columns in the data sample.
        Respond with a vega-lite spec between ```json and ``` identifiers.
        """

    response = cortex_complete(model="claude-4-sonnet", prompt=model_input)

    vega_lite_spec = json.loads(response.split("```json")[1].split("```")[0])
    vega_lite_spec.pop("width", None)
    vega_lite_spec.pop("height", None)
    vega_lite_spec.pop("title", None)
    vega_lite_spec.pop("data", None)
    return vega_lite_spec


def get_data_summary(question: str, df: pd.DataFrame) -> str:
    """Generate a concise summary of the data using Cortex Complete."""
    df_as_text = df.to_string(index=False)
    prompt = f"""
    Provide a short summary for the data frame below, which was generated
    in response to the user's question: {question}.
    The data frame is the result of executing the SQL query returned by Cortex Analyst.
    Guide the user on how to interpret the results to answer their question
    and highlight any interesting key insights.

    <RESULTS_BEGIN>
    {df_as_text}
    <RESULTS_END>

    * Focus on delivering actionable insights that help the user understand the data
    and make informed decisions.
    * Avoid unnecessary technical jargon and ensure the summary is easy to understand.
    * Provide a concise summary (2-4 sentences) with key insights, without any additional
    text or rewriting the question.
    * Provide only summary, nothing else, even opening sentence like "Here is summary:"
    * Escape any dollar signs ($) with a backslash (\\).
    """

    return cortex_complete(model="claude-4-sonnet", prompt=prompt)


def get_followup_questions(question: str, semantic_model_desc: str, count: int = 3) -> list[str]:
    """Generate follow-up questions using Cortex Complete."""
    prompt = f"""
    You will suggest follow-up questions to the Business User who is interacting with data
    via Cortex Analyst. Here is the description provided by Analyst on the underlying 
    semantic model: {semantic_model_desc}

    The user's goal is to gain insights into underlying data. They have previously asked:
    {question}

    Now generate {count} follow-up questions that encourage the user to explore
    the data in more depth. The tone should be formal and concise. Please provide questions
    that are precise and non-ambiguous.

    Some examples of good follow-up questions might include: "What are the top 3 factors
    contributing to [specific trend]?" or "How does [specific variable] affect [outcome]?"

    Output your answer as a JSON list of strings, like this:
    ["suggestion 1", "suggestion 2", "suggestion 3"]

    Refrain from adding any other text before or after the generated list.
    Here is the answer:
    [
    """

    try:
        response = cortex_complete(model="claude-4-sonnet", prompt=prompt)
        suggestions = json.loads(response)
        return suggestions
    except (json.JSONDecodeError, Exception):
        return []


def format_sql(sql: str) -> str:
    """Format SQL query using sqlparse."""
    import sqlparse

    return sqlparse.format(sql, reindent=True, keyword_case="upper")


def show_cortex_chat(
    semantic_models: dict[str, str],
    initial_message: str | None = "Hey, I'm Cortex Analyst! Ask me anything about your data.",
    include_charts: bool = True,
    include_followups: bool = True,
    include_data_summaries: bool = True,
):
    """
    Display a Cortex Analyst chat interface.

    Args:
        semantic_models: Dict mapping model names to paths (e.g., {"Sales": "db.schema.view"})
        initial_message: Welcome message to display
        include_charts: Whether to show chart suggestions
        include_followups: Whether to show follow-up questions
        include_data_summaries: Whether to show data summaries
    """
    # Initialize session state
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "active_suggestion" not in st.session_state:
        st.session_state.active_suggestion = None

    # Header with controls
    cols = st.columns([3, 1, 1], vertical_alignment="bottom")

    with cols[1]:
        if st.button("Restart", icon=":material/refresh:", use_container_width=True):
            st.session_state.messages = []
            st.session_state.active_suggestion = None
            st.rerun()

    with cols[2]:
        with st.popover("Settings", icon=":material/settings:", use_container_width=True):
            include_charts = st.toggle("Include charts", value=include_charts, key="show_charts")
            include_followups = st.toggle(
                "Include follow-up questions", value=include_followups, key="show_followups"
            )
            include_data_summaries = st.toggle(
                "Include data summaries", value=include_data_summaries, key="show_summaries"
            )

    # Show initial message
    if initial_message:
        with st.chat_message("assistant", avatar=None):
            st.markdown(initial_message)

    # Model selection
    if len(semantic_models) > 1:
        st.radio(
            "Select a semantic model",
            options=list(semantic_models.keys()),
            key="selected_model",
            horizontal=True,
        )
        selected_model_path = semantic_models[st.session_state.selected_model]
    else:
        selected_model_path = list(semantic_models.values())[0]

    # Display conversation history
    for idx, message in enumerate(st.session_state.messages):
        role = message["role"]
        content = message["content"]
        with st.chat_message(role):
            display_message(content, idx, include_charts)

    # Handle user input
    user_input = st.chat_input("What is your question?")
    if user_input:
        process_user_input(
            user_input,
            selected_model_path,
            include_charts,
            include_followups,
            include_data_summaries,
        )
    elif st.session_state.active_suggestion:
        suggestion = st.session_state.active_suggestion
        st.session_state.active_suggestion = None
        process_user_input(
            suggestion,
            selected_model_path,
            include_charts,
            include_followups,
            include_data_summaries,
        )


def display_message(content: list[dict], message_idx: int, include_charts: bool = True):
    """Display a single message's content."""
    for item in content:
        if item["type"] == "text":
            if item["text"].startswith("__"):
                st.divider()
            st.markdown(item["text"])
        elif item["type"] == "suggestions":
            display_suggestion_buttons(item["suggestions"], message_idx)
        elif item["type"] == "sql":
            display_sql_and_results(item["statement"], message_idx, include_charts)


def display_suggestion_buttons(suggestions: list[str], message_idx: int):
    """Display follow-up suggestions as buttons."""
    for idx, suggestion in enumerate(suggestions):
        if st.button(
            suggestion,
            key=f"suggestion_{message_idx}_{idx}",
            use_container_width=True,
        ):
            st.session_state.active_suggestion = suggestion


def display_sql_and_results(sql: str, message_idx: int, include_charts: bool):
    """Display SQL query and its results with optional chart."""
    with st.status("Getting data and generating visualizations...", expanded=True) as status:
        st.markdown("**SQL Query:**")
        st.container(height=150, border=False).code(
            format_sql(sql), language="sql", line_numbers=True
        )

        st.markdown("**Executing query...**")
        try:
            df = get_dataframe(sql)
        except Exception as e:
            st.error(f"Could not execute SQL query. Error: {e}")
            status.update(state="complete", expanded=False)
            return

        if df.empty:
            st.warning("Query returned no data")
            status.update(state="complete", expanded=False)
            return

        # Limit to 100 rows for display
        df = cast(pd.DataFrame, df).head(100)
        st.dataframe(df, use_container_width=True, height=150)

        # Check if chart is appropriate
        vega_lite_spec = None
        question = get_question_from_message_idx(message_idx)

        if include_charts:
            st.markdown("**Determining if chart is appropriate...**")
            if determine_if_chart_is_appropriate(df, question):
                st.markdown("**Generating chart...**")
                vega_lite_spec = get_vega_lite_chart_spec(df, question)

        status.update(state="complete", expanded=False)

    # Display tabs
    if vega_lite_spec:
        chart_tab, data_tab, query_tab = st.tabs(["Chart", "Data", "Query"])
    else:
        data_tab, query_tab = st.tabs(["Data", "Query"])
        chart_tab = None

    with query_tab:
        st.code(format_sql(sql), language="sql")

    with data_tab:
        st.dataframe(df, use_container_width=True, hide_index=True)

    if chart_tab:
        with chart_tab:
            if chart_prompt := st.text_input(
                "Refine chart",
                key=f"chart_prompt_{message_idx}",
                placeholder="Add a custom prompt to refine the chart",
                label_visibility="collapsed",
            ):
                vega_lite_spec = get_vega_lite_chart_spec(df, question, chart_prompt)

            st.vega_lite_chart(data=df, spec=vega_lite_spec, use_container_width=True)


def get_question_from_message_idx(idx: int) -> str:
    """Extract the question text from a message index."""
    if idx < 0 or idx >= len(st.session_state.messages):
        return ""

    # Work backwards to find the most recent user message
    for i in range(idx, -1, -1):
        if st.session_state.messages[i]["role"] == "user":
            content = st.session_state.messages[i]["content"]
            for item in content:
                if item["type"] == "text":
                    return item["text"]
    return ""


def get_semantic_model_description() -> str:
    """Get the semantic model description from the last analyst response."""
    for message in reversed(st.session_state.messages):
        if message["role"] == "analyst":
            for item in message["content"]:
                if item["type"] == "text" and "semantic model" in item["text"].lower():
                    return item["text"]
    return "the data"


def last_message_contains_sql() -> bool:
    """Check if the last message contains SQL."""
    if not st.session_state.messages:
        return False

    last_message = st.session_state.messages[-1]
    for item in last_message["content"]:
        if item["type"] == "sql":
            return True
    return False


def process_user_input(
    prompt: str,
    semantic_model_path: str,
    include_charts: bool,
    include_followups: bool,
    include_summaries: bool,
):
    """Process user input and get response from Cortex Analyst."""
    # Add user message
    user_message = {"role": "user", "content": [{"type": "text", "text": prompt}]}
    st.session_state.messages.append(user_message)

    with st.chat_message("user"):
        st.markdown(prompt)

    # Get analyst response
    with st.chat_message("assistant"):
        with st.spinner("Getting response from Cortex Analyst..."):
            response, error_msg = send_analyst_request(st.session_state.messages, semantic_model_path)

        if error_msg is None:
            analyst_message = {
                "role": "analyst",
                "content": response["message"]["content"],
                "request_id": response["request_id"],
            }
        else:
            analyst_message = {
                "role": "analyst",
                "content": [{"type": "text", "text": error_msg}],
                "request_id": response["request_id"],
            }

        st.session_state.messages.append(analyst_message)
        display_message(analyst_message["content"], len(st.session_state.messages) - 1, include_charts)

        # Add data summary if SQL was generated
        if last_message_contains_sql() and include_summaries:
            with st.spinner("Generating data summary..."):
                sql_idx = next(
                    i
                    for i, item in enumerate(st.session_state.messages[-1]["content"])
                    if item["type"] == "sql"
                )
                try:
                    df = get_dataframe(
                        st.session_state.messages[-1]["content"][sql_idx]["statement"]
                    )
                    question = get_question_from_message_idx(len(st.session_state.messages) - 1)
                    summary = get_data_summary(question, df)
                    summary_text = f"__Results summary:__\n\n{summary}"
                    st.session_state.messages[-1]["content"].append(
                        {"type": "text", "text": summary_text}
                    )
                    st.divider()
                    st.markdown(summary_text)
                except Exception as e:
                    st.warning(f"Could not generate summary: {e}")

        # Add follow-up questions if SQL was generated
        if last_message_contains_sql() and include_followups:
            with st.spinner("Generating follow-up questions..."):
                question = get_question_from_message_idx(len(st.session_state.messages) - 1)
                semantic_desc = get_semantic_model_description()
                suggestions = get_followup_questions(question, semantic_desc)

                if suggestions:
                    st.session_state.messages[-1]["content"].append(
                        {"type": "text", "text": "__Suggested followups:__"}
                    )
                    st.session_state.messages[-1]["content"].append(
                        {"type": "suggestions", "suggestions": suggestions}
                    )
                    st.divider()
                    st.markdown("__Suggested followups:__")
                    display_suggestion_buttons(suggestions, len(st.session_state.messages) - 1)

    st.rerun()


def show_demo_tiles():
    """Show demo tiles with integrated chat functionality."""
    st.info(
        """
        This demonstrates how to integrate Cortex Analyst chat directly into BI tiles.
        Each tile can have a chat interface for follow-up questions!
        """
    )

    # Example tile with chat
    st.markdown("### 📊 Sales Performance")

    # You would normally use a BITile here, but for demo purposes:
    example_data = pd.DataFrame(
        {
            "date": pd.date_range("2024-01-01", periods=10, freq="D"),
            "sales": [100, 120, 115, 130, 125, 140, 135, 150, 145, 160],
        }
    )

    with st.container(border=True):
        tab1, tab2, tab3, tab4 = st.tabs(["Chart", "Data", "SQL", "💬 Chat"])

        with tab1:
            st.line_chart(example_data, x="date", y="sales")

        with tab2:
            st.dataframe(example_data, use_container_width=True, hide_index=True)

        with tab3:
            st.code(
                """
SELECT 
    date,
    SUM(amount) as sales
FROM sales_table
GROUP BY date
ORDER BY date
            """,
                language="sql",
            )

        with tab4:
            st.caption("Ask questions about this metric")

            # Mini chat interface for this specific tile
            tile_chat_key = "sales_tile_chat"
            if tile_chat_key not in st.session_state:
                st.session_state[tile_chat_key] = []

            # Display chat history
            for msg in st.session_state[tile_chat_key]:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

            # Chat input
            if tile_question := st.chat_input("Ask about this metric...", key=tile_chat_key + "_input"):
                # Add user message
                st.session_state[tile_chat_key].append(
                    {"role": "user", "content": tile_question}
                )

                # Get response (you would call Cortex Analyst here)
                # For demo, just echo back
                st.session_state[tile_chat_key].append(
                    {
                        "role": "assistant",
                        "content": f"I would analyze '{tile_question}' using Cortex Analyst...",
                    }
                )
                st.rerun()

    st.markdown("---")
    st.caption(
        """
        **Note:** To use this with real data:
        1. Replace the example data with your actual BITile
        2. Set `enable_chat=True` in your BITile configuration
        3. Provide a semantic_view path to your tile
        """
    )

