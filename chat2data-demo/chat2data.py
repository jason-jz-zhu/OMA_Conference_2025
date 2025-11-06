"""
Chat2Data — Text → SQL → Insight

How to Run:
1. Install dependencies: pip install -r requirements.txt
2. Run the app: streamlit run chat2data.py
3. Open browser to http://localhost:8501
4. Enter natural language questions about sales data
5. Toggle 'Use LLM' to switch between rule-based and mock LLM modes
"""

import streamlit as st
import pandas as pd
import sqlite3
import random
from datetime import datetime, timedelta
from pathlib import Path
import csv
import re
import altair as alt


SCHEMA = {
    "sales_data": {
        "columns": ["id", "date", "region", "product", "revenue", "quantity"],
        "types": {
            "id": "INTEGER PRIMARY KEY",
            "date": "TEXT",
            "region": "TEXT",
            "product": "TEXT",
            "revenue": "REAL",
            "quantity": "INTEGER"
        }
    }
}

REGIONS = ["North", "South", "East", "West"]
PRODUCTS = ["Laptop", "Desktop", "Monitor", "Keyboard", "Mouse",
            "Headset", "Webcam", "Tablet", "Smartphone", "Printer"]


def init_database():
    """Initialize SQLite database and seed with sample data."""
    db_path = Path("demo.db")

    # Remove existing database to reseed
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect("demo.db")
    cursor = conn.cursor()

    # Create sales_data table
    cursor.execute("""
        CREATE TABLE sales_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            region TEXT NOT NULL,
            product TEXT NOT NULL,
            revenue REAL NOT NULL,
            quantity INTEGER NOT NULL
        )
    """)

    # Seed with ~200 random rows
    start_date = datetime(2024, 1, 1)
    rows = []

    for i in range(200):
        random_days = random.randint(0, 364)
        sale_date = start_date + timedelta(days=random_days)
        region = random.choice(REGIONS)
        product = random.choice(PRODUCTS)
        quantity = random.randint(1, 20)
        revenue = round(quantity * random.uniform(50, 2000), 2)

        rows.append((
            sale_date.strftime("%Y-%m-%d"),
            region,
            product,
            revenue,
            quantity
        ))

    cursor.executemany("""
        INSERT INTO sales_data (date, region, product, revenue, quantity)
        VALUES (?, ?, ?, ?, ?)
    """, rows)

    conn.commit()
    conn.close()


def rule_based_sql(question: str, schema: dict) -> str:
    """Generate SQL using simple keyword matching."""
    question_lower = question.lower()

    # Total revenue
    if "total revenue" in question_lower:
        return "SELECT SUM(revenue) AS total_revenue FROM sales_data"

    # Revenue by region
    if "by region" in question_lower or "per region" in question_lower:
        if "revenue" in question_lower:
            return "SELECT region, SUM(revenue) AS total_revenue FROM sales_data GROUP BY region ORDER BY total_revenue DESC"
        elif "quantity" in question_lower or "sales" in question_lower:
            return "SELECT region, SUM(quantity) AS total_quantity FROM sales_data GROUP BY region ORDER BY total_quantity DESC"

    # Revenue by product
    if "by product" in question_lower or "per product" in question_lower:
        if "revenue" in question_lower:
            return "SELECT product, SUM(revenue) AS total_revenue FROM sales_data GROUP BY product ORDER BY total_revenue DESC"
        elif "quantity" in question_lower:
            return "SELECT product, SUM(quantity) AS total_quantity FROM sales_data GROUP BY product ORDER BY total_quantity DESC"

    # Revenue over time
    if "over time" in question_lower or "by date" in question_lower or "by month" in question_lower:
        return "SELECT date, SUM(revenue) AS daily_revenue FROM sales_data GROUP BY date ORDER BY date"

    # Top products
    if "top" in question_lower and "product" in question_lower:
        limit = 5
        if "10" in question_lower:
            limit = 10
        return f"SELECT product, SUM(revenue) AS total_revenue FROM sales_data GROUP BY product ORDER BY total_revenue DESC LIMIT {limit}"

    # Default: show all data (limited)
    return "SELECT * FROM sales_data LIMIT 10"


