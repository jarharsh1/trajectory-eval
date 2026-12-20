"""Generate a small synthetic SQLite dataset with real LLM API calls.

Run: python generate_sales_data.py
Configure at least one *_API_KEY (HF_TOKEN for Hugging Face) and *_MODEL
pair in .env. The script sends only synthetic retail prompts, never DB contents.
Output: sales_demo.sqlite (relative to your working directory).
"""

import argparse
from collections import Counter
from contextlib import closing
from datetime import date
import json
import math
import os
from pathlib import Path
import sqlite3
import tempfile


PROVIDERS = [
    ("groq", "GROQ_API_KEY", "GROQ_MODEL", "https://api.groq.com/openai/v1"),
    ("nvidia", "NVIDIA_API_KEY", "NVIDIA_MODEL", "https://integrate.api.nvidia.com/v1"),
    ("huggingface", "HF_TOKEN", "HF_MODEL", "https://router.huggingface.co/v1"),
    ("openai", "OPENAI_API_KEY", "OPENAI_MODEL", "https://api.openai.com/v1"),
]

MONTHS = {"2025-09": (40, 60), "2025-10": (30, 39), "2025-11": (15, 29)}


def get_providers():
    from dotenv import load_dotenv
    from openai import OpenAI

    load_dotenv()
    clients = []
    for name, key_var, model_var, url in PROVIDERS:
        key, model = os.getenv(key_var), os.getenv(model_var)
        if key and model:
            clients.append((name, model, OpenAI(
                api_key=key, base_url=url, timeout=90, max_retries=0
            )))
        elif key or model:
            print(f"Skipping {name}: set both {key_var} and {model_var}.")
    if not clients:
        raise ValueError("Configure at least one provider key and model ID in .env.")
    return clients


def parse_json(content):
    if not isinstance(content, str):
        raise ValueError("Empty response.")
    content = content.strip()
    if content.startswith("```") and content.endswith("```"):
        content = content.split("\n", 1)[1].rsplit("```", 1)[0].strip()
    return json.loads(content)


def get_rows(payload, key, count):
    if not isinstance(payload, dict) or not isinstance(payload.get(key), list):
        raise ValueError(f"Expected a JSON object containing a '{key}' list.")
    rows = payload[key]
    if len(rows) != count or not all(isinstance(row, dict) for row in rows):
        raise ValueError(f"Expected exactly {count} {key} objects.")
    return rows


def validate_items(payload):
    items = []
    names = set()
    for i, row in enumerate(get_rows(payload, "items", 6), 1):
        name, category, price = row.get("item_name"), row.get("category"), row.get("reference_price")
        if not isinstance(name, str) or not name.strip() or not isinstance(category, str) or not category.strip():
            raise ValueError("Item name and category must be non-empty strings.")
        if name.strip().casefold() in names:
            raise ValueError("Product names must be unique.")
        if i == 1 and name.strip().casefold() != "toothpaste":
            raise ValueError("The first item must be Toothpaste.")
        if type(price) not in (int, float) or not math.isfinite(price) or not 0.5 <= price <= 150:
            raise ValueError("Reference prices must be finite numbers from 0.50 to 150 SAR.")
        names.add(name.strip().casefold())
        items.append({"item_id": i, "item_name": name.strip(),
                      "category": category.strip(), "reference_price": round(price, 2)})
    if len({i["category"].casefold() for i in items}) < 2:
        raise ValueError("Use at least two distinct categories.")
    return items


def validate_transactions(payload, month, items):
    prices = {item["item_id"]: item["reference_price"] for item in items}
    rows, counts, dates = [], Counter(), set()
    for row in get_rows(payload, "transactions", 18):
        item_id = row.get("item_id")
        day = row.get("transaction_date")
        quantity = row.get("quantity")
        price = row.get("unit_price")
        if type(item_id) is not int or item_id not in prices:
            raise ValueError("Transaction references a missing item.")
        if not isinstance(day, str) or date.fromisoformat(day).isoformat() != day or not day.startswith(month + "-"):
            raise ValueError("Transaction date must be in the requested month, YYYY-MM-DD.")
        if (item_id, day) in dates:
            raise ValueError("Use three distinct dates per item in each month.")
        if type(quantity) is not int or not 1 <= quantity <= 30:
            raise ValueError("Quantity must be an integer from 1 to 30.")
        if type(price) not in (int, float) or not math.isfinite(price):
            raise ValueError("Unit price must be a finite number.")
        price = round(price, 2)
        if not 0.9 * prices[item_id] - 0.005 <= price <= 1.1 * prices[item_id] + 0.005:
            raise ValueError("Price must be within 10% of the item's reference price.")
        counts[item_id] += 1
        dates.add((item_id, day))
        rows.append((item_id, day, quantity, price))
    if counts != Counter({item_id: 3 for item_id in prices}):
        raise ValueError("Each item must have exactly three transactions per month.")
    lo, hi = MONTHS[month]
    toothpaste_qty = sum(r[2] for r in rows if r[0] == 1)
    if not lo <= toothpaste_qty <= hi:
        raise ValueError(f"Toothpaste units must total between {lo} and {hi}.")
    return rows


