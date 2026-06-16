# Loom Walkthrough Script

Hi Shem, this is my proof-of-work walkthrough.

I built a small XRPL transaction monitoring automation. The goal is to monitor XRP Ledger payments, save the important data, and use AI to create a short review note for an operations or support team.

Here is the workflow. It calls the XRPL API using the `account_tx` method and checks recent transactions for a wallet.

After receiving the response, the system filters successful payment transactions and extracts the fields I need: transaction hash, sender, receiver, amount, ledger index, and destination tag.

The important part is that the transaction is saved before the AI step. I designed it this way because external APIs can fail. If OpenAI or a CRM times out, I still have the original transaction stored and can retry it.

For error handling, I added retry logic for timeout and server errors. Rate-limit errors wait longer before retrying. If an item still fails, it is saved into a dead-letter file so it can be reviewed or retried later.

For the timeout scenario, I would not keep OpenAI inside the original webhook request. The webhook should save the lead first, return 200 quickly, and then run OpenAI scoring in a background job or queue.

That is the full system design.
