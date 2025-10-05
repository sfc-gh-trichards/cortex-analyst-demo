"""
Example showing how to integrate Cortex Analyst with BI Tiles.

This demonstrates:
1. Creating tiles with the chat feature enabled
2. Using semantic models with tiles
3. Multiple tiles with individual chat contexts
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from tiles import SimpleTile, tile_context

st.set_page_config(page_title="Tiles with Chat Demo", page_icon="📊", layout="wide")

st.title("BI Tiles with Integrated Chat 📊")
st.caption("Each tile has its own chat interface powered by Cortex Analyst")

# Example 1: Sales Revenue Tile with Chat
st.header("Example 1: Sales Revenue Tile")

sales_query = """
    SELECT 
        DATE_TRUNC('month', order_date) as month,
        SUM(revenue) as total_revenue,
        COUNT(DISTINCT customer_id) as unique_customers,
        COUNT(order_id) as order_count
    FROM your_database.your_schema.sales_table
    WHERE order_date >= DATEADD(month, -12, CURRENT_DATE())
    GROUP BY month
    ORDER BY month
"""

sales_tile = SimpleTile(
    name="Monthly Sales Revenue",
    description="Total revenue, unique customers, and order count by month. "
    "This metric helps track overall business performance over time.",
    query=sales_query,
    x="month",
    y=["total_revenue", "unique_customers", "order_count"],
    chart_type="line",
    enable_chat=True,
    semantic_model="your_database.your_schema.sales_semantic_view",
)

sales_tile.show()

st.divider()

# Example 2: Customer Segments Tile with Chat
st.header("Example 2: Customer Segments")

segments_query = """
    SELECT 
        customer_segment,
        COUNT(DISTINCT customer_id) as customer_count,
        SUM(total_value) as total_revenue,
        AVG(total_value) as avg_revenue_per_customer
    FROM your_database.your_schema.customer_summary
    GROUP BY customer_segment
    ORDER BY total_revenue DESC
"""

segments_tile = SimpleTile(
    name="Revenue by Customer Segment",
    description="Breakdown of customers and revenue by segment (Enterprise, SMB, Startup)",
    query=segments_query,
    x="customer_segment",
    y=["customer_count", "total_revenue", "avg_revenue_per_customer"],
    chart_type="bar",
    enable_chat=True,
    semantic_model="your_database.your_schema.customer_semantic_view",
)

segments_tile.show()

st.divider()

# Example 3: Product Performance
st.header("Example 3: Product Performance")

products_query = """
    SELECT 
        p.product_name,
        p.category,
        SUM(s.quantity) as units_sold,
        SUM(s.revenue) as total_revenue,
        AVG(s.unit_price) as avg_price
    FROM your_database.your_schema.sales s
    JOIN your_database.your_schema.products p
        ON s.product_id = p.product_id
    WHERE s.order_date >= DATEADD(month, -3, CURRENT_DATE())
    GROUP BY p.product_name, p.category
    ORDER BY total_revenue DESC
    LIMIT 20
"""

products_tile = SimpleTile(
    name="Top Products (Last 3 Months)",
    description="Best performing products by revenue in the last quarter",
    query=products_query,
    x="product_name",
    y="total_revenue",
    chart_type="bar",
    enable_chat=True,
    # You can also use YAML files on stages
    semantic_model="your_database.your_schema.semantic_models/products_model.yaml",
)

products_tile.show()

st.divider()

# Example 4: Using tile_context manually
st.header("Example 4: Manual Integration with tile_context")
st.caption("If you need more control, use the tile_context manager directly")

# Create some example data
example_data = pd.DataFrame(
    {
        "region": ["North", "South", "East", "West"],
        "revenue": [150000, 180000, 120000, 200000],
        "customers": [45, 52, 38, 61],
    }
)

example_query = """
    SELECT region, 
           SUM(revenue) as revenue,
           COUNT(DISTINCT customer_id) as customers
    FROM regional_sales
    GROUP BY region
"""

with st.container(border=True):
    st.subheader("Regional Performance", anchor=None)

    with tile_context(
        df=example_data,
        description="Revenue and customer count by region",
        sql=example_query,
        enable_chat=True,
        metric_name="Regional Performance",
        semantic_model="your_database.your_schema.sales_semantic_view",
    ):
        # Your custom chart code here
        st.bar_chart(example_data, x="region", y="revenue")

st.divider()

# Example 5: Tile without chat
st.header("Example 5: Simple Tile Without Chat")
st.caption("Chat is optional - you can create regular tiles too")

simple_tile = SimpleTile(
    name="Daily Orders",
    description="Number of orders per day",
    query="SELECT order_date, COUNT(*) as orders FROM orders GROUP BY order_date ORDER BY order_date",
    x="order_date",
    y="orders",
    chart_type="line",
    enable_chat=False,  # No chat for this tile
)

# Note: This would normally call simple_tile.show(), but we'll show info instead
st.info(
    """
    This tile would be displayed without a chat tab. 
    Simply set `enable_chat=False` or omit the `semantic_model` parameter.
    """
)

st.divider()

# Tips section
st.success(
    """
    **💡 Tips for using Chat with Tiles:**
    
    ✅ **Simple Setup**
    ```python
    tile = SimpleTile(
        name="My Metric",
        description="...",
        query="SELECT ...",
        x="date",
        y="value",
        enable_chat=True,
        semantic_model="db.schema.view"
    )
    tile.show()
    ```
    
    ✅ **Chat Features**
    - Cortex Analyst generates SQL based on your questions
    - Results are executed and displayed automatically
    - Each tile has its own chat history
    - Works with both semantic views and YAML files
    
    ✅ **Example Questions**
    - "Why did revenue spike in March?"
    - "Show me the top 5 products by revenue"
    - "What's the trend for the last 6 months?"
    - "Compare Q1 to Q2 performance"
    """,
    icon="💡",
)

