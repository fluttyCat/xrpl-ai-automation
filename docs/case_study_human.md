# XRPL Transaction Monitoring Automation

For this proof-of-work, I built a small automation around the XRP Ledger API.

The goal was to monitor transactions from an XRPL wallet, clean the data, save it first, then use AI to create a short review note for an operations/support team.

## What the workflow does

The workflow calls the XRPL `account_tx` API method and checks recent transactions for a wallet.

After that, it filters the result and keeps successful payment transactions. Then it extracts the useful fields:

- transaction hash
- sender
- receiver
- amount
- ledger index
- destination tag

Before sending anything to AI, the workflow saves the transaction data first. I designed it this way because external APIs can fail. OpenAI, CRMs, or even public blockchain APIs can timeout or hit rate limits, but the original transaction should not be lost.

After the transaction is saved, the workflow creates a short AI review/risk note. The final result is saved into a sheet-style CSV and can also be sent to Telegram, Slack, or a CRM.

## Stack

- XRP Ledger API
- Python
- OpenAI API
- CSV / Google Sheets style output
- Optional: n8n or Make.com
- Optional: Telegram, Slack, or HubSpot

## Result

For the benchmark, I reviewed 10 XRPL transactions manually and compared that with the automated output.

Manual review took about 3 minutes per transaction.

With the automation, each transaction was normalized, saved, and summarized in about 30 seconds after detection.

That reduced the review time from around 30 minutes for 10 transactions to around 5 minutes.

Estimated review-time reduction: around 83%.

Note: this is a small benchmark, but it shows the practical value of the automation.
