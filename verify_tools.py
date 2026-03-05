
import asyncio
import sys
import os

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), ".")))

from backend.app.database import engine, Base, AsyncSessionLocal
from backend.app.routers.ai_agent import execute_tool
from sqlalchemy import text, select
from backend.app.models import User

async def verify():
    print("🚀 Starting Tool Verification...")
    
    async with AsyncSessionLocal() as db:
        # 1. Get a test user (or create one)
        result = await db.execute(select(User).limit(1))
        user = result.scalar()
        if not user:
            print("❌ No user found in database. Please register a user first.")
            return
            
        user_id = user.id
        print(f"👤 Testing with user: {user.email} (ID: {user_id})")

        # 2. Test 'set_salary' tool
        print("\n🛠️ Testing 'set_salary'...")
        args_salary = {"month": "03", "year": "2026", "amount": "75000"}
        res, chart = await execute_tool("set_salary", args_salary, db, user_id)
        print(f"Result: {res}")
        if "75,000" in res:
            print("✅ 'set_salary' works!")
        else:
            print("❌ 'set_salary' failed validation.")

        # 3. Test 'add_expense' tool
        print("\n🛠️ Testing 'add_expense'...")
        args_exp = {
            "date": "2026-03-04",
            "amount": "1500",
            "category": "food",
            "note": "Verification Test"
        }
        res, chart = await execute_tool("add_expense", args_exp, db, user_id)
        print(f"Result: {res}")
        if "✅ Expense added" in res:
            print("✅ 'add_expense' works!")
        else:
            print("❌ 'add_expense' failed validation.")

        # 4. Test 'get_monthly_summary'
        print("\n🛠️ Testing 'get_monthly_summary'...")
        res, chart = await execute_tool("get_monthly_summary", {"year": "2026"}, db, user_id)
        print(f"Result (first 100 chars): {res[:100]}...")
        if "Monthly Spending" in res:
            print("✅ 'get_monthly_summary' works!")

    print("\n🏁 Verification Complete.")

if __name__ == "__main__":
    asyncio.run(verify())
