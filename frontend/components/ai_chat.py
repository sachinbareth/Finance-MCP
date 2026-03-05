"""
frontend/components/ai_chat.py
--------------------------------
AI Chat component using LangChain + Remote MCP Server.
Connects to the deployed MCP server for tool-calling via langchain_mcp_adapters.
"""

import os
import json
import asyncio
import streamlit as st
from datetime import datetime

from langchain_groq import ChatGroq
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage, SystemMessage

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))
from shared.config import GROQ_API_KEY, GROQ_MODEL, MCP_SERVER_URL
from frontend.components.charts import render_chart


# ─── Async Helper ──────────────────────────────────────────────────────────────
def run_async(coro):
    """Run an async coroutine safely from Streamlit's sync context."""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    if loop.is_running():
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as executor:
            return executor.submit(lambda: asyncio.run(coro)).result()
    else:
        return loop.run_until_complete(coro)


# ─── MCP Server Config ────────────────────────────────────────────────────────
MCP_SERVERS = {
    "expense": {
        "transport": "streamable_http",
        "url": MCP_SERVER_URL,
    },
}


def _get_system_prompt() -> str:
    """System prompt for the financial assistant."""
    current_date = datetime.now().strftime("%Y-%m-%d")
    return (
        f"Today is {current_date}. You are a helpful AI-powered personal finance assistant.\n\n"
        "PHASE 1: TOOL CALLING\n"
        "- If you need data, use a tool. Groq validates these strictly.\n"
        "- 'amount' MUST be a number (float/int). Do NOT use quotes. Example: \"amount\": 200.0 (CORRECT), \"amount\": \"200\" (WRONG).\n"
        "- 'date' MUST be 'YYYY-MM-DD'. Use today's date if not specified.\n"
        "- 'user_id' should always be 1 unless the user specifies otherwise.\n\n"
        "PHASE 2: RESPONSE\n"
        "- Once you have tool results, NEVER show raw JSON to the user.\n"
        "- Respond in natural, conversational language. Summarize the transaction or the list of expenses clearly.\n"
        "- Use '₹' or 'INR' for all currency amounts. Do NOT use '$'.\n"
        "- Be friendly, concise, and helpful.\n"
        "- When mentioning savings, format as: Salary - Expenses = Savings."
    )


def _init_mcp_session():
    """Initialise LLM, MCP client, and tools once per session."""
    # LLM
    st.session_state.mcp_llm = ChatGroq(
        model=GROQ_MODEL,
        api_key=GROQ_API_KEY,
    )

    # MCP Client & Tools
    st.session_state.mcp_client = MultiServerMCPClient(MCP_SERVERS)
    tools = run_async(st.session_state.mcp_client.get_tools())

    st.session_state.mcp_tools = tools
    st.session_state.mcp_tool_by_name = {t.name: t for t in tools}

    # Bind tools to LLM
    st.session_state.mcp_llm_with_tools = st.session_state.mcp_llm.bind_tools(tools)

    # Chat history (langchain messages)
    st.session_state.mcp_history = [SystemMessage(content=_get_system_prompt())]
    st.session_state.mcp_initialized = True


def _try_parse_chart(tool_result) -> dict | None:
    """Try to detect chart-compatible data from a tool response."""
    try:
        if isinstance(tool_result, str):
            data = json.loads(tool_result)
        elif isinstance(tool_result, dict):
            data = tool_result
        elif isinstance(tool_result, list):
            data = tool_result
        else:
            return None

        # Monthly summary → bar chart
        if isinstance(data, list) and len(data) > 0:
            first = data[0] if isinstance(data[0], dict) else None
            if first and "month" in first and "total_expense" in first:
                return {"chart_type": "bar", "title": "Monthly Spending", "data": data}
            if first and "category" in first and "total_spent" in first:
                return {
                    "chart_type": "pie",
                    "title": "Spending by Category",
                    "categories": [r["category"] for r in data],
                    "values": [r["total_spent"] for r in data],
                }
            if first and "category" in first and "budget" in first and "spent" in first:
                return {
                    "chart_type": "bar",
                    "title": "Budget vs Spending",
                    "categories": [r["category"] for r in data],
                    "budget": [r["budget"] for r in data],
                    "spent": [r["spent"] for r in data],
                }
    except Exception:
        pass
    return None


