# Demo Setup Guide
## Purchase & Refund Workflow — AWS Step Functions + Lambda

---

## Overview

You will create three Lambda functions and one Step Functions state machine
that handles two paths:

- **Happy path** — card is charged, result is returned
- **Declined path** — card is declined, refund is triggered, result is returned

```
         [Start]
            |
   [ProcessPurchase]
   /                \
(success)     (PaymentDeclinedError)
   |                  |
[ProcessResult]  [PurchaseFailed]
   |                  |
 [End]         [RefundResult]
                      |
                    [End]
```

---

## Lambda Functions

### Lambda 1 — PurchaseHandler

1. Go to **Lambda → Create function**
2. Name: `PurchaseHandler`
3. Runtime: **Python 3.12**
4. Permissions: leave on default *(creates role automatically)*
5. Click **Create function**
6. Replace the default code with:

```python
import random
import string


class PaymentDeclinedError(Exception):
    pass


def _txn_id():
    return "TXN-" + "".join(random.choices(string.digits, k=8))


def lambda_handler(event, context):
    order = event.get("order", {})
    payment = order.get("payment", {})

    if payment.get("cardLast4") == "0000":
        raise PaymentDeclinedError("card ending 0000 is declined")

    return {
        **event,
        "transactionId": _txn_id(),
        "result": "PURCHASE_PROCESSED_SUCCESS",
    }
```

7. Click **Deploy**

> **Important:** The custom `PaymentDeclinedError` class is required.
> Using `raise Exception("PaymentDeclinedError...")` sends `errorType: "Exception"`
> to Step Functions — which does not match the Catch rule.
> The class name must match exactly.

---

### Lambda 2 — ResultHandler *(refund)*

1. Go to **Lambda → Create function**
2. Name: `ResultHandler`
3. Runtime: **Python 3.12**
4. Permissions: leave on default
5. Click **Create function**
6. Replace the default code with:

```python
import random
import string


def _refund_id():
    return "REF-" + "".join(random.choices(string.digits, k=8))


def lambda_handler(event, context):
    txn_id = event.get("transactionId")

    if not txn_id:
        raise Exception("RefundError: no transactionId found in event")

    return {
        **event,
        "refundId": _refund_id(),
        "refundedTransactionId": txn_id,
        "result": "REFUND_PROCESSED_SUCCESS",
    }
```

7. Click **Deploy**

---

### Lambda 3 — Result *(formats final message)*

1. Go to **Lambda → Create function**
2. Name: `Result`
3. Runtime: **Python 3.12**
4. Permissions: leave on default
5. Click **Create function**
6. Replace the default code with:

```python
def lambda_handler(event, context):
    result = event.get("result", "UNKNOWN")

    if "PURCHASE" in result:
        status = "success"
        message = f"Payment captured - transaction {event.get('transactionId')}"
    elif "REFUND" in result:
        status = "success"
        message = f"Refund issued - refund {event.get('refundId')} for transaction {event.get('refundedTransactionId')}"
    else:
        status = "unknown"
        message = "No recognised result in event"

    return {
        **event,
        "status": status,
        "message": message,
    }
```

7. Click **Deploy**

---

## State Machine

### Create

1. Go to **Step Functions → State machines → Create state machine**
2. Select **Design your workflow visually**
3. Type: **Standard**
4. Click **Next**

### Switch to code editor

1. In Workflow Studio click the **Code** tab at the top of the editor
2. Delete everything in the editor
3. Paste the definition below — replace `ACCOUNT_ID` with your AWS account number

