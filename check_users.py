import asyncio
import psycopg
import os
from dotenv import load_dotenv

load_dotenv()

async def check():
    raw_url = os.environ.get('DATABASE_URL')
    if not raw_url:
        print("DATABASE_URL not found")
        return
    
    # Clean for psycopg
    db_url = raw_url.replace('postgresql+asyncpg://', 'postgresql://')
    
    try:
        conn = await psycopg.AsyncConnection.connect(db_url)
        async with conn.cursor() as cur:
            await cur.execute('SELECT id, email FROM users')
            rows = await cur.fetchall()
            print(f"Users found: {rows}")
        await conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(check())
