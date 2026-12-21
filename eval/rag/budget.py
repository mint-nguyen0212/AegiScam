"""One local ledger for all runs, including the independent RAGAS environment."""

import asyncio
import hashlib
import json
import os
import sqlite3
import time
from decimal import Decimal
from pathlib import Path

import httpx
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".rag-cache"
GEN = "google/gemini-3.1-flash-lite"
JUDGE = "mistralai/mistral-small-3.2-24b-instruct"
RATES = {GEN: ("0.25", "1.50"), JUDGE: ("0.075", "0.20")}


def secret(name):
    value = os.getenv(name) or dotenv_values(ROOT / "backend/.env", interpolate=False).get(name)
    if not value:
        raise RuntimeError("Missing " + name)
    return value


class BudgetStop(RuntimeError):
    pass


class Ledger:
    def __init__(self, path=CACHE / "ledger.sqlite"):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, timeout=10)
        self.db.execute("""CREATE TABLE IF NOT EXISTS calls(
            id INTEGER PRIMARY KEY, hash TEXT, model TEXT, usd INTEGER, status TEXT,
            inputs INTEGER, outputs INTEGER, ms INTEGER, result TEXT)""")
        cap = min(Decimal("2.70"), Decimal(os.getenv("RAG_EXPERIMENT_BUDGET_USD", "3")))
        self.limit = int(cap * 10**9)
        self.events = []
        self.next_request = 0.0

    def total(self):
        return self.db.execute("SELECT coalesce(sum(usd),0) FROM calls").fetchone()[0]

    def reserve(self, key, model, amount):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row = self.db.execute(
                "SELECT id,result,inputs,outputs,usd FROM calls WHERE hash=? AND status='ok'",
                (key,),
            ).fetchone()
            if row:
                self.events.append(
                    dict(
                        id=row[0],
                        model=model,
                        cached=True,
                        inputs=row[2],
                        outputs=row[3],
                        cost_nano=row[4],
                    )
                )
                return None, row[1]
            if self.total() + amount > self.limit:
                raise BudgetStop("OpenRouter safety stop")
            cur = self.db.execute(
                "INSERT INTO calls(hash,model,usd,status) VALUES(?,?,?,'held')",
                (key, model, amount),
            )
            return cur.lastrowid, None

    async def complete(self, messages, model=GEN, structured=False, replicate=0):
        inp, out = map(Decimal, RATES[model])
        limit = 1536 if structured else 512
        body = dict(
            model=model,
            messages=messages,
            max_tokens=limit,
            temperature=0 if structured else 0.2,
            provider=dict(
                zdr=True,
                data_collection="deny",
                require_parameters=True,
                max_price=dict(prompt=float(inp), completion=float(out)),
            ),
        )
        if structured:
            body["response_format"] = {"type": "json_object"}
        payload = json.dumps(body, ensure_ascii=False, sort_keys=True).encode()
        key = hashlib.sha256(payload + str(replicate).encode()).hexdigest()
        # Upper estimate: one input token per byte plus chat framing. Reserve before each POST.
        amount = int(((len(payload) + 4096) * inp + limit * out) * 1100)
        token = secret("OPENROUTER_API_KEY")
        for attempt in range(2):
            ident, cached = self.reserve(key, model, amount)
            if cached is not None:
                return cached
            if structured:
                await asyncio.sleep(max(0, self.next_request - time.perf_counter()))
            start = time.perf_counter()
            status = "unknown"
            cost = amount
            inputs = outputs = result = None
            try:
                async with httpx.AsyncClient(timeout=60) as client:
                    response = await client.post(
                        "https://openrouter.ai/api/v1/chat/completions",
                        headers={
                            "Authorization": "Bearer " + token,
                            "Content-Type": "application/json",
                        },
                        content=payload,
                    )
                status = str(response.status_code)
                response.raise_for_status()
                obj = response.json()
                usage = obj["usage"]
                inputs, outputs = usage["prompt_tokens"], usage["completion_tokens"]
                if usage.get("cost") is not None:
                    cost = max(
                        0,
                        int(
                            (Decimal(str(usage["cost"])) * 10**9).to_integral_value(
                                rounding="ROUND_CEILING"
                            )
                        ),
                    )
                if cost > amount:
                    raise BudgetStop("pricing changed")
                result = obj["choices"][0]["message"]["content"]
                if not result or obj["choices"][0]["finish_reason"] != "stop":
                    raise ValueError("incomplete response")
                if structured:
                    json.loads(result)
                status = "ok"
                return result
            except httpx.HTTPStatusError as exc:
                if attempt or (exc.response.status_code < 500 and exc.response.status_code != 429):
                    raise
            except (httpx.TransportError, ValueError):
                if attempt:
                    raise
            finally:
                if structured:
                    self.next_request = time.perf_counter() + (15 if status == "429" else 2)
                ms = round(1000 * (time.perf_counter() - start))
                with self.db:
                    self.db.execute(
                        "UPDATE calls SET status=?,usd=?,inputs=?,outputs=?,ms=?,"
                        "result=? WHERE id=?",
                        (
                            status,
                            cost,
                            inputs,
                            outputs,
                            ms,
                            result if status == "ok" else None,
                            ident,
                        ),
                    )
                self.events.append(
                    dict(
                        id=ident,
                        model=model,
                        status=status,
                        inputs=inputs,
                        outputs=outputs,
                        ms=ms,
                        cost_nano=cost,
                        cached=False,
                    )
                )
            await asyncio.sleep(1)
