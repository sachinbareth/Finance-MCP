"""
backend/app/main.py
--------------------
FastAPI application entry point.
- Creates all DB tables on startup via lifespan
- Registers all routers under /api/v1
- Configures CORS for Streamlit frontend
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.database import init_db
from backend.app.routers import auth, expenses, salary, budgets, savings, analytics, charts, ai_agent
from shared.config import APP_TITLE, API_V1_PREFIX, CORS_ORIGINS


# ─── Lifespan: DB initialization on startup ────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database tables before accepting requests."""
    await init_db()
    yield
    # Cleanup (if needed) goes here


# ─── App Instance ──────────────────────────────────────────────────────────────
app = FastAPI(
    title=APP_TITLE,
    description="AI-powered personal expense tracker API with multi-user support.",
    version="1.0.0",
    lifespan=lifespan,
)

# ─── CORS Middleware ───────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Register All Routers ──────────────────────────────────────────────────────
app.include_router(auth.router,      prefix=API_V1_PREFIX)
app.include_router(expenses.router,  prefix=API_V1_PREFIX)
app.include_router(salary.router,    prefix=API_V1_PREFIX)
app.include_router(budgets.router,   prefix=API_V1_PREFIX)
app.include_router(savings.router,   prefix=API_V1_PREFIX)
app.include_router(analytics.router, prefix=API_V1_PREFIX)
app.include_router(charts.router,    prefix=API_V1_PREFIX)
app.include_router(ai_agent.router,  prefix=API_V1_PREFIX)


@app.get("/", tags=["Health"])
async def root():
    return {"message": f"Welcome to {APP_TITLE} API", "docs": "/docs"}


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok"}