# ─── Main Render ───────────────────────────────────────────────────────────────
def render_ai_chat(token: str) -> None:
    """Render the AI chat interface using remote MCP server."""
    st.subheader("🤖 AI Financial Assistant")
    st.caption("Ask anything about your finances — powered by remote MCP tools!")

    # ── Initialise MCP session ─────────────────────────────────────────────────
    if "mcp_initialized" not in st.session_state:
        with st.spinner("🔌 Connecting to MCP server..."):
            try:
                _init_mcp_session()
            except Exception as e:
                st.error(f"❌ Failed to connect to MCP server: {e}")
                st.info("Make sure the MCP server is running at the configured URL.")
                return

    # ── Sample prompts ─────────────────────────────────────────────────────────
    with st.expander("💡 Try these prompts"):
        examples = [
            "How much did I spend this month?",
            "Add expense 200 for food today",
            "Show me top spending categories",
            "What is my salary this month?",
            "Am I overspending?",
            "Give me financial advice",
            "Check my budget alerts",
            "How much have I saved this month?",
        ]
        cols = st.columns(2)
        for i, ex in enumerate(examples):
            if cols[i % 2].button(ex, key=f"mcp_ex_{i}", width='stretch'):
                st.session_state["mcp_prefill"] = ex
                st.rerun()

    # ── Display chat history ───────────────────────────────────────────────────
    chat_container = st.container()
    with chat_container:
        for msg in st.session_state.mcp_history:
            if isinstance(msg, HumanMessage):
                with st.chat_message("user"):
                    st.markdown(msg.content)
            elif isinstance(msg, AIMessage):
                # Skip intermediate tool-call messages (no text content)
                if getattr(msg, "tool_calls", None) and not msg.content:
                    continue
                with st.chat_message("assistant"):
                    st.markdown(msg.content)
                    # Render chart if stored
                    chart = getattr(msg, "_chart_data", None)
                    if chart:
                        render_chart(chart)

    # ── Input ──────────────────────────────────────────────────────────────────
    prefill = st.session_state.pop("mcp_prefill", None)
    user_input = st.chat_input("Ask your finance assistant...")
    query = user_input or prefill

    if query:
        # Show user message immediately
        with chat_container:
            with st.chat_message("user"):
                st.markdown(query)

        st.session_state.mcp_history.append(HumanMessage(content=query))

        # Update system prompt with current date
        st.session_state.mcp_history[0] = SystemMessage(content=_get_system_prompt())

        try:
            chart_data = None

            with st.chat_message("assistant"):
                message_placeholder = st.empty()

                # ── LLM Call (may produce tool calls) ──────────────────────────
                with st.spinner("Thinking..."):
                    first_response = run_async(
                        st.session_state.mcp_llm_with_tools.ainvoke(
                            st.session_state.mcp_history
                        )
                    )

                full_response = ""

                if hasattr(first_response, "tool_calls") and first_response.tool_calls:
                    # Append the tool-call AI message to history
                    st.session_state.mcp_history.append(first_response)

                    # ── Execute tools ──────────────────────────────────────────
                    with st.status("🔍 Calling finance tools...", expanded=True) as status:
                        for tc in first_response.tool_calls:
                            name = tc["name"]
                            args = tc.get("args") or {}

                            status.write(f"⚙️ `{name}` → {json.dumps(args, default=str)}")

                            tool = st.session_state.mcp_tool_by_name[name]
                            res = run_async(tool.ainvoke(args))

                            # Try to detect chart data from tool result
                            parsed_chart = _try_parse_chart(res)
                            if parsed_chart:
                                chart_data = parsed_chart

                            st.session_state.mcp_history.append(
                                ToolMessage(
                                    tool_call_id=tc["id"],
                                    content=json.dumps(res, default=str),
                                )
                            )

                        status.update(
                            label="✅ Data retrieved", state="complete", expanded=False
                        )

                    # ── Final LLM response (stream) ────────────────────────────
                    stream = st.session_state.mcp_llm.stream(
                        st.session_state.mcp_history
                    )
                    for chunk in stream:
                        full_response += chunk.content or ""
                        message_placeholder.markdown(full_response + "▌")
                    message_placeholder.markdown(full_response)

                else:
                    # No tool calls — direct text response (stream)
                    stream = st.session_state.mcp_llm.stream(
                        st.session_state.mcp_history
                    )
                    for chunk in stream:
                        full_response += chunk.content or ""
                        message_placeholder.markdown(full_response + "▌")
                    message_placeholder.markdown(full_response)

                # Render chart if detected
                if chart_data:
                    render_chart(chart_data)

            # Save the final AI message
            ai_msg = AIMessage(content=full_response)
            # Attach chart data as a custom attribute for history rendering
            if chart_data:
                ai_msg._chart_data = chart_data
            st.session_state.mcp_history.append(ai_msg)

        except Exception as e:
            st.error(f"❌ An error occurred: {str(e)}")
            st.info("Try checking if the MCP server is running and accessible.")

        st.rerun()

    # ── Clear chat ─────────────────────────────────────────────────────────────
    # Count displayable messages (exclude system + tool messages)
    displayable = [
        m
        for m in st.session_state.mcp_history
        if isinstance(m, (HumanMessage, AIMessage)) and not (isinstance(m, AIMessage) and getattr(m, "tool_calls", None) and not m.content)
    ]
    if displayable:
        st.divider()
        if st.button(
            "🗑️ Clear Conversation History",
            type="secondary",
            width='stretch',
        ):
            st.session_state.mcp_history = [
                SystemMessage(content=_get_system_prompt())
            ]
            st.rerun()