def generate_batch(providers, stage, prompt, validate):
    """At most two requests per batch, trying the next provider if needed."""
    for attempt in range(2):
        name, model, client = providers[(stage + attempt) % len(providers)]
        print(f"Calling {name}: {model} (batch {stage + 1}, attempt {attempt + 1})")
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "Generate fictional retail data. Follow all constraints. Return only a JSON object; no explanations or markdown."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.4,
                max_tokens=2200,
            )
            if response.usage:
                print("  Tokens:", response.usage.total_tokens)
            content = response.choices[0].message.content
            return validate(parse_json(content))
        except (ValueError, TypeError, KeyError, IndexError) as exc:
            print(f"  Invalid batch: {type(exc).__name__}.")
            # Repair guidance without passing back the entire model response.
            prompt += "\nThe previous response was invalid. Recheck every requested constraint."
        except Exception as exc:
            # Do not log request headers, credentials or error bodies.
            print(f"  Request failed: {type(exc).__name__}.")
    raise RuntimeError(f"Batch {stage + 1} failed after two attempts. No database was written.")


def write_database(path, items, transactions):
    path = Path(path)
    if path.exists():
        raise FileExistsError(f"{path} already exists. Use a new --output path.")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_path = tempfile.mkstemp(suffix=".sqlite", dir=path.parent)
    os.close(fd)
    try:
        with closing(sqlite3.connect(temp_path)) as conn, conn:
            conn.execute("PRAGMA foreign_keys = ON")
            conn.executescript("""
                CREATE TABLE items (
                    item_id INTEGER PRIMARY KEY,
                    item_name TEXT NOT NULL UNIQUE,
                    category TEXT NOT NULL
                );
                CREATE TABLE transactions (
                    transaction_id INTEGER PRIMARY KEY,
                    item_id INTEGER NOT NULL REFERENCES items(item_id),
                    transaction_date TEXT NOT NULL,
                    quantity INTEGER NOT NULL CHECK(quantity > 0),
                    unit_price REAL NOT NULL CHECK(unit_price > 0)
                );
            """)
            conn.executemany("INSERT INTO items VALUES (?, ?, ?)", [
                (i["item_id"], i["item_name"], i["category"]) for i in items
            ])
            conn.executemany("INSERT INTO transactions VALUES (?, ?, ?, ?, ?)", [
                (i, *row) for i, row in enumerate(transactions, 1)
            ])
            if conn.execute("PRAGMA foreign_key_check").fetchall():
                raise ValueError("Foreign-key check failed.")
            print("Items:", conn.execute("SELECT COUNT(*) FROM items").fetchone()[0])
            print("Transactions:", conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0])
            print("Toothpaste units by month:")
            for row in conn.execute("""
                SELECT substr(transaction_date, 1, 7), SUM(quantity)
                FROM transactions
                WHERE item_id = 1
                GROUP BY 1 ORDER BY 1
            """):
                print(" ", *row)
        if path.exists():
            raise FileExistsError(f"{path} already exists.")
        os.replace(temp_path, path)
        print("Created:", path.resolve())
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="sales_demo.sqlite")
    args = parser.parse_args()
    if Path(args.output).exists():
        raise FileExistsError(f"{args.output} already exists; use a new --output path.")

    providers = get_providers()
    items = generate_batch(providers, 0, """
        Create exactly 6 different generic retail products for a fictional
        Saudi retailer. Product 1 must be named Toothpaste. Other products
        should cover at least two different categories. Use realistic SAR
        reference prices from 0.50 to 150.00. Avoid real business names.
        Format: {"items": [{"item_name": "...", "category": "...",
                            "reference_price": 10.00}]}
        Return exactly six objects.
    """, validate_items)

    transactions = []
    for stage, (month, (lo, hi)) in enumerate(MONTHS.items(), 1):
        prompt = f"""
        Create exactly 18 fictional sales transactions for {month}.
        The fixed catalogue is: {json.dumps(items, ensure_ascii=False)}
        Produce exactly three transactions for each of the six item IDs,
        on three distinct valid dates in {month}.
        Quantity must be an integer between 1 and 30. Item 1 (Toothpaste)
        must total {lo} to {hi} units across its three transactions.
        Vary timing and quantities realistically. Unit prices in SAR must
        be within 10% of reference prices, to two decimals.
        Do not invent products, item IDs, or extra fields.
        Format: {{"transactions":[{{"item_id":1,
          "transaction_date":"{month}-01","quantity":5,"unit_price":10.50}}]}}
        Return exactly 18 objects.
        """
        rows = generate_batch(providers, stage, prompt,
                              lambda payload: validate_transactions(payload, month, items))
        transactions.extend(rows)

    write_database(args.output, items, transactions)


if __name__ == "__main__":
    main()
