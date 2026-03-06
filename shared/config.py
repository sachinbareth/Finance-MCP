"""
shared/config.py
----------------
Central application configuration.
Set GROQ_API_KEY and SECRET_KEY as environment variables (or update .env).
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# ─── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env if it exists
load_dotenv(BASE_DIR / ".env")
DB_PATH  = BASE_DIR / "backend" / "expense_ai.db"
# Use environment specified DATABASE_URL or fallback to local SQLite
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite+aiosqlite:///{DB_PATH}")

# ─── JWT ───────────────────────────────────────────────────────────────────────
SECRET_KEY       = os.getenv("SECRET_KEY", "change-me-in-production-super-secret-key")
ALGORITHM        = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours

# ─── Groq LLM ──────────────────────────────────────────────────────────────────
GROQ_API_KEY     = os.getenv("GROQ_API_KEY", "")          # Set your Groq key here
GROQ_MODEL       = os.getenv("GROQ_MODEL", "meta-llama/llama-4-scout-17b-16e-instruct")

# ─── App ───────────────────────────────────────────────────────────────────────
APP_TITLE        = "AI Expense Tracker"
API_V1_PREFIX    = "/api/v1"
BACKEND_URL      = os.getenv("BACKEND_URL", "https://finance-mcp-aot5.onrender.com")
# CORS_ORIGINS     = ["http://localhost:8501", "http://127.0.0.1:8501"]
CORS_ORIGINS     = os.getenv("CORS_ORIGINS", "http://localhost:8501,http://127.0.0.1:8501").split(",")

# ─── Remote MCP Server ────────────────────────────────────────────────────────
# ─── Remote MCP Server ────────────────────────────────────────────────────────
MCP_SERVER_URL   = os.getenv("MCP_SERVER_URL", "https://mcp-server-3-7lk3.onrender.com/mcp")
