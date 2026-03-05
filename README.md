# AI Expense Tracker

A production-ready, full-stack AI-powered personal finance assistant.

## Architecture

```
expense-ai-assistant/
├── backend/
│   ├── app/
│   │   ├── main.py            ← FastAPI entry point
│   │   ├── database.py        ← Async SQLAlchemy engine
│   │   ├── models.py          ← ORM models (multi-user)
│   │   ├── schemas.py         ← Pydantic schemas
│   │   ├── auth.py            ← JWT + bcrypt
│   │   ├── dependencies.py    ← get_current_user
│   │   ├── routers/           ← auth, expenses, salary, budgets, savings, analytics, charts, ai_agent
│   │   ├── services/          ← expense_service, budget_service, analytics_service
│   │   └── mcp_tools/         ← FastMCP server
│   └── requirements.txt
├── frontend/
│   ├── streamlit_app.py       ← Main Streamlit app
│   ├── components/            ← dashboard, expense_form, charts, reports, ai_chat
│   └── requirements.txt
├── shared/
│   ├── config.py              ← Central config
│   └── utils.py               ← Helpers
└── .env.example
```

## Quick Start

### 1. Set your Groq API key

Get a free key at https://console.groq.com

Edit `shared/config.py`:
```python
GROQ_API_KEY = "your_key_here"
```

### 2. Start the Backend

```bash
cd d:\MCP\expense-ai-assistant
pip install -r backend/requirements.txt
uvicorn backend.app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### 3. Start the Frontend

```bash
pip install -r frontend/requirements.txt
streamlit run frontend/streamlit_app.py
```

App: http://localhost:8501

### 4. (Optional) Run the MCP Server

```bash
python -m backend.app.mcp_tools.mcp_server
```

## Features

| Feature | Description |
|---|---|
| 🔐 Auth | JWT login/register |
| 👥 Multi-user | Every query scoped by user_id |
| 💸 Expenses | CRUD with categories |
| 💰 Salary | Monthly salary tracking |
| ⚖️ Budgets | Per-category monthly budgets |
| 🎯 Savings Goals | Track savings targets |
| 📊 Analytics | Top categories, trends, comparisons |
| 🚨 Alerts | Budget-exceeded notifications |
| 🤖 AI Chat | Groq LLM with tool calling |
| 📈 Charts | Bar, pie, line via Plotly |
| 🔌 MCP Server | FastMCP standalone server |
