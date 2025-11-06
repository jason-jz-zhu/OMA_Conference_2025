import streamlit as st
import sqlite3
import pandas as pd
import random
from datetime import datetime, timedelta
import os
import re
import csv
from pathlib import Path
import altair as alt
from dotenv import load_dotenv

load_dotenv()


def init_database():
    """Initialize SQLite database and create sales_data table with sample data."""
    conn = sqlite3.connect('demo.db')
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sales_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            region TEXT NOT NULL,
            product TEXT NOT NULL,
            revenue REAL NOT NULL,
            quantity INTEGER NOT NULL
        )
    ''')

    cursor.execute('SELECT COUNT(*) FROM sales_data')
    if cursor.fetchone()[0] == 0:
        regions = ['North', 'South', 'East', 'West']
        products = [
            'Laptop', 'Phone', 'Tablet', 'Monitor', 'Keyboard',
            'Mouse', 'Headset', 'Webcam', 'Printer', 'Router'
        ]

        start_date = datetime(2024, 1, 1)
        records = []

        for _ in range(200):
            days_offset = random.randint(0, 364)
            date = (start_date + timedelta(days=days_offset)).strftime('%Y-%m-%d')
            region = random.choice(regions)
            product = random.choice(products)
            revenue = round(random.uniform(100, 5000), 2)
            quantity = random.randint(1, 50)

            records.append((date, region, product, revenue, quantity))

        cursor.executemany(
            'INSERT INTO sales_data (date, region, product, revenue, quantity) VALUES (?, ?, ?, ?, ?)',
            records
        )
        conn.commit()

    conn.close()


def get_schema():
    """Return schema information for the sales_data table."""
    return {
        'table': 'sales_data',
        'columns': ['id', 'date', 'region', 'product', 'revenue', 'quantity'],
        'column_types': {
            'id': 'INTEGER',
            'date': 'TEXT',
            'region': 'TEXT',
            'product': 'TEXT',
            'revenue': 'REAL',
            'quantity': 'INTEGER'
        }
    }


def validate_sql(sql_query):
    """Validate SQL query for safety - only allow SELECT statements."""
    sql_upper = sql_query.upper().strip()

    dangerous_keywords = ['DROP', 'DELETE', 'UPDATE', 'INSERT', 'ALTER', 'CREATE', 'TRUNCATE', 'REPLACE']
    for keyword in dangerous_keywords:
        if keyword in sql_upper:
            return False, f"Dangerous keyword '{keyword}' detected. Only SELECT queries are allowed."

    if not sql_upper.startswith('SELECT'):
        return False, "Only SELECT queries are allowed."

    schema = get_schema()
    for word in sql_query.split():
        clean_word = word.strip('(),;').lower()
        if clean_word in ['drop', 'delete', 'update', 'insert', 'alter', 'create', 'truncate']:
            return False, f"Dangerous operation detected."

    return True, "Valid SQL"


def rule_based_nl_to_sql(question):
    """Convert natural language to SQL using pattern matching (fallback mode)."""
    question_lower = question.lower()
    schema = get_schema()

    sql_parts = {
        'select': [],
        'from': 'sales_data',
        'where': [],
        'group_by': [],
        'order_by': [],
        'limit': None
    }

    if 'total revenue' in question_lower or 'sum of revenue' in question_lower:
        sql_parts['select'].append('SUM(revenue) as total_revenue')
    elif 'average revenue' in question_lower or 'avg revenue' in question_lower:
        sql_parts['select'].append('AVG(revenue) as average_revenue')
    elif 'count' in question_lower:
        sql_parts['select'].append('COUNT(*) as count')

    if 'by region' in question_lower or 'per region' in question_lower or 'each region' in question_lower:
        if 'region' not in sql_parts['select']:
            sql_parts['select'].insert(0, 'region')
        sql_parts['group_by'].append('region')
        if not any('revenue' in s.lower() for s in sql_parts['select']):
            sql_parts['select'].append('SUM(revenue) as total_revenue')

    if 'by product' in question_lower or 'per product' in question_lower or 'each product' in question_lower:
        if 'product' not in sql_parts['select']:
            sql_parts['select'].insert(0, 'product')
        sql_parts['group_by'].append('product')
        if not any('revenue' in s.lower() for s in sql_parts['select']):
            sql_parts['select'].append('SUM(revenue) as total_revenue')

    if 'by date' in question_lower or 'over time' in question_lower or 'by day' in question_lower:
        if 'date' not in sql_parts['select']:
            sql_parts['select'].insert(0, 'date')
        sql_parts['group_by'].append('date')
        if not any('revenue' in s.lower() for s in sql_parts['select']):
            sql_parts['select'].append('SUM(revenue) as total_revenue')
        sql_parts['order_by'].append('date')

    if 'top' in question_lower:
        match = re.search(r'top (\d+)', question_lower)
        if match:
            sql_parts['limit'] = int(match.group(1))
            if not sql_parts['order_by']:
                if 'revenue' in question_lower:
                    sql_parts['order_by'].append('total_revenue DESC')
                elif 'quantity' in question_lower:
                    sql_parts['order_by'].append('quantity DESC')

    if 'north' in question_lower:
        sql_parts['where'].append("region = 'North'")
    elif 'south' in question_lower:
        sql_parts['where'].append("region = 'South'")
    elif 'east' in question_lower:
        sql_parts['where'].append("region = 'East'")
    elif 'west' in question_lower:
        sql_parts['where'].append("region = 'West'")

    if not sql_parts['select']:
        sql_parts['select'] = ['*']

    sql = f"SELECT {', '.join(sql_parts['select'])} FROM {sql_parts['from']}"

    if sql_parts['where']:
        sql += f" WHERE {' AND '.join(sql_parts['where'])}"

    if sql_parts['group_by']:
        sql += f" GROUP BY {', '.join(sql_parts['group_by'])}"

    if sql_parts['order_by']:
        sql += f" ORDER BY {', '.join(sql_parts['order_by'])}"

    if sql_parts['limit']:
        sql += f" LIMIT {sql_parts['limit']}"

    return sql


def llm_nl_to_sql(question, schema):
    """Convert natural language to SQL using OpenAI API."""
    try:
        import openai

        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            return None, "OpenAI API key not found. Please set OPENAI_API_KEY in .env file."

        client = openai.OpenAI(api_key=api_key)

        schema_description = f"""
Database Schema:
Table: {schema['table']}
Columns: {', '.join([f"{col} ({schema['column_types'][col]})" for col in schema['columns']])}

Available regions: North, South, East, West
Available products: Laptop, Phone, Tablet, Monitor, Keyboard, Mouse, Headset, Webcam, Printer, Router
Date format: YYYY-MM-DD (year 2024)
"""

        prompt = f"""{schema_description}

Convert the following natural language question into a safe SQL SELECT query.
Only use SELECT statements. Do not use DROP, DELETE, UPDATE, INSERT, or any other modifying operations.
Only reference columns that exist in the schema.

Question: {question}

Return ONLY the SQL query, nothing else."""

        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a SQL expert. Convert natural language to safe SQL SELECT queries only."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1,
            max_tokens=200
        )

        sql_query = response.choices[0].message.content.strip()
        sql_query = sql_query.replace('```sql', '').replace('```', '').strip()

        return sql_query, None

    except Exception as e:
        return None, f"LLM error: {str(e)}"


def nl_to_sql(question, schema, use_llm=False):
    """Main function to convert natural language to SQL."""
    if use_llm:
        sql_query, error = llm_nl_to_sql(question, schema)
        if error:
            st.warning(f"LLM mode failed: {error}. Falling back to rule-based mode.")
            sql_query = rule_based_nl_to_sql(question)
    else:
        sql_query = rule_based_nl_to_sql(question)

    return sql_query


def execute_query(sql_query):
    """Execute SQL query and return results as DataFrame."""
    try:
        conn = sqlite3.connect('demo.db')
        df = pd.read_sql_query(sql_query, conn)
        conn.close()
        return df, None
    except Exception as e:
        return None, f"Query execution error: {str(e)}"


def log_query(question, sql_query, success, error_msg=None):
    """Log queries to CSV file."""
    log_file = 'query_log.csv'
    file_exists = Path(log_file).exists()

    with open(log_file, 'a', newline='') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(['timestamp', 'question', 'sql', 'success', 'error'])

        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        writer.writerow([timestamp, question, sql_query, success, error_msg or ''])


def create_chart(df):
    """Create appropriate chart based on data structure."""
    if df.empty or len(df.columns) < 2:
        return None

    numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
    non_numeric_cols = df.select_dtypes(exclude=['number']).columns.tolist()

    if not numeric_cols:
        return None

    x_col = non_numeric_cols[0] if non_numeric_cols else df.columns[0]
    y_col = numeric_cols[0] if numeric_cols else df.columns[1]

    if 'date' in x_col.lower() or pd.api.types.is_datetime64_any_dtype(df[x_col]):
        try:
            df_chart = df.copy()
            df_chart[x_col] = pd.to_datetime(df_chart[x_col])
            chart = alt.Chart(df_chart).mark_line(point=True).encode(
                x=alt.X(f'{x_col}:T', title=x_col),
                y=alt.Y(f'{y_col}:Q', title=y_col),
                tooltip=[x_col, y_col]
            ).properties(
                width=700,
                height=400,
                title='Time Series Analysis'
            )
            return chart
        except:
            pass

    if len(df) <= 20:
        chart = alt.Chart(df).mark_bar().encode(
            x=alt.X(f'{x_col}:N', title=x_col, sort='-y'),
            y=alt.Y(f'{y_col}:Q', title=y_col),
            color=alt.Color(f'{x_col}:N', legend=None),
            tooltip=[x_col, y_col]
        ).properties(
            width=700,
            height=400,
            title='Comparison Chart'
        )
        return chart

    return None


def main():
    st.set_page_config(page_title="Chat2Data", page_icon="📊", layout="wide")

    st.title("Chat2Data — Text → SQL → Insight")
    st.markdown("Ask questions about your sales data in natural language!")

    init_database()
    schema = get_schema()

    st.sidebar.header("Settings")
    use_llm = st.sidebar.checkbox("Use LLM", value=False, help="Use OpenAI GPT for SQL generation")

    if use_llm and not os.getenv('OPENAI_API_KEY'):
        st.sidebar.warning("⚠️ OPENAI_API_KEY not found in environment. LLM mode will fall back to rule-based.")

    st.sidebar.markdown("---")
    st.sidebar.markdown("**Example Questions:**")
    st.sidebar.markdown("- What is the total revenue by region?")
    st.sidebar.markdown("- Show me the top 5 products by revenue")
    st.sidebar.markdown("- What are the sales trends over time?")
    st.sidebar.markdown("- Average revenue per product")

    question = st.text_input(
        "Enter your question:",
        placeholder="e.g., What is the total revenue by region?",
        help="Ask anything about the sales_data table"
    )

    if st.button("Generate & Execute", type="primary"):
        if not question.strip():
            st.error("Please enter a question!")
            return

        with st.spinner("Generating SQL query..."):
            sql_query = nl_to_sql(question, schema, use_llm=use_llm)

        st.subheader("Generated SQL")
        st.code(sql_query, language="sql")

        is_valid, validation_msg = validate_sql(sql_query)

        if not is_valid:
            st.error(f"❌ SQL Validation Failed: {validation_msg}")
            log_query(question, sql_query, success=False, error_msg=validation_msg)
            return

        with st.spinner("Executing query..."):
            df, error = execute_query(sql_query)

        if error:
            st.error(f"❌ {error}")
            log_query(question, sql_query, success=False, error_msg=error)
            return

        log_query(question, sql_query, success=True)

        st.subheader("Results")

        if df.empty:
            st.info("Query returned no results.")
        else:
            st.dataframe(df, use_container_width=True)

            st.subheader("Visualization")
            chart = create_chart(df)
            if chart:
                st.altair_chart(chart, use_container_width=True)
            else:
                st.info("No suitable visualization for this data.")

        st.success(f"✅ Query executed successfully! ({len(df)} rows)")


if __name__ == "__main__":
    main()
