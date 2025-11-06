# 🚀 Anyone Can Build GenAI Apps — Chat2Data (Text → SQL)

**Goal:**  
Show how *anyone* can build a working **Chat2Data** GenAI app — turning plain English into SQL queries and data insights — in under 10 minutes using **Claude Code** inside **VS Code**.

---

## 🧩 Overview

**Chat2Data** is a simple **Streamlit + SQLite + LLM** demo that:
- Accepts **natural-language questions** (e.g., “Show revenue by region for Q3”)  
- Converts them to **SQL** automatically  
- Executes the query on a local SQLite database  
- Displays results in a **table and chart**  
- Demonstrates that **GenAI = Prompt → Prototype → Insight**

---

## 🛠️ Setup in VS Code with Claude Code

### 1️⃣ Prerequisites
- [VS Code](https://code.visualstudio.com)  
- [Node.js 18+](https://nodejs.org)  
- [Claude Code CLI + Extension](https://marketplace.visualstudio.com/items?itemName=anthropic.claude-code)  
- Python 3.9+  
- *(Optional)* Anthropic / OpenAI API key for LLM calls  

---

### 2️⃣ Install Claude Code CLI
```bash
npm install -g @anthropic-ai/claude-code
claude --version
```

---

### 4️⃣ Create the Project
```bash
mkdir chat2data-demo
cd chat2data-demo
code .
```

Create files:
```
chat2data.py
requirements.txt
.env
demo_schema.md
```

---

### 5️⃣ Add Schema Definition
`demo_schema.md`
```
Table: sales_data
Columns:
- id (INTEGER, PK)
- date (DATE)
- region (TEXT: North, South, East, West)
- product (TEXT)
- revenue (REAL)
- quantity (INTEGER)
```

---

### 6️⃣ (Optional) API Keys
`.env`
```
ANTHROPIC_API_KEY=sk-ant-*****
OPENAI_API_KEY=sk-*****
```

---

### 🧠 87️⃣ Setup a Claude Code Agent in VS Code

Claude Code agents act as **context-aware assistants** within your VS Code workspace.

#### 🪄 Steps
1. Open the **Claude sidebar** on the right panel in VS Code.  
2. Click **“New Agent”** → choose **Project Context = Current Folder**.  
3. In the **Agent Instructions** field, paste this prompt:

   ```
   You are an expert AI coding assistant helping build the Chat2Data GenAI app.
   You write, edit, and explain Python + Streamlit + SQL code clearly.
   Maintain best practices, safe SQL generation, and short runnable examples.
   ```
4. Save your agent as **Chat2Data Builder**.  
5. Start chatting directly in VS Code — the agent will now:
   - Generate and refactor code inline  
   - Suggest or apply file edits  
   - Keep context of your schema and environment  
   - Support `/run`, `/edit`, `/explain`, and `/fix` commands  

6. You can then use commands like:
   - `@Chat2Data Builder create Streamlit UI for text → SQL`
   - `@Chat2Data Builder add validation for SQL input`
   - `@Chat2Data Builder explain current app logic`

---

## 💬 Prompt to Claude Code
Paste this prompt into Claude Code:

```
Build a single-file Streamlit app called "Chat2Data" with these features:

1) UI:
  - Title: “Chat2Data — Text → SQL → Insight”
  - Text input for a natural-language question about table `sales_data`
  - Show generated SQL in a read-only box
  - Render results in a table and plot a chart when grouped or time-based

2) Database:
  - Local SQLite `demo.db` with `sales_data` table (id, date, region, product, revenue, quantity)
  - Seed ≈ 200 random rows (2024 dates, 4 regions, 10 products)

3) Text-to-SQL:
  - `nl_to_sql(question: str, schema: dict) -> str`
  - Safe ANSI SQL; restrict to schema columns; block DROP/UPDATE/DELETE
  - Toggle `Use LLM`: ON → model call; OFF → rule-based fallback

4) Safety & UX:
  - Validate SQL; catch errors gracefully  
  - Log question + SQL to `query_log.csv`

5) Packaging:
  - All code in `chat2data.py`
  - Create `requirements.txt`: streamlit, pandas, sqlalchemy, python-dotenv, altair
  - Include README comment with “How to Run” steps
```

> 💡 If Claude splits files, ask: **“Merge everything into one `chat2data.py` file.”**

---

## ⚡ Setup and Run with `uv`

### Install `uv`
- macOS / Linux:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```
- Windows (PowerShell):
```powershell
irm https://astral.sh/uv/install.ps1 | iex
```
- Verify:
```bash
uv --version
```

---

### Create a Virtual Environment
```bash
uv venv
# Activate
source .venv/bin/activate   # (macOS/Linux)
.\.venv\Scripts\activate    # (Windows)
```

---

### Install Dependencies
**Option A — use `requirements.txt`:**
```bash
uv pip install -r requirements.txt
```

**Option B — use `pyproject.toml`:**
```toml
[project]
name = "chat2data-demo"
version = "0.1.0"
requires-python = ">=3.9"
dependencies = [
  "streamlit",
  "pandas",
  "sqlalchemy",
  "python-dotenv",
  "altair"
]
```
```bash
uv sync
```

---

### Run the App
```bash
uv run streamlit run chat2data.py
```

> `uv run` automatically installs any missing dependencies.

---

### One-Line Quickstart
```bash
uv venv && source .venv/bin/activate && uv pip install -r requirements.txt && uv run streamlit run chat2data.py
```

---

## 🧠 10-Minute Demo Script

| Phase | Time | Action | Narration |
|-------|------|---------|------------|
| **Intro** | 1 min | Show hook slide | “Let’s build Chat2Data with Claude Code in VS Code.” |
| **Prompt** | 1.5 min | Paste prompt in Claude | “One paragraph to describe the app.” |
| **Code Gen** | 3 min | Claude writes code | “Streamlit UI, SQLite seed, safe SQL logic.” |
| **Run** | 2.5 min | `uv run streamlit run chat2data.py` | Ask “Show total revenue by region.” |
| **Wrap** | 2 min | Recap & CTA | “If you can describe it, you can build it.” |

---

### 🎙 Live Narration Cues
- **Intro:** “We’ll build Chat2Data from prompt to prototype.”  
- **Tour:** “Claude creates UI, data seed, SQL validation.”  
- **Run:** “Ask ‘Show total revenue by region in 2024.’ It translates to SQL and plots instantly.”  
- **Close:** “From idea to insight in 10 minutes — that’s GenAI engineering in action.”  

---

## ⚙️ Fallbacks
- **No API key?** → Turn LLM toggle OFF for rule-based path  
- **SQL error?** → Simplify query (“Total revenue by region”)  
- **Install slow?** → Pre-run Streamlit to warm cache  

---

## 🧱 Optional Enhancements
- Schema uploader (CSV → columns)  
- Visualization chooser (Table / Bar / Line)  
- Swap SQLite with DuckDB or BigQuery backend  

---

## 🎓 Slides (Optional)
**Title:** *Vibing with Code — Build Chat2Data in 5 Minutes*  
**Subtitle:** *From Natural Language to SQL — Powered by GenAI*  

**Outro:**  
> “Anyone Can Build GenAI Apps — Start with One Prompt.”

---

## ✅ Before Recording Checklist
- [ ] Claude CLI installed and linked  
- [ ] VS Code extension enabled  
- [ ] Agent configured (`Chat2Data Builder`)  
- [ ] `uv sync` or `uv pip install` done  
- [ ] `.env` ready (if using LLM)  
- [ ] App runs with `uv run streamlit run chat2data.py`  
- [ ] Three sample queries verified  
- [ ] Windows arranged → Claude (left) + App (right)  

---

## 🧭 Takeaway
**Claude Code + VS Code + uv + Agent** → Prompt → Prototype → Insight.  
No framework overhead, no complex setup — just describe your idea and watch AI build it.  

> ✨ **“If you can describe it, you can build it.”** ✨
