import json
import os
import random
import re
import sqlite3
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parent.parent
schema_sql = (ROOT / "data" / "schema.sql").read_text(encoding="utf-8")

load_dotenv(ROOT / ".env")
client = OpenAI(api_key=os.environ["DEEPSEEK_API_KEY"], base_url="https://api.deepseek.com")

conn = sqlite3.connect(":memory:")
conn.executescript(schema_sql)

topics = [
    "martwe konta, uspnieni klienci (>90 dni), czarna lista, vip",
    "porzucone koszyki, anulowane zamowienia, top koszyki, sumy netto",
    "opoznione paczki dpd dhl inpost ups, zwroty, paczki w drodze",
    "przeterminowane faktury, niezaplacone fv, laczenie tabel",
]

seen = set()
rows = []

for topic in topics:
    prompt = (
        f"Schema:\n{schema_sql}\n\n"
        f"Give me 80 pairs of casual Polish Slack-style questions and SQLite SELECT queries.\n"
        f"Topic: {topic}.\n"
        f"Slang: martwe konta = inactive >90 days, porzucone koszyki = abandoned orders, "
        f"paczki w plecy = delayed shipments, czarna lista = blocked, grubasy = highest total_net.\n"
        f"Questions must be all lowercase, no punctuation, rushed style (e.g. 'ile mamy martwych kont').\n"
        f'Return JSON: {{"samples": [{{"question": "...", "sql": "SELECT ..."}}]}}'
    )
    resp = client.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0.8,
    )
    for item in json.loads(resp.choices[0].message.content).get("samples", []):
        q = str(item.get("question", "")).strip()
        sql = re.sub(r"^```(?:sql)?\s*|\s*```$", "", str(item.get("sql", "")).strip(), flags=re.I)
        sql = re.sub(r"\s+", " ", sql).strip().rstrip(";") + ";"
        if not q or q.lower() in seen or not sql.lower().startswith("select"):
            continue
        try:
            conn.execute(sql).fetchall()
        except sqlite3.Error:
            continue
        seen.add(q.lower())
        rows.append({"question": q, "sql": sql})

random.Random(42).shuffle(rows)
(ROOT / "data" / "eval_20.jsonl").write_text(
    "\n".join(json.dumps(r, ensure_ascii=False) for r in rows[:20]) + "\n", encoding="utf-8"
)
(ROOT / "data" / "train.jsonl").write_text(
    "\n".join(json.dumps(r, ensure_ascii=False) for r in rows[20:]) + "\n", encoding="utf-8"
)
print(f"done: {len(rows[20:])} train, 20 eval")
