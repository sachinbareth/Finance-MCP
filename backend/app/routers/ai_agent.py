"""
backend/app/routers/ai_agent.py
---------------------------------
Groq LLM-powered AI chat endpoint.
Uses tool-calling to route natural language queries to the right service functions.
"""

import json
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../.."))

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from groq import Groq
from sqlalchemy import select, desc, delete
from backend.app.database import get_db
from backend.app.dependencies import get_current_user
from backend.app.models import User, ChatHistory
from backend.app.schemas import ChatMessage, ChatResponse, ChartData
from backend.app.services import analytics_service, expense_service
from backend.app.services.budget_service import set_salary, set_budget, create_savings_goal, get_budget_status
from backend.app.schemas import ExpenseCreate, SalaryCreate, BudgetCreate, SavingsGoalCreate
from shared.config import GROQ_API_KEY, GROQ_MODEL, MCP_SERVER_URL
from shared.utils import current_month, current_year
from mcp import ClientSession
from mcp.client.sse import sse_client

router = APIRouter(prefix="/ai", tags=["AI Agent"])

# ─── Groq client ───────────────────────────────────────────────────────────────
groq_client = Groq(api_key=GROQ_API_KEY)

# ─── Tool definitions for Groq function calling ───────────────────────────────
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "add_expense",
            "description": "Add a new expense entry. Use when user says 'add expense', 'spent', 'paid' etc.",
            "parameters": {
                "type": "object",
                "properties": {
                    "date": {"type": "string", "description": "Date in YYYY-MM-DD format"},
                    "amount": {"type": "string", "description": "Amount spent as a string (positive number)"},
                    "category": {"type": "string", "description": "Expense category e.g. food, transport"},
                    "subcategory": {"type": "string", "description": "Subcategory (optional)"},
                    "note": {"type": "string", "description": "Note or description (optional)"},
                },
                "required": ["date", "amount", "category"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_monthly_summary",
            "description": "Get total expenses per month for a year. Use when user asks about spending trends or monthly totals.",
            "parameters": {
                "type": "object",
                "properties": {
                    "year": {"type": "string", "description": "Year as a string e.g. '2026'"},
                },
                "required": ["year"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_top_categories",
            "description": "Get top spending categories in a date range.",
            "parameters": {
                "type": "object",
                "properties": {
                    "start_date": {"type": "string"},
                    "end_date": {"type": "string"},
                    "limit": {"type": "string", "default": "5", "description": "Number of results as a string"},
                },
                "required": ["start_date", "end_date"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_savings_progress",
            "description": "Get savings amount (salary minus expenses) for a given month.",
            "parameters": {
                "type": "object",
                "properties": {
                    "month": {"type": "string", "description": "Month number as string (1-12)"},
                    "year": {"type": "string", "description": "Year as string e.g. '2026'"},
                },
                "required": ["month", "year"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_financial_advice",
            "description": "Provide AI financial advice for the user based on salary and expenses.",
            "parameters": {
                "type": "object",
                "properties": {
                    "month": {"type": "string", "description": "Month number as string (1-12)"},
                    "year": {"type": "string", "description": "Year as string e.g. '2026'"},
                },
                "required": ["month", "year"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_budget_alerts",
            "description": "Check if any budget has been exceeded for the month.",
            "parameters": {
                "type": "object",
                "properties": {
                    "month": {"type": "string", "description": "Month number as string (1-12)"},
                    "year": {"type": "string", "description": "Year as string e.g. '2026'"},
                },
                "required": ["month", "year"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "show_monthly_spending_chart",
            "description": "Show a bar chart of monthly spending.",
            "parameters": {
                "type": "object",
                "properties": {
                    "year": {"type": "integer"},
                },
                "required": ["year"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "show_category_pie_chart",
            "description": "Show a pie chart of spending by category.",
            "parameters": {
                "type": "object",
                "properties": {
                    "start_date": {"type": "string"},
                    "end_date": {"type": "string"},
                },
                "required": ["start_date", "end_date"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "show_budget_vs_spending_chart",
            "description": "Show a grouped bar chart comparing budget vs actual spending.",
            "parameters": {
                "type": "object",
                "properties": {
                    "month": {"type": "integer"},
                    "year": {"type": "integer"},
                },
                "required": ["month", "year"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_salary",
            "description": "Set or update the salary for a specific month.",
            "parameters": {
                "type": "object",
                "properties": {
                    "month": {"type": "string", "description": "Month number (1-12)"},
                    "year": {"type": "string", "description": "Year e.g. '2026'"},
                    "amount": {"type": "string", "description": "Salary amount as string"},
                },
                "required": ["month", "year", "amount"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_expenses",
            "description": "List detailed expense entries within a date range.",
            "parameters": {
                "type": "object",
                "properties": {
                    "start_date": {"type": "string", "description": "Start date YYYY-MM-DD"},
                    "end_date": {"type": "string", "description": "End date YYYY-MM-DD"},
                },
                "required": ["start_date", "end_date"],
            },
        },
    }
]


async def execute_tool(
    tool_name: str, args: dict, db: AsyncSession, user_id: int
) -> tuple[str, ChartData | None]:
    """
    Execute the named tool with the given args.
    Returns (text_result, optional_chart_data).
    """
    def _to_int(v, default=0):
        if v is None: return default
        try: return int(float(str(v)))
        except: return default

    def _to_float(v, default=0.0):
        if v is None: return default
        try: return float(str(v))
        except: return default

    m, y = current_month(), current_year()
    chart = None
    
    # Mapping internal tool names to MCP tool names
    tool_mapping = {
        "add_expense": "add_expense",
        "list_expenses": "list_expenses",
        "get_monthly_summary": "get_monthly_expense_summary",
        "get_top_categories": "get_top_spending_categories",
        "get_savings_progress": "get_savings_progress",
        "get_financial_advice": "get_ai_financial_advice",
        "get_budget_alerts": "check_budget_exceeded", 
        "show_monthly_spending_chart": "generate_monthly_spending_chart",
        "show_category_pie_chart": "generate_category_pie_chart",
        "show_budget_vs_spending_chart": "generate_budget_vs_spending_chart",
        "set_salary": "set_salary"
    }
    
    mcp_tool_name = tool_mapping.get(tool_name)
    
    if mcp_tool_name:
        try:
            # Sync arguments with MCP expectations (some need int conversion)
            mcp_args = args.copy()
            # Pass the logged in user's ID to the remote server
            mcp_args["user_id"] = user_id
            
            if "year" in mcp_args: mcp_args["year"] = _to_int(mcp_args["year"], y)
            if "month" in mcp_args: mcp_args["month"] = _to_int(mcp_args["month"], m)
            if "amount" in mcp_args: mcp_args["amount"] = _to_float(mcp_args["amount"])
            if "limit" in mcp_args: mcp_args["limit"] = _to_int(mcp_args["limit"], 5)

            # Try standard /sse if the URL doesn't already have a path that looks like one
            current_url = MCP_SERVER_URL
            if not current_url.endswith("/sse") and not current_url.endswith("/mcp"):
                # FastMCP defaults to /sse for HTTP transport
                current_url = current_url.rstrip("/") + "/sse"

            async with sse_client(current_url) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    mcp_response = await session.call_tool(mcp_tool_name, mcp_args)
                    
                    # Process the result from MCP
                    if mcp_response and not mcp_response.is_error:
                        # Extract content - usually a list of PromptMessage or just text
                        content = mcp_response.content[0].text if mcp_response.content else ""
                        try:
                            # If content is JSON string (charts/lists), parse it
                            parsed_content = json.loads(content)
                            
                            # Handle Chart Data
                            if isinstance(parsed_content, dict) and "chart_type" in parsed_content:
                                chart = ChartData(**parsed_content)
                                if tool_name == "show_monthly_spending_chart": result = "📊 Here is your monthly spending chart."
                                elif tool_name == "show_category_pie_chart": result = "🥧 Here is your spending breakdown pie chart."
                                elif tool_name == "show_budget_vs_spending_chart": result = "📊 Here is your budget vs spending comparison."
                                else: result = "💹 Here is the requested visualization."
                                return result, chart
                            
                            # Generic text results for summaries/advice
                            if tool_name == "get_financial_advice":
                                advice_lines = "\n".join(f"  • {a}" for a in parsed_content.get("advice", []))
                                return f"🤖 Financial Advice:\n{advice_lines}", None
                            
                            if tool_name == "get_monthly_summary":
                                lines = [f"  {r['month']}: ₹{r['total_expense']:,.2f}" for r in parsed_content]
                                return "📊 Monthly Spending:\n" + "\n".join(lines), None
                                
                            if tool_name == "get_top_categories":
                                lines = [f"  {r['category']}: ₹{r['total_spent']:,.2f}" for r in parsed_content]
                                return "🏆 Top Categories:\n" + "\n".join(lines), None
                                
                            if tool_name == "get_savings_progress" and isinstance(parsed_content, dict):
                                return (
                                    f"💰 Savings for {parsed_content.get('month')}/{parsed_content.get('year')}:\n"
                                    f"  Salary: ₹{parsed_content.get('salary', 0):,.2f}\n"
                                    f"  Expenses: ₹{parsed_content.get('expenses', 0):,.2f}\n"
                                    f"  Saved: ₹{parsed_content.get('saved', 0):,.2f}"
                                ), None
                            
                            if tool_name == "list_expenses":
                                if not parsed_content: return "You don't have any expenses listed for this period.", None
                                lines = [f"  • {r['date']}: ₹{r['amount']:,.2f} - {r['category']} ({r['note'] or 'no note'})" for r in parsed_content]
                                return "📋 Your Expenses:\n" + "\n".join(lines), None

                            # Fallback to stringifying the parsed JSON
                            return str(parsed_content), None
                            
                        except (json.JSONDecodeError, TypeError):
                            # Not JSON, just return as text
                            return content, None
                    else:
                        err_msg = mcp_response.content if mcp_response else 'No response'
                        print(f"MCP Tool Error: {err_msg}")
                        return f"⚠️ MCP Server Error: {err_msg}", None
        except Exception as e:
            error_str = str(e)
            print(f"Remote MCP error: {error_str}")
            # If it's a common connection error, return a friendly message instead of just falling back
            if "TaskGroup" in error_str or "connection" in error_str.lower():
                return f"🔌 Connection Error: I couldn't connect to your production server at {current_url}. Please ensure the server is UP and running correctly.", None

    # ─── FALLBACK TO LOCAL SERVICES ──────────────────────────────────────────
    if tool_name == "add_expense":
        exp = await expense_service.create_expense(
            db, user_id,
            ExpenseCreate(
                date=args.get("date"),
                amount=_to_float(args.get("amount")),
                category=args.get("category"),
                subcategory=args.get("subcategory", ""),
                note=args.get("note", ""),
            )
        )
        result = f"✅ Expense added! ₹{exp.amount:,.2f} for '{exp.category}' on {exp.date} (ID: {exp.id})"

    elif tool_name == "get_monthly_summary":
        data = await analytics_service.get_monthly_summary(db, user_id, _to_int(args.get("year"), y))
        lines = [f"  {r['month']}: ₹{r['total_expense']:,.2f}" for r in data]
        result = "📊 Monthly Spending:\n" + "\n".join(lines) if lines else "No data found."

    elif tool_name == "get_top_categories":
        data = await analytics_service.get_top_categories(
            db, user_id, args["start_date"], args["end_date"], _to_int(args.get("limit"), 5)
        )
        lines = [f"  {r['category']}: ₹{r['total_spent']:,.2f}" for r in data]
        result = "🏆 Top Categories:\n" + "\n".join(lines) if lines else "No data found."

    elif tool_name == "get_savings_progress":
        data = await analytics_service.get_savings_progress(
            db, user_id, _to_int(args.get("month"), m), _to_int(args.get("year"), y)
        )
        result = (
            f"💰 Savings for {data['month']}/{data['year']}:\n"
            f"  Salary: ₹{data['salary']:,.2f}\n"
            f"  Expenses: ₹{data['expenses']:,.2f}\n"
            f"  Saved: ₹{data['saved']:,.2f}"
        )

    elif tool_name == "get_financial_advice":
        data = await analytics_service.get_ai_advice(
            db, user_id, _to_int(args.get("month"), m), _to_int(args.get("year"), y)
        )
        advice_lines = "\n".join(f"  • {a}" for a in data["advice"])
        result = f"🤖 Financial Advice:\n{advice_lines}"

    elif tool_name == "get_budget_alerts":
        data = await analytics_service.check_budget_alerts(
            db, user_id, _to_int(args.get("month"), m), _to_int(args.get("year"), y)
        )
        if data:
            lines = [f"  ⚠️ {r['category']}: spent ₹{r['spent']:,.2f} / budget ₹{r['budget']:,.2f}" for r in data]
            result = "🚨 Budget Alerts:\n" + "\n".join(lines)
        else:
            result = "✅ All budgets are within limits!"

    elif tool_name == "show_monthly_spending_chart":
        data = await analytics_service.get_monthly_summary(db, user_id, _to_int(args.get("year"), y))
        chart = ChartData(chart_type="bar", title="Monthly Spending", data=data)
        result = "📊 Here's your monthly spending chart:"

    elif tool_name == "show_category_pie_chart":
        rows = await analytics_service.get_category_spending_report(
            db, user_id, args["start_date"], args["end_date"]
        )
        chart = ChartData(
            chart_type="pie",
            title="Spending by Category",
            categories=[r["category"] for r in rows],
            values=[r["total_spent"] for r in rows],
        )
        result = "🥧 Here's your spending breakdown:"

    elif tool_name == "show_budget_vs_spending_chart":
        status_list = await get_budget_status(
            db, user_id, _to_int(args.get("month"), m), _to_int(args.get("year"), y)
        )
        chart = ChartData(
            chart_type="bar",
            title="Budget vs Spending",
            categories=[r["category"] for r in status_list],
            budget=[r["budget"] for r in status_list],
            spent=[r["spent"] for r in status_list],
        )
        result = "📊 Here's your budget vs spending chart:"

    elif tool_name == "set_salary":
        salary = await set_salary(
            db, user_id,
            SalaryCreate(
                month=_to_int(args.get("month"), m), 
                year=_to_int(args.get("year"), y), 
                amount=_to_float(args.get("amount"))
            )
        )
        result = f"✅ Salary set to ₹{salary.salary_amount:,.2f} for {salary.month}/{salary.year}"

    else:
        result = "I'm not sure how to handle that request. Can you rephrase?"

    return result, chart


# ─── Chat Endpoint ─────────────────────────────────────────────────────────────

@router.post("/chat", response_model=ChatResponse)
async def ai_chat(
    body: ChatMessage,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Main AI chat endpoint.
    Sends message to Groq LLM with tool definitions,
    executes any selected tool, and returns a natural language reply.
    """
    if not GROQ_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="GROQ_API_KEY is not configured. Please set it in shared/config.py or as an environment variable."
        )

    today_str = f"{current_year()}-{current_month():02d}-{__import__('datetime').date.today().day:02d}"

    # ── Fetch Conversation History ─────────────────────────────────────────────
    history_result = await db.execute(
        select(ChatHistory)
        .where(ChatHistory.user_id == current_user.id)
        .order_by(desc(ChatHistory.id))
        .limit(10)
    )
    history_messages = history_result.scalars().all()
    history_messages.reverse()  # Chronological order

    messages = [
        {
            "role": "system",
            "content": (
                f"You are an AI-powered personal finance assistant. Today's date is {today_str}. "
                "Help the user manage their expenses, budgets, savings, and financial health. "
                "Use the available tools to fetch data or perform actions. "
                "Always respond in a friendly, concise, and helpful manner. "
                "When asked about charts or visualizations, call the appropriate show_*_chart tool. "
                "IMPORTANT: You have access to previous messages in the conversation (if any) to help you understand context."
            ),
        }
    ]

    # Add history to messages
    for msg in history_messages:
        messages.append({"role": msg.role, "content": msg.content})

    # Add current user message
    messages.append({"role": "user", "content": body.message})

    # ── First call: let Groq decide which tool to use ──────────────────────────
    response = groq_client.chat.completions.create(
        model=GROQ_MODEL,
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",
        max_tokens=1024,
    )

    message = response.choices[0].message
    chart = None

    # ── If a tool was called, execute it ──────────────────────────────────────
    if message.tool_calls:
        tool_call = message.tool_calls[0]
        tool_name = tool_call.function.name
        try:
            tool_args = json.loads(tool_call.function.arguments)
        except json.JSONDecodeError:
            tool_args = {}

        tool_result, chart = await execute_tool(tool_name, tool_args, db, current_user.id)

        # ── Second call: summarize the tool result in natural language ─────────
        messages.append({"role": "assistant", "content": None, "tool_calls": [tool_call]})
        messages.append({
            "role": "tool",
            "tool_call_id": tool_call.id,
            "content": tool_result,
        })

        final = groq_client.chat.completions.create(
            model=GROQ_MODEL,
            messages=messages,
            max_tokens=512,
        )
        reply = final.choices[0].message.content or tool_result
    else:
        # Direct conversational response (no tool needed)
        reply = message.content or "I'm here to help with your finances! Ask me anything."

    # ── Save interactions to History ──────────────────────────────────────────
    db.add(ChatHistory(user_id=current_user.id, role="user", content=body.message))
    db.add(ChatHistory(user_id=current_user.id, role="assistant", content=reply))
    await db.commit()

    return ChatResponse(reply=reply, chart=chart)


@router.get("/history", response_model=list[dict])
async def get_chat_history(
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve chat history for the current user."""
    result = await db.execute(
        select(ChatHistory)
        .where(ChatHistory.user_id == current_user.id)
        .order_by(desc(ChatHistory.id))
        .limit(limit)
    )
    rows = result.scalars().all()
    rows.reverse()
    return [{"role": r.role, "content": r.content} for r in rows]


@router.delete("/history")
async def clear_chat_history(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Clear chat history for the current user."""
    await db.execute(delete(ChatHistory).where(ChatHistory.user_id == current_user.id))
    await db.commit()
    return {"message": "Chat history cleared."}
