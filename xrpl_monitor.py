import csv
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
from dotenv import load_dotenv

try:
    from openai import OpenAI
except Exception:
    OpenAI = None


load_dotenv()

XRPL_RPC_URL = os.getenv("XRPL_RPC_URL", "https://s1.ripple.com:51234/")
XRPL_ACCOUNT = os.getenv("XRPL_ACCOUNT", "")
XRPL_LIMIT = int(os.getenv("XRPL_LIMIT", "20"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)

PROCESSED_CSV = OUTPUT_DIR / "processed_transactions.csv"
DEAD_LETTER_CSV = OUTPUT_DIR / "dead_letter.csv"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_csv_row(path: Path, fieldnames: List[str], row: Dict[str, Any]) -> None:
    exists = path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not exists:
            writer.writeheader()
        writer.writerow(row)


def dead_letter(stage: str, error: str, payload: Optional[Dict[str, Any]] = None) -> None:
    write_csv_row(
        DEAD_LETTER_CSV,
        ["created_at", "stage", "error", "payload"],
        {
            "created_at": now_iso(),
            "stage": stage,
            "error": error,
            "payload": json.dumps(payload or {}, ensure_ascii=False),
        },
    )


def request_with_retry(url: str, payload: Dict[str, Any], retries: int = 3, timeout: int = 20) -> Dict[str, Any]:
    """
    Production-style pattern:
    - Retry temporary failures
    - Backoff between retries
    - Save permanent failures to dead_letter.csv
    """
    last_error = ""

    for attempt in range(1, retries + 1):
        try:
            response = requests.post(url, json=payload, timeout=timeout)

            if response.status_code == 429:
                wait_seconds = 30 * attempt
                last_error = f"Rate limited: HTTP 429. Waiting {wait_seconds}s."
                print(last_error)
                time.sleep(wait_seconds)
                continue

            if response.status_code >= 500:
                wait_seconds = 5 * attempt
                last_error = f"Server error HTTP {response.status_code}. Waiting {wait_seconds}s."
                print(last_error)
                time.sleep(wait_seconds)
                continue

            response.raise_for_status()
            data = response.json()

            if "error" in data:
                raise RuntimeError(json.dumps(data["error"]))

            return data

        except Exception as e:
            last_error = str(e)
            print(f"[Attempt {attempt}/{retries}] API error: {last_error}")
            time.sleep(3 * attempt)

    dead_letter("xrpl_api", last_error, payload)
    raise RuntimeError(f"XRPL API failed after retries: {last_error}")


def fetch_account_transactions(account: str) -> List[Dict[str, Any]]:
    payload = {
        "method": "account_tx",
        "params": [
            {
                "account": account,
                "ledger_index_min": -1,
                "ledger_index_max": -1,
                "binary": False,
                "limit": XRPL_LIMIT,
                "forward": False,
                "api_version": 2,
            }
        ],
    }

    data = request_with_retry(XRPL_RPC_URL, payload)
    result = data.get("result", {})
    transactions = result.get("transactions", [])
    return transactions


def drops_to_xrp(drops: str) -> str:
    try:
        return str(int(drops) / 1_000_000)
    except Exception:
        return str(drops)


def normalize_payment(item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Handles account_tx API v2 format where transaction is usually in tx_json.
    Keeps only successful Payment transactions.
    """
    tx = item.get("tx_json") or item.get("tx") or {}
    meta = item.get("meta") or item.get("metaData") or {}

    if tx.get("TransactionType") != "Payment":
        return None

    # Only keep validated/successful transactions when the fields exist.
    if item.get("validated") is False:
        return None

    result = meta.get("TransactionResult")
    if result and result != "tesSUCCESS":
        return None

    amount = tx.get("Amount")
    amount_display = ""

    if isinstance(amount, str):
        amount_display = f"{drops_to_xrp(amount)} XRP"
    elif isinstance(amount, dict):
        amount_display = f"{amount.get('value')} {amount.get('currency')}"
    else:
        amount_display = str(amount)

    return {
        "tx_hash": tx.get("hash", ""),
        "sender": tx.get("Account", ""),
        "receiver": tx.get("Destination", ""),
        "amount": amount_display,
        "destination_tag": tx.get("DestinationTag", ""),
        "ledger_index": tx.get("ledger_index", item.get("ledger_index", "")),
        "status": "PENDING_AI_REVIEW",
        "raw_json": json.dumps(item, ensure_ascii=False),
    }


def create_local_summary(tx: Dict[str, Any]) -> str:
    return (
        f"Payment detected from {tx['sender']} to {tx['receiver']} "
        f"for {tx['amount']}. Ledger index: {tx['ledger_index']}. "
        f"Risk note: basic review required for destination tag and repeated sender behavior."
    )


def create_ai_summary(tx: Dict[str, Any]) -> str:
    if not OPENAI_API_KEY or OpenAI is None:
        return create_local_summary(tx)

    try:
        client = OpenAI(api_key=OPENAI_API_KEY)
        prompt = f"""
You are helping an operations team review XRP Ledger payments.

Create a short, practical transaction review summary.
Do not claim fraud. Only mention what should be checked.

Transaction:
hash: {tx['tx_hash']}
sender: {tx['sender']}
receiver: {tx['receiver']}
amount: {tx['amount']}
destination_tag: {tx['destination_tag']}
ledger_index: {tx['ledger_index']}

Output format:
Summary:
Risk/Review Note:
Next Action:
"""

        response = client.responses.create(
            model=OPENAI_MODEL,
            input=prompt,
        )

        return getattr(response, "output_text", str(response))

    except Exception as e:
        dead_letter("openai_summary", str(e), tx)
        return create_local_summary(tx)


def save_processed_transaction(tx: Dict[str, Any], ai_summary: str) -> None:
    write_csv_row(
        PROCESSED_CSV,
        [
            "processed_at",
            "tx_hash",
            "sender",
            "receiver",
            "amount",
            "destination_tag",
            "ledger_index",
            "status",
            "ai_summary",
        ],
        {
            "processed_at": now_iso(),
            "tx_hash": tx["tx_hash"],
            "sender": tx["sender"],
            "receiver": tx["receiver"],
            "amount": tx["amount"],
            "destination_tag": tx["destination_tag"],
            "ledger_index": tx["ledger_index"],
            "status": "COMPLETED",
            "ai_summary": ai_summary,
        },
    )


def main() -> None:
    if not XRPL_ACCOUNT:
        raise ValueError("XRPL_ACCOUNT is missing. Add it to .env")

    print(f"Fetching recent XRPL transactions for: {XRPL_ACCOUNT}")
    transactions = fetch_account_transactions(XRPL_ACCOUNT)

    payments = []
    for item in transactions:
        normalized = normalize_payment(item)
        if normalized:
            payments.append(normalized)

    if not payments:
        print("No successful Payment transactions found in the latest result.")
        return

    print(f"Found {len(payments)} successful payment transaction(s).")

    for tx in payments:
        # Important architecture decision:
        # In production, save raw transaction before slow AI/CRM work.
        summary = create_ai_summary(tx)
        save_processed_transaction(tx, summary)
        print(f"Saved: {tx['tx_hash']}")

    print(f"Done. Check: {PROCESSED_CSV}")


if __name__ == "__main__":
    main()
