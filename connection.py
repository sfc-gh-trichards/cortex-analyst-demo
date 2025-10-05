"""
Snowflake connection utilities for Cortex Analyst demo.

This module provides simple functions to connect to Snowflake and execute queries.
It doesn't depend on any shared modules and can be used standalone.
"""

from __future__ import annotations

import streamlit as st
from snowflake.snowpark import Session
from snowflake.snowpark.context import get_active_session


@st.cache_resource
def get_session() -> Session:
    """
    Get or create a Snowflake session.

    This function will:
    1. Try to use an active session (if running in Streamlit in Snowflake)
    2. Otherwise, use Streamlit secrets for connection parameters
    3. Cache the session for reuse

    Returns:
        Session: Snowflake session object

    Setup for local development:
        Create .streamlit/secrets.toml with:
        
        [connections.snowflake]
        account = "your-account"
        user = "your-username"
        password = "your-password"
        role = "your-role"
        warehouse = "your-warehouse"
        database = "your-database"
        schema = "your-schema"
    """
    try:
        # Try to get active session (works in Streamlit in Snowflake)
        return get_active_session()
    except Exception:
        # Fall back to creating a session from secrets
        if "snowflake" not in st.secrets.get("connections", {}):
            st.error(
                """
                **Connection not configured!**
                
                Please set up your Snowflake connection in `.streamlit/secrets.toml`:
                
                ```toml
                [connections.snowflake]
                account = "your-account"
                user = "your-username"
                password = "your-password"
                role = "your-role"
                warehouse = "your-warehouse"
                database = "your-database"
                schema = "your-schema"
                ```
                """
            )
            st.stop()

        connection_params = dict(st.secrets["connections"]["snowflake"])
        return Session.builder.configs(connection_params).create()


def execute_query(sql: str, params: tuple | None = None) -> list:
    """
    Execute a SQL query and return results.

    Args:
        sql: SQL query string
        params: Optional query parameters

    Returns:
        List of row objects
    """
    session = get_session()
    if params:
        return session.sql(sql, params=params).collect()
    return session.sql(sql).collect()


@st.cache_data(ttl="10m", show_spinner="Running query...")
def get_dataframe(sql: str, params: tuple | None = None):
    """
    Execute a SQL query and return results as a pandas DataFrame.

    Args:
        sql: SQL query string
        params: Optional query parameters

    Returns:
        pandas.DataFrame: Query results
    
    Note:
        Results are cached for 10 minutes to improve performance.
    """
    import pandas as pd

    session = get_session()
    if params:
        return session.sql(sql, params=params).to_pandas()
    return session.sql(sql).to_pandas()


def get_snowpark_dataframe(sql: str, params: tuple | None = None):
    """
    Execute a SQL query and return results as a Snowpark DataFrame.

    Args:
        sql: SQL query string
        params: Optional query parameters

    Returns:
        snowpark.DataFrame: Query results
    """
    session = get_session()
    if params:
        return session.sql(sql, params=params)
    return session.sql(sql)


def test_connection() -> bool:
    """
    Test the Snowflake connection.

    Returns:
        bool: True if connection successful, False otherwise
    """
    try:
        session = get_session()
        result = session.sql("SELECT CURRENT_USER(), CURRENT_ROLE(), CURRENT_WAREHOUSE()").collect()
        return len(result) > 0
    except Exception:
        return False


def show_connection_info():
    """Display connection information in Streamlit."""
    try:
        session = get_session()
        result = session.sql(
            """
            SELECT 
                CURRENT_USER() as user,
                CURRENT_ROLE() as role,
                CURRENT_WAREHOUSE() as warehouse,
                CURRENT_DATABASE() as database,
                CURRENT_SCHEMA() as schema,
                CURRENT_ACCOUNT() as account
            """
        ).collect()

        if result:
            row = result[0]
            st.success("✅ Connected to Snowflake")
            st.json(
                {
                    "Account": row["ACCOUNT"],
                    "User": row["USER"],
                    "Role": row["ROLE"],
                    "Warehouse": row["WAREHOUSE"],
                    "Database": row["DATABASE"],
                    "Schema": row["SCHEMA"],
                }
            )
    except Exception as e:
        st.error(f"❌ Connection failed: {str(e)}")

