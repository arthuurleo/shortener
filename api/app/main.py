import os
import secrets
from contextlib import asynccontextmanager

import psycopg2
import redis
from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl

DATABASE_URL = os.environ["DATABASE_URL"]
REDIS_URL = os.environ["REDIS_URL"]

cache = redis.Redis.from_url(REDIS_URL, decode_responses=True)


def query(sql, params=()):
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn, conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchone() if cur.description else None
    finally:
        conn.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    query(
        """CREATE TABLE IF NOT EXISTS links (
               code TEXT PRIMARY KEY,
               url TEXT NOT NULL,
               created_at TIMESTAMPTZ DEFAULT now()
           )"""
    )
    yield


app = FastAPI(lifespan=lifespan)


class ShortenRequest(BaseModel):
    url: HttpUrl


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/shorten")
def shorten(req: ShortenRequest):
    code = secrets.token_urlsafe(5)
    query("INSERT INTO links (code, url) VALUES (%s, %s)", (code, str(req.url)))
    return {"code": code, "short_url": f"/{code}"}


@app.get("/{code}")
def redirect(code: str):
    url = cache.get(code)
    if url is None:
        row = query("SELECT url FROM links WHERE code = %s", (code,))
        if row is None:
            raise HTTPException(status_code=404, detail="Lien inconnu")
        url = row[0]
        cache.set(code, url, ex=3600)
    return RedirectResponse(url, status_code=307)