```json
{
  "Comment": "Purchase and Refund Demo",
  "QueryLanguage": "JSONata",
  "StartAt": "ProcessPurchase",
  "States": {
    "ProcessPurchase": {
      "Type": "Task",
      "Resource": "arn:aws:states:::lambda:invoke",
      "Output": "{% $states.result.Payload %}",
      "Arguments": {
        "Payload": "{% $states.input %}",
        "FunctionName": "arn:aws:lambda:us-east-1:ACCOUNT_ID:function:PurchaseHandler:$LATEST"
      },
      "Catch": [
        {
          "ErrorEquals": ["PaymentDeclinedError"],
          "Next": "PurchaseFailed"
        }
      ],
      "Next": "ProcessResult"
    },
    "ProcessResult": {
      "Type": "Task",
      "Resource": "arn:aws:states:::lambda:invoke",
      "Output": "{% $states.result.Payload %}",
      "Arguments": {
        "Payload": "{% $states.input %}",
        "FunctionName": "arn:aws:lambda:us-east-1:ACCOUNT_ID:function:Result:$LATEST"
      },
      "End": true
    },
    "PurchaseFailed": {
      "Type": "Task",
      "Resource": "arn:aws:states:::lambda:invoke",
      "Output": "{% $states.result.Payload %}",
      "Arguments": {
        "Payload": "{% $states.input %}",
        "FunctionName": "arn:aws:lambda:us-east-1:ACCOUNT_ID:function:ResultHandler:$LATEST"
      },
      "Next": "RefundResult"
    },
    "RefundResult": {
      "Type": "Task",
      "Resource": "arn:aws:states:::lambda:invoke",
      "Output": "{% $states.result.Payload %}",
      "Arguments": {
        "Payload": "{% $states.input %}",
        "FunctionName": "arn:aws:lambda:us-east-1:ACCOUNT_ID:function:Result:$LATEST"
      },
      "End": true
    }
  }
}
```

> **Find your ACCOUNT_ID:** Click your name in the top-right corner of the
> AWS Console — your 12-digit account ID is listed there.

4. Click **Next**
5. Name: `purchase-refund-demo`
6. Permissions: leave on **Create new role**
7. Click **Create state machine**

---

## Test 1 — Happy Path

1. Click **Start execution**
2. Paste this input:

```json
{
  "order": {
    "orderId": "ORD-001",
    "customerId": "CUST-42",
    "payment": { "cardLast4": "4242", "amount": 124.98 },
    "items": [
      { "productId": "PROD-1", "name": "Headphones", "price": 89.99, "quantity": 1 }
    ]
  }
}
```

3. Click **Start execution**

**Expected result:**
- `ProcessPurchase` → green
- `ProcessResult` → green
- Execution status: **Succeeded**

Click **ProcessResult → Output tab** to see:
```json
"result": "PURCHASE_PROCESSED_SUCCESS",
"status": "success",
"message": "Payment captured - transaction TXN-xxxxxxxx"
```

---

## Test 2 — Declined Card

1. Click **Start execution**
2. Paste this input — note `cardLast4` is `"0000"`:

```json
{
  "order": {
    "orderId": "ORD-002",
    "customerId": "CUST-99",
    "payment": { "cardLast4": "0000", "amount": 34.99 },
    "items": [
      { "productId": "PROD-2", "name": "Laptop Stand", "price": 34.99, "quantity": 1 }
    ]
  }
}
```

3. Click **Start execution**

**Expected result:**
- `ProcessPurchase` → red *(raised PaymentDeclinedError — this is correct)*
- `PurchaseFailed` → green
- `RefundResult` → green
- Execution status: **Succeeded**

Click **ProcessPurchase → Exception tab** to see the `PaymentDeclinedError` that triggered the Catch.

Click **RefundResult → Output tab** to see:
```json
"result": "REFUND_PROCESSED_SUCCESS",
"status": "success",
"message": "Refund issued - refund REF-xxxxxxxx for transaction TXN-xxxxxxxx"
```

---

## What to Look At in the Console

| Where to click | What you learn |
|---|---|
| Any green state | **Output tab** — the JSON that flowed out of that state |
| Any red state | **Exception tab** — the error that was raised |
| **Execution event history** tab | Every transition with timestamps and full payloads |
| **Definition** tab | The ASL powering the graph |

---

## Function Reference

| Lambda name | Role | Called by |
|---|---|---|
| `PurchaseHandler` | Charges the card, raises `PaymentDeclinedError` on decline | `ProcessPurchase` |
| `ResultHandler` | Issues a refund using the `transactionId` | `PurchaseFailed` |
| `Result` | Formats the final status message | `ProcessResult` and `RefundResult` |
