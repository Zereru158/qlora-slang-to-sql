import json
import os
import random
import re
import sqlite3
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "data" / "schema.sql"
TRAIN_PATH = ROOT / "data" / "train.jsonl"
EVAL_PATH = ROOT / "data" / "eval_20.jsonl"

SLANG_GUIDE = """
Domain slang mappings to use naturally in Polish and mixed PL/EN prompts:
- "martwe konta" / "uśpieni klienci" = customers with last_active_at older than 90 days (e.g. date('now', '-90 days'))
- "porzucone koszyki" / "niedokończone zamówienia" = orders with status = 'abandoned'
- "paczki w plecy" / "opóźnione przesyłki" = shipments with status = 'delayed' or (delivered_date IS NULL AND promised_date < date('now'))
- "zwroty" = shipments with status = 'returned'
- "przeterminowane faktury" / "niezapłacone po terminie" = invoices where paid_at IS NULL AND due_date < date('now')
- "grubasy" / "duże zamówienia" / "top koszyki" = orders ordered by total_net DESC
- "czarna lista" = customers with tier = 'blocked'
"""


def build_sqlite_conn(schema_sql: str) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(schema_sql)
    return conn


def clean_sql(raw: str) -> str:
    text = re.sub(r"^```(?:sql)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", text).strip().rstrip(";") + ";"


def is_executable_select(conn: sqlite3.Connection, sql: str) -> bool:
    if not sql.lower().startswith("select"):
        return False
    try:
        conn.execute(sql).fetchall()
        return True
    except sqlite3.Error:
        return False


def fetch_batch(client: OpenAI, schema_sql: str, count: int, seed_hint: str) -> list[dict]:
    prompt = f"""Generate {count} distinct realistic Polish/English logistics & e-commerce slang questions paired with valid SQLite SELECT queries for this exact schema:

{schema_sql}

{SLANG_GUIDE}

Focus on: {seed_hint}

Return a JSON object with a single key "samples" containing a list of objects:
{{"question": "...", "sql": "SELECT ..."}}

Rules:
- Only valid SQLite SELECT queries using exact table/column names from the schema.
- Vary complexity: simple filters, JOINs, GROUP BY, aggregations, ORDER BY, LIMIT, date math.
- Write questions like a rushed ops person typing fast on Slack: all lowercase, no periods or commas, often missing Polish diacritics (e.g. "pokaz", "ktore", "faktury po terminie", "ile martwych kont", "top 5 zamowien dpd", "wyciagnij porzucone koszyki pow 1000").
- NEVER use polite or textbook phrasing like "Pokaż mi wszystkie..." or "Proszę podać...". Keep them raw, short, and messy."""

    resp = client.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0.8,
    )
    payload = json.loads(resp.choices[0].message.content)
    return payload.get("samples", [])


def main() -> None:
    load_dotenv(ROOT / ".env")
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise RuntimeError("Missing DEEPSEEK_API_KEY in .env or environment")

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn = build_sqlite_conn(schema_sql)
    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")

    batches = [
        (50, "martwe konta, uspnieni klienci, ostatnia aktywnosc"),
        (50, "klienci vip, czarna lista, zablokowane firmy, ilu klientow"),
        (50, "porzucone koszyki, anulowane zamowienia, drafty"),
        (50, "top zamowienia, sumy netto, najwieksze koszyki, srednia wartosc"),
        (50, "opoznione paczki, kurier dpd dhl inpost ups, zwroty"),
        (50, "paczki w drodze, dostarczone na czas vs po terminie"),
        (50, "przeterminowane faktury, niezaplacone fv, kwoty brutto"),
        (50, "laczenie 2-3 tabel, klienci i ich faktury lub paczki"),
    ]

    seen_questions = set()
    valid_rows = []

    for count, hint in batches:
        for row in fetch_batch(client, schema_sql, count, hint):
            q = str(row.get("question", "")).strip()
            sql = clean_sql(str(row.get("sql", "")))
            key = q.lower()
            if not q or key in seen_questions:
                continue
            if not is_executable_select(conn, sql):
                continue
            seen_questions.add(key)
            valid_rows.append({"question": q, "sql": sql})

    if len(valid_rows) < 40:
        raise RuntimeError(f"Only {len(valid_rows)} valid rows generated; expected at least 40.")

    random.Random(42).shuffle(valid_rows)
    eval_rows = valid_rows[:20]
    train_rows = valid_rows[20:]

    for path, rows in [(TRAIN_PATH, train_rows), (EVAL_PATH, eval_rows)]:
        with path.open("w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(f"Saved {len(train_rows)} train rows -> {TRAIN_PATH.name}")
    print(f"Saved {len(eval_rows)} eval rows -> {EVAL_PATH.name}")


if __name__ == "__main__":
    main()
