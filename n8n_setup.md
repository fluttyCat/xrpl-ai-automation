# n8n Workflow Setup

Use this if you want visual screenshots instead of only Python code.

## Nodes

### 1. Manual Trigger or Schedule Trigger

Use this to start the workflow.

### 2. HTTP Request: XRPL account_tx

Method: POST

URL:

```text
https://s1.ripple.com:51234/
```

Body JSON:

```json
{
  "method": "account_tx",
  "params": [
    {
      "account": "YOUR_XRPL_ADDRESS",
      "ledger_index_min": -1,
      "ledger_index_max": -1,
      "binary": false,
      "limit": 20,
      "forward": false,
      "api_version": 2
    }
  ]
}
```

### 3. Code Node: Filter Payments

Use this logic:

```javascript
const txs = $json.result.transactions || [];

return txs
  .map(item => {
    const tx = item.tx_json || item.tx || {};
    const meta = item.meta || item.metaData || {};

    if (tx.TransactionType !== 'Payment') return null;
    if (item.validated === false) return null;
    if (meta.TransactionResult && meta.TransactionResult !== 'tesSUCCESS') return null;

    let amount = tx.Amount;
    if (typeof amount === 'string') {
      amount = `${Number(amount) / 1000000} XRP`;
    } else if (amount && typeof amount === 'object') {
      amount = `${amount.value} ${amount.currency}`;
    }

    return {
      json: {
        tx_hash: tx.hash,
        sender: tx.Account,
        receiver: tx.Destination,
        amount,
        destination_tag: tx.DestinationTag || '',
        ledger_index: tx.ledger_index || item.ledger_index || '',
        status: 'PENDING_AI_REVIEW',
        raw: item
      }
    };
  })
  .filter(Boolean);
```

### 4. Google Sheets Node

Append row with:

```text
tx_hash, sender, receiver, amount, destination_tag, ledger_index, status, processed_at
```

### 5. OpenAI Node

Prompt:

```text
Create a short transaction review note for an operations team.

Transaction:
Hash: {{$json.tx_hash}}
Sender: {{$json.sender}}
Receiver: {{$json.receiver}}
Amount: {{$json.amount}}
Destination Tag: {{$json.destination_tag}}
Ledger Index: {{$json.ledger_index}}

Output:
Summary:
Risk/Review Note:
Next Action:
```

### 6. Google Sheets Update Row

Update the row with:

```text
ai_summary, status = COMPLETED
```

### 7. Error Handling

For screenshots, add this logic visually:

```text
HTTP error / 429 → Wait → Retry
Timeout → Retry 3 times
Invalid payload → Error sheet
Failed after retries → Dead-letter sheet + Slack/Telegram alert
```
