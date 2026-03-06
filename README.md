# 💰 AI Expense Tracker (Synchronized Edition)

A production-ready, full-stack personal finance assistant powered by **Groq AI** and **FastMCP**. This app features a synchronized ecosystem where manual dashboard entries and AI chatbot actions share the exact same **Supabase PostgreSQL** database.

## 🚀 Key Features
-   **🔐 Secure Auth**: JWT-based login and registration.
-   **🤖 AI Assistant**: Natural language chat using Llama-3 via Groq.
-   **🔄 Global Sync**: AI chatbot tasks (adding expenses, checking budgets) are performed via a **Remote MCP Server** directly on your Supabase Postgres, keeping your dashboard updated in real-time.
-   **📊 Visual Analytics**: Dynamic charts for monthly spending, category breakdown, and budget comparisons.
-   **🎯 Goal Tracking**: Set salaries, monthly budgets, and savings goals.

## 🏗️ Architecture
```text
expense-ai-assistant/
├── backend/
│   ├── app/
│   │   ├── main.py            ← FastAPI entry point
│   │   ├── database.py        ← Supabase Connection (SQLAlchemy)
│   │   ├── models.py          ← PostgreSQL Schemas
│   │   ├── routers/           ← Auth, Expenses, AI Agent, etc.
│   │   └── services/          ← Business logic (Analytics, Budgets)
│   └── requirements.txt
├── frontend/
│   ├── streamlit_app.py       ← Dashboard entry point
│   └── components/            ← UI Modules (AI Chat, Charts)
├── shared/
│   ├── config.py              ← Standardized configuration
│   └── utils.py               ← Date/Time helpers
├── mcp_server.py              ← MASTER MCP Server (Deployed to Render)
├── requirements.txt           ← Global requirements for deployment
└── .env                       ← Environment variables
```

## 🛠️ Tech Stack
-   **Frontend**: Streamlit + Plotly
-   **Backend**: FastAPI + SQLAlchemy (Async)
-   **AI**: Groq (LLM) + FastMCP (Tooling)
-   **Database**: PostgreSQL (Supabase)
-   **Hosting**: Render (for MCP Server)

## 📡 Setup & Installation

### 1. Environment Configuration
Create a `.env` file in the root directory:
```env
SECRET_KEY=your_random_secret
GROQ_API_KEY=your_groq_api_key
DATABASE_URL=postgresql+asyncpg://user:pass@host:port/postgres
MCP_SERVER_URL=https://your-mcp-server.onrender.com/mcp
```

### 2. Run the Backend (API)
```bash
# In terminal 1
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```
*API Docs available at http://localhost:8000/docs*

### 3. Run the Frontend (Dashboard)
```bash
# In terminal 2
streamlit run frontend/streamlit_app.py
```
*App available at http://localhost:8501*

### 4. Deploy the MCP Server (Render)
1.  Create a new Web Service on **Render**.
2.  Use the root `mcp_server.py` as your start script.
3.  Set the `DATABASE_URL` environment variable to your Supabase string.
4.  Copy the service URL into your local `.env` as `MCP_SERVER_URL`.

## 🤝 How Synchronization Works
This project uses a **Remote Tool Architecture**:
1.  When you talk to the AI, the **FastAPI backend** calls your **Render MCP Server** via SSE.
2.  The MCP server performs SQL queries directly on your **Supabase database**.
3.  Since your **Local Dashboard** also reads from Supabase, every expense added by the AI appears instantly in your dashboard charts.

---