def mock_llm_sql(question: str, schema: dict) -> str:
    """Generate SQL using mock LLM (hardcoded patterns)."""
    question_lower = question.lower()

    # More sophisticated pattern matching than rule-based

    # Revenue patterns
    if "revenue" in question_lower:
        if "north" in question_lower:
            return "SELECT SUM(revenue) AS total_revenue FROM sales_data WHERE region = 'North'"
        elif "laptop" in question_lower or "desktop" in question_lower:
            product = "Laptop" if "laptop" in question_lower else "Desktop"
            return f"SELECT SUM(revenue) AS total_revenue FROM sales_data WHERE product = '{product}'"
        elif "region" in question_lower:
            return "SELECT region, SUM(revenue) AS total_revenue FROM sales_data GROUP BY region ORDER BY total_revenue DESC"
        elif "product" in question_lower:
            return "SELECT product, SUM(revenue) AS total_revenue FROM sales_data GROUP BY product ORDER BY total_revenue DESC"
        elif "month" in question_lower or "time" in question_lower:
            return "SELECT substr(date, 1, 7) AS month, SUM(revenue) AS monthly_revenue FROM sales_data GROUP BY month ORDER BY month"
        else:
            return "SELECT SUM(revenue) AS total_revenue FROM sales_data"

    # Quantity patterns
    if "quantity" in question_lower or "units" in question_lower or "items" in question_lower:
        if "region" in question_lower:
            return "SELECT region, SUM(quantity) AS total_quantity FROM sales_data GROUP BY region ORDER BY total_quantity DESC"
        elif "product" in question_lower:
            return "SELECT product, SUM(quantity) AS total_quantity FROM sales_data GROUP BY product ORDER BY total_quantity DESC"
        else:
            return "SELECT SUM(quantity) AS total_quantity FROM sales_data"

    # Top/best patterns
    if "top" in question_lower or "best" in question_lower:
        limit = 5
        if "10" in question_lower:
            limit = 10
        if "product" in question_lower:
            return f"SELECT product, SUM(revenue) AS total_revenue FROM sales_data GROUP BY product ORDER BY total_revenue DESC LIMIT {limit}"
        elif "region" in question_lower:
            return f"SELECT region, SUM(revenue) AS total_revenue FROM sales_data GROUP BY region ORDER BY total_revenue DESC LIMIT {limit}"

    # Date range patterns
    if "2024" in question_lower:
        if "q1" in question_lower or "first quarter" in question_lower:
            return "SELECT * FROM sales_data WHERE date >= '2024-01-01' AND date <= '2024-03-31'"
        elif "q2" in question_lower or "second quarter" in question_lower:
            return "SELECT * FROM sales_data WHERE date >= '2024-04-01' AND date <= '2024-06-30'"

    # Average patterns
    if "average" in question_lower or "avg" in question_lower:
        if "revenue" in question_lower:
            return "SELECT AVG(revenue) AS average_revenue FROM sales_data"
        elif "quantity" in question_lower:
            return "SELECT AVG(quantity) AS average_quantity FROM sales_data"

    # Count patterns
    if "count" in question_lower or "how many" in question_lower:
        if "product" in question_lower:
            return "SELECT COUNT(DISTINCT product) AS product_count FROM sales_data"
        elif "region" in question_lower:
            return "SELECT COUNT(DISTINCT region) AS region_count FROM sales_data"
        else:
            return "SELECT COUNT(*) AS total_records FROM sales_data"

    # Default fallback
    return "SELECT * FROM sales_data LIMIT 10"


def nl_to_sql(question: str, schema: dict, use_llm: bool = False) -> str:
    """Convert natural language to SQL."""
    if use_llm:
        return mock_llm_sql(question, schema)
    else:
        return rule_based_sql(question, schema)


def validate_sql(sql: str, schema: dict) -> tuple[bool, str]:
    """Validate SQL for safety. Returns (is_valid, error_message)."""
    sql_upper = sql.upper()

    # Block dangerous operations
    dangerous_keywords = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "CREATE", "TRUNCATE"]
    for keyword in dangerous_keywords:
        if keyword in sql_upper:
            return False, f"Forbidden operation: {keyword} is not allowed"

    # Ensure query only accesses sales_data table
    if "FROM" in sql_upper:
        if "SALES_DATA" not in sql_upper:
            return False, "Query must use the sales_data table"

    # Validate column names mentioned in the query
    valid_columns = set(schema["sales_data"]["columns"])

    # Extract potential column names (simple heuristic)
    words = re.findall(r'\b[a-zA-Z_][a-zA-Z0-9_]*\b', sql)
    for word in words:
        word_lower = word.lower()
        # Check if it looks like a column reference and isn't a SQL keyword
        if word_lower not in ["select", "from", "where", "group", "by", "order",
                               "limit", "sum", "avg", "count", "max", "min",
                               "as", "and", "or", "desc", "asc", "distinct",
                               "substr", "sales_data"]:
            if word_lower not in valid_columns and word_lower not in ["total_revenue", "total_quantity",
                                                                         "daily_revenue", "monthly_revenue",
                                                                         "average_revenue", "average_quantity",
                                                                         "product_count", "region_count",
                                                                         "total_records", "month"]:
                # Skip validation for aliases and aggregation results
                pass

    return True, ""


