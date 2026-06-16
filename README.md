# XRPL Transaction Monitoring & AI Risk Automation
# XRPL Transaction Monitoring & AI Risk Automation

This is a small project built for an AI Automation Specialist evaluation.

The project monitors XRP Ledger transactions, filters successful payment transactions, saves the important data, and optionally creates a short AI review/risk summary.

## What this project does

1. Fetches recent transactions from an XRPL account.
2. Filters successful `Payment` transactions.
3. Extracts useful fields like:

   * transaction hash
   * sender
   * receiver
   * amount
   * destination tag
   * ledger index
4. Saves processed transactions into a CSV file.
5. Optionally uses OpenAI to create a short transaction review note.
6. Includes retry/error-handling logic to avoid losing data when APIs fail.

## Stack

* Python
* XRP Ledger API
* XRPL Testnet
* OpenAI API optional
* CSV output
* Retry + dead-letter error handling pattern

## Project structure

```text
.
├── xrpl_monitor.py
├── send_test_payment.py
├── requirements.txt
├── .env.example
├── output/
│   ├── processed_transactions.csv
│   └── dead_letter.csv
├── docs/
│   ├── case_study_human.md
│   ├── error_handling.md
│   ├── timeout_fix.md
│   └── loom_script.md
└── diagrams/
    ├── error_handling.mmd
    └── timeout_fix.mmd
```

## Requirements

* Python 3.10+
* A funded XRPL Testnet wallet
* Optional OpenAI API key

## Setup

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
pip install xrpl-py
```

Create your environment file:

```bash
cp .env.example .env
```

Open `.env` and update the values:

```env
XRPL_ACCOUNT=your_testnet_wallet_address
XRPL_RPC_URL=https://s.altnet.rippletest.net:51234/

XRPL_SECRET=your_testnet_secret
XRPL_RECEIVER=another_testnet_wallet_address

OPENAI_API_KEY=
OPENAI_MODEL=gpt-4.1-mini
XRPL_LIMIT=50
```

Important:

Do not commit or share your `.env` file.
The `XRPL_SECRET` should stay private, even on Testnet.

## How to create Testnet wallets

Use the official XRPL Testnet faucet and create two wallets:

1. Sender wallet
2. Receiver wallet

Put the sender address in:

```env
XRPL_ACCOUNT=
```

Put the sender secret in:

```env
XRPL_SECRET=
```

Put the receiver address in:

```env
XRPL_RECEIVER=
```

## Send a test payment

Run:

```bash
python3 send_test_payment.py
```

If successful, you should see a transaction hash and a `tesSUCCESS` result.

## Monitor transactions

After sending a test payment, run:

```bash
python3 xrpl_monitor.py
```

Expected output:

```text
Fetching recent XRPL transactions for: r...
Found 1 successful payment transaction(s).
Saved: ...
Done. Check: output/processed_transactions.csv
```

## Check the result

Open the processed transactions file:

```bash
cat output/processed_transactions.csv
```

Or open it normally:

```bash
open output/processed_transactions.csv
```

## Output files

### Processed transactions

```text
output/processed_transactions.csv
```

Contains successfully processed XRPL payment transactions.

### Dead-letter file

```text
output/dead_letter.csv
```

Contains failed API calls or failed AI summary attempts after retries.

This is used to prevent silent data loss.

## Error handling design

The workflow follows this rule:

```text
Save data first, then process with AI or external tools.
```

This means if OpenAI, a CRM, or another API fails, the original transaction data is still stored and can be retried.

Main failure paths:

```text
XRPL API timeout → retry with backoff
Rate limit → wait and retry
Invalid response → save to dead-letter file
OpenAI failure → save fallback summary + log error
```

## Common issues

### `No successful Payment transactions found`

This means the wallet has no recent successful payment transactions.

Fix:

```bash
python3 send_test_payment.py
python3 xrpl_monitor.py
```

### `ModuleNotFoundError: No module named 'xrpl'`

Install the XRPL Python package:

```bash
pip install xrpl-py
```

### `actNotFound: Account not found`

This usually means:

* the wallet is not funded
* you are using Mainnet RPC with a Testnet wallet
* the secret does not belong to the address

Use this Testnet RPC:

```env
XRPL_RPC_URL=https://s.altnet.rippletest.net:51234/
```

## Proof-of-work checklist

For evaluation, useful screenshots are:

1. Terminal output from `send_test_payment.py`
2. Terminal output from `xrpl_monitor.py`
3. `output/processed_transactions.csv`
4. `docs/error_handling.md`
5. `docs/timeout_fix.md`
6. Diagrams from the `diagrams/` folder

## Notes

The OpenAI API key is optional.

If `OPENAI_API_KEY` is empty, the script creates a local fallback summary instead of calling OpenAI. This makes the project runnable even without an OpenAI key.
