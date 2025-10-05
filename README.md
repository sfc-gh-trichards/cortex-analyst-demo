# Cortex Analyst Demo

A simplified, easy-to-use implementation of Snowflake Cortex Analyst for Streamlit apps.

## Features

✨ **Smart Chat Interface**
- Natural language queries to your data
- Automatic SQL generation
- Smart chart suggestions based on query results
- Follow-up question recommendations
- Data summaries with key insights

📊 **BI Tiles with Chat**
- Integrate chat directly into your metrics/tiles
- Ask follow-up questions without leaving the visualization
- Seamless context-aware conversations

🚀 **No SPCS Required**
- Works with regular Streamlit apps
- Simple setup with Snowflake connection
- Uses standard Cortex APIs

## Quick Start

### Prerequisites

1. A Snowflake account with Cortex enabled
2. At least one semantic model (semantic view or YAML file)
3. Streamlit installed
4. Required Python packages:
   ```bash
   pip install -r requirements.txt
   ```

### Setup

1. **Configure Snowflake Connection**

   Create `.streamlit/secrets.toml` in the project directory:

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

2. **Create a Semantic Model**

   You have two options:

   **Option A: Semantic View**
   ```sql
   CREATE SEMANTIC VIEW my_database.my_schema.sales_semantic_view AS
   SELECT ...
   FROM my_table;
   ```

   **Option B: YAML File on Stage**
   ```sql
   CREATE OR REPLACE STAGE my_database.my_schema.semantic_models;
   PUT file://sales_model.yaml @my_database.my_schema.semantic_models;
   ```

   See `example_semantic_model.yaml` for a complete example.

3. **Run the App**

   ```bash
   cd product/cortex_analyst_demo
   streamlit run quickstart.py
   ```

   Or try the tiles demo:
   ```bash
   streamlit run example_with_tiles.py
   ```

## Usage Examples

### SimpleTile with Chat

```python
from tiles import SimpleTile

tile = SimpleTile(
    name="Monthly Revenue",
    description="Total revenue by month",
    query="SELECT month, SUM(revenue) as total FROM sales GROUP BY month",
    x="month",
    y="total",
    chart_type="line",
    enable_chat=True,
    semantic_model="db.schema.sales_view",
)

tile.show()
```

### Basic Chat Interface

```python
from demo_utils import show_cortex_chat

semantic_models = {
    "Sales Data": "my_db.my_schema.sales_view",
}

show_cortex_chat(
    semantic_models=semantic_models,
    initial_message="Ask me anything about sales!",
    include_charts=True,
    include_followups=True,
    include_data_summaries=True,
)
```

### Using Individual Functions

```python
from demo_utils import (
    cortex_complete,
    get_vega_lite_chart_spec,
    get_data_summary,
    get_followup_questions,
)

# Get LLM response
response = cortex_complete(
    model="claude-4-sonnet",
    prompt="Summarize this data..."
)

# Generate chart
chart_spec = get_vega_lite_chart_spec(
    df=my_dataframe,
    question="Show me sales over time"
)

# Get data summary
summary = get_data_summary(
    question="What were total sales?",
    df=results_dataframe
)

# Generate follow-ups
followups = get_followup_questions(
    question="What were sales in Q1?",
    semantic_model_desc="Sales data model",
    count=3
)
```

### Using tile_context for Custom Layouts

If you need more control over the tile layout:

```python
from tiles import tile_context
import pandas as pd

data = pd.DataFrame({"month": [...], "revenue": [...]})
query = "SELECT month, SUM(revenue) as revenue FROM sales GROUP BY month"

with st.container(border=True):
    st.subheader("My Custom Metric")
    
    with tile_context(
        df=data,
        description="Total revenue by month",
        sql=query,
        enable_chat=True,
        metric_name="Monthly Revenue",
        semantic_model="db.schema.sales_view",
    ):
        # Your custom visualization code
        st.line_chart(data, x="month", y="revenue")
```

## Configuration Options

### Chat Interface

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `semantic_models` | dict | Required | Mapping of model names to paths |
| `initial_message` | str | "Hey, I'm Cortex Analyst..." | Welcome message |
| `include_charts` | bool | True | Show chart suggestions |
| `include_followups` | bool | True | Show follow-up questions |
| `include_data_summaries` | bool | True | Show data summaries |

### LLM Models

The demo uses `claude-4-sonnet` by default, but you can use any Cortex-supported model:

- `claude-4-sonnet` (recommended for quality)
- `llama3.2-3b` (faster, less expensive)
- `mistral-large2` (good balance)

Update in `demo_utils.py`:

```python
response = cortex_complete(model="llama3.2-3b", prompt=prompt)
```

## Architecture

```
┌─────────────────────────────────────────┐
│         Streamlit App                   │
│  (streamlit_app.py)                     │
└───────────────┬─────────────────────────┘
                │
                ├─→ show_cortex_chat()
                │   ├─→ send_analyst_request()
                │   ├─→ display_sql_and_results()
                │   │   ├─→ determine_if_chart_is_appropriate()
                │   │   └─→ get_vega_lite_chart_spec()
                │   ├─→ get_data_summary()
                │   └─→ get_followup_questions()
                │
                └─→ show_demo_tiles()
                    └─→ Mini chat interface per tile
```

## Customization

### Custom Chart Types

Modify `get_vega_lite_chart_spec()` in `demo_utils.py` to add custom prompts:

```python
custom_prompt = "Create a bar chart with colors based on value ranges"
spec = get_vega_lite_chart_spec(df, question, custom_prompt)
```

### Custom Data Processing

Add your own data transformations before sending to Cortex:

```python
def process_user_input(prompt, semantic_model_path, ...):
    # Add custom logic here
    prompt = f"Using fiscal year calculations: {prompt}"
    
    # Rest of the function...
```

### Styling

Customize the chat interface appearance by modifying the Streamlit components:

```python
# Change chat avatar
with st.chat_message("assistant", avatar="🤖"):
    st.markdown(message)

# Customize buttons
st.button("Ask", type="primary", use_container_width=True)
```

## Troubleshooting

### "Cortex Analyst not enabled"

Make sure Cortex is enabled for your account:
```sql
SELECT SYSTEM$GET_CORTEX_ANALYST_ENABLED();
```

### "Semantic model not found"

Verify the path:
```sql
-- For semantic views
SHOW SEMANTIC VIEWS IN my_database.my_schema;

-- For YAML files on stages
LIST @my_database.my_schema.my_stage;
```

### Charts not generating

- Check that your data has appropriate columns for visualization
- Reduce the size of your dataset (the function only looks at first 5 rows)
- Try with simpler queries first

### Slow responses

- Use lighter LLM models (`llama3.2-3b` instead of `claude-4-sonnet`)
- Disable features you don't need (`include_summaries=False`)
- Cache results with `st.cache_data`

## Learn More

- [Cortex Analyst Documentation](https://docs.snowflake.com/en/user-guide/cortex/analyst)
- [Semantic Models Guide](https://docs.snowflake.com/en/user-guide/semantic-models)
- [Streamlit Documentation](https://docs.streamlit.io)

## Support

For questions or issues:
1. Check the troubleshooting section above
2. Review the Cortex Analyst documentation
3. Reach out to your Snowflake account team

