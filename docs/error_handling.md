# Error Handling Architecture

The most important rule in this workflow is:

**Save the data before calling AI or CRM tools.**

External APIs can fail. OpenAI can timeout. HubSpot or another CRM can reject a request. Public XRPL APIs can also hit rate limits.

To avoid data loss, the workflow first saves the raw transaction with `status = PENDING`.

## Logic

1. Fetch or receive transaction data from XRPL.
2. Validate the transaction shape.
3. Save the transaction with `status = PENDING`.
4. Send the transaction to AI for summary/risk note.
5. Send or update the result in the final destination.
6. Mark the transaction as `COMPLETED`.
7. If timeout happens, retry with delay.
8. If rate limit happens, wait longer and retry.
9. If the item still fails, move it to the dead-letter file/table and send an alert.

## Why this prevents data loss

The transaction is saved before the slow and risky steps.

So even if OpenAI, HubSpot, or another API fails, the transaction hash and raw data are still stored and can be retried later.