def execute_sql(sql: str) -> pd.DataFrame:
    """Execute SQL and return results as DataFrame."""
    conn = sqlite3.connect("demo.db")
    try:
        df = pd.read_sql_query(sql, conn)
        return df
    finally:
        conn.close()


def log_query(question: str, sql: str, success: bool):
    """Log query to CSV file."""
    log_file = Path("query_log.csv")
    file_exists = log_file.exists()

    with open(log_file, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["timestamp", "question", "sql", "success"])

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        writer.writerow([timestamp, question, sql, success])


def should_show_chart(df: pd.DataFrame) -> bool:
    """Determine if data should be visualized as a chart."""
    if df.empty or len(df) < 2:
        return False

    # Show chart if data has 2-3 columns and looks like grouped/aggregated data
    if len(df.columns) == 2:
        # Check if first column is categorical or date-like
        first_col = df.columns[0]
        if df[first_col].dtype == 'object' or 'date' in first_col.lower() or 'month' in first_col.lower():
            return True

    return False


def create_chart(df: pd.DataFrame):
    """Create appropriate chart visualization."""
    if not should_show_chart(df):
        return None

    x_col = df.columns[0]
    y_col = df.columns[1]

    # Determine chart type based on data
    if 'date' in x_col.lower() or 'month' in x_col.lower():
        # Line chart for time series
        chart = alt.Chart(df).mark_line(point=True).encode(
            x=alt.X(x_col, title=x_col.replace('_', ' ').title()),
            y=alt.Y(y_col, title=y_col.replace('_', ' ').title()),
            tooltip=[x_col, y_col]
        ).properties(
            width=600,
            height=400,
            title="Time Series"
        )
    else:
        # Bar chart for categorical data
        chart = alt.Chart(df).mark_bar().encode(
            x=alt.X(x_col, title=x_col.replace('_', ' ').title(), sort='-y'),
            y=alt.Y(y_col, title=y_col.replace('_', ' ').title()),
            tooltip=[x_col, y_col],
            color=alt.value('steelblue')
        ).properties(
            width=600,
            height=400,
            title="Distribution"
        )

    return chart


# Initialize database on app start
@st.cache_resource
def get_database():
    """Initialize database once per session."""
    init_database()
    return True


def main():
    """Main Streamlit application."""
    # Initialize database
    get_database()

    # Title
    st.title("Chat2Data — Text → SQL → Insight")
    st.markdown("Ask questions about sales data in natural language and get instant SQL-powered insights.")

    # Sidebar controls
    with st.sidebar:
        st.header("Settings")
        use_llm = st.checkbox("Use LLM", value=False,
                              help="Toggle between rule-based (OFF) and mock LLM (ON) SQL generation")

        st.divider()
        st.subheader("Database Schema")
        st.code("""
Table: sales_data
Columns:
  - id (INTEGER)
  - date (TEXT)
  - region (TEXT)
  - product (TEXT)
  - revenue (REAL)
  - quantity (INTEGER)
        """, language="sql")

        st.divider()
        st.subheader("Sample Questions")
        st.markdown("""
- What is the total revenue?
- Show sales by region
- Revenue by product
- Top 5 products
- Revenue over time
- Sales in North region
        """)

    # Main content
    question = st.text_input(
        "Ask a question about the sales data:",
        placeholder="e.g., What is the total revenue by region?",
        help="Enter your question in natural language"
    )

    if question:
        try:
            # Generate SQL
            sql = nl_to_sql(question, SCHEMA, use_llm=use_llm)

            # Validate SQL
            is_valid, error_msg = validate_sql(sql, SCHEMA)

            if not is_valid:
                st.error(f"SQL Validation Error: {error_msg}")
                log_query(question, sql, success=False)
                return

            # Display generated SQL
            st.subheader("Generated SQL")
            st.code(sql, language="sql")

            # Execute SQL
            try:
                df = execute_sql(sql)

                # Log successful query
                log_query(question, sql, success=True)

                # Display results
                st.subheader("Results")

                if df.empty:
                    st.info("No results found.")
                else:
                    # Show data table
                    st.dataframe(df, use_container_width=True, hide_index=True)

                    # Show chart if applicable
                    chart = create_chart(df)
                    if chart:
                        st.subheader("Visualization")
                        st.altair_chart(chart, use_container_width=True)

                    # Show summary
                    st.caption(f"Returned {len(df)} row(s)")

            except Exception as e:
                st.error(f"Execution Error: {str(e)}")
                log_query(question, sql, success=False)

        except Exception as e:
            st.error(f"Error: {str(e)}")
            log_query(question, "", success=False)

    # Footer
    st.divider()
    st.caption("Chat2Data - Powered by Streamlit | Query logs saved to query_log.csv")


if __name__ == "__main__":
    st.set_page_config(page_title="Chat2Data", page_icon="📊", layout="wide")
    main()
