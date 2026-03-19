from fastapi import FastAPI, HTTPException
import httpx
import os
import sqlite3
from datetime import datetime

app = FastAPI(title="Currency Converter API")


def init_db():
    conn = sqlite3.connect("conversions.db")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS conversions (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            from_cur  TEXT NOT NULL,
            to_cur    TEXT NOT NULL,
            amount    REAL NOT NULL,
            result    REAL NOT NULL,
            timestamp TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


init_db()


@app.get("/health")
def health_check():
    return {"status": "ok", "version": "1.0.0"}


@app.get("/convert")
async def convert(from_c: str, to_c: str, amount: float):
    api_key = os.getenv("EXCHANGE_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=500,
            detail="API key not configured"
        )
    url = (
        f"https://v6.exchangerate-api.com/v6/{api_key}"
        f"/pair/{from_c.upper()}/{to_c.upper()}/{amount}"
    )
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, timeout=10.0)
    if resp.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail="Exchange rate service unavailable"
        )
    result = round(resp.json()["conversion_result"], 4)
    conn = sqlite3.connect("conversions.db")
    conn.execute(
        "INSERT INTO conversions VALUES (NULL,?,?,?,?,?)",
        (from_c.upper(), to_c.upper(), amount,
         result, datetime.utcnow().isoformat())
    )
    conn.commit()
    conn.close()
    return {
        "from": from_c.upper(),
        "to": to_c.upper(),
        "amount": amount,
        "result": result
    }


@app.get("/history")
def get_history(limit: int = 10):
    conn = sqlite3.connect("conversions.db")
    rows = conn.execute(
        "SELECT * FROM conversions ORDER BY id DESC LIMIT ?",
        (limit,)
    ).fetchall()
    conn.close()
    return [
        {"id": r[0], "from": r[1], "to": r[2],
         "amount": r[3], "result": r[4], "at": r[5]}
        for r in rows
    ]
