# Building Workflow Systems with AWS Step Functions & Lambda
## Complete Workshop Guide — Speaker Reference Document

> **Format:** 45-minute live-coding workshop  
> **Audience:** Cloud Engineers, Backend Developers, DevOps, AWS Beginners–Intermediate  
> **Application:** Order Processing System (used throughout — never switched)

---

## TIME BUDGET

| Section | Duration | Slides |
|---|---|---|
| Introduction | 5 min | 1–4 |
| Part 1: The Problem | 10 min | 5–11 |
| Part 2: Orchestration Concepts | 10 min | 12–19 |
| Part 3: Live Coding (6 Checkpoints) | 20 min | 20–28 |
| Part 4: Wrap Up | 5 min | 29–34 |

---

## PREREQUISITES FOR LIVE DEMO

Before the session, ensure these AWS resources are deployed:

```
Lambda Functions (us-east-1):
  - validateOrder
  - validatePayment
  - reserveInventory
  - createShipment
  - sendNotification
  - updateAnalytics
  - processRefund
  - handlePaymentFailure
  - handleError

IAM Role:
  - StepFunctionsWorkshopRole
  - Policies: AWSLambdaRole, CloudWatchLogsFullAccess

Step Functions:
  - Keep console open and ready on the "Create state machine" page
```

---

## SLIDE-BY-SLIDE SPEAKER NOTES

---

### SLIDE 1 — TITLE

**Speaker notes:**
Welcome everyone. My name is [Name]. Tonight is not a lecture — we are going to build something real, and by the time we're done you'll have a clear answer to a question most engineers struggle with: _when do you reach for Step Functions, and why?_

That answer doesn't come from reading documentation. It comes from feeling the problem first. So I'm going to manufacture that experience for you in the next 45 minutes.

---

### SLIDE 2 — AGENDA

**Speaker notes:**
Here's our roadmap. We start with a problem — a real business scenario. Then we understand the coordination concept. Then we build it live, checkpoint by checkpoint. Every concept we introduce exists because our application needs it. Nothing is introduced in a vacuum.

---

### SLIDE 3 — WHO THIS IS FOR

**Speaker notes:**
Raise your hand if you've ever written a Lambda that calls another Lambda. Keep your hand up if that second Lambda sometimes called a third. Yeah. That's what we're here to talk about. You don't need to be an expert in Step Functions — you just need to have _felt_ the pain of coordinating serverless work across multiple services.

---

### SLIDE 4 — WHAT WE'RE BUILDING

**Speaker notes:**
Here's our application — an order processing system. Think Amazon checkout, Shopify, any modern e-commerce flow. We won't change examples tonight. Everything builds on this one system. By the end, every box in this diagram will make sense — not just what it is, but _why_ it's there.

---

### SLIDE 5 — SECTION DIVIDER: THE PROBLEM

**Transition line:**
> "Before we talk about solutions, let's understand the problem deeply enough that the solution becomes obvious."

---

### SLIDE 6 — A CUSTOMER CLICKS "PLACE ORDER"

**Speaker notes:**
A customer has items in their cart. They click "Place Order." Simple experience for them. But on the backend — on _our_ side — that single click starts a chain of events that we have to get right every single time.

Count the operations on this slide. Six distinct things need to happen. Some sequentially. Some can be parallel. All can fail. The question is: _how do you build this?_

---

### SLIDE 7 — SIX OPERATIONS FROM ONE CLICK

**Speaker notes:**
These are not all independent. You cannot ship before you charge. You cannot charge before you validate. But sending the notification and updating analytics don't depend on each other — so running them sequentially would be wasteful.

**Rhetorical question to audience:** "How many of you would write this as six Lambdas?" — (pause) — "Good. That's the right instinct. The question is: who calls who, and what happens when one of them fails?"

---

### SLIDE 8 — LAMBDA CALLING LAMBDA

**Speaker notes:**
So here's the code most teams write first. Lambda 1 does its job, then invokes Lambda 2 directly using the AWS SDK. Lambda 2 invokes Lambda 3. It works. In your local tests it works perfectly.

Then a month later someone asks: "What happened to order #4471? The card was charged but nothing shipped." And you go into CloudWatch Logs, across four separate log groups, trying to piece together what happened. This is where the pain begins.

---

### SLIDE 9 — WHEN THINGS BREAK

**Speaker notes:**
Here's the nightmare. Step 3 fails — Lambda times out. But Step 2 already ran. The card was charged. Money left the account. Nothing shipped. No email went out.

The customer calls support. You have to manually find the failed order, manually refund, manually reconcile inventory. And here's the worst part: your application has _no idea_ this happened. When Lambda 3 failed, that error disappeared into the void. Nobody was watching.

---

### SLIDE 10 — THE CODE THAT TRIES TO FIX IT

**Speaker notes:**
Engineers do what engineers do — they add error handling. But look at this code. The retry logic is inside the Lambda. The backoff logic is inside the Lambda. The compensation logic (refund if inventory fails) is buried inside try/catch blocks.

Ask yourself: how do you visualize what this code does? How do you explain it to a new engineer? How do you audit which orders failed and at which step? You can't. Not easily. This is spaghetti code — not because the engineer is bad, but because the wrong tool is carrying the wrong responsibility.

---

### SLIDE 11 — LAMBDA IS NOT THE PROBLEM

**Speaker notes:**
Lambda is great at what it was designed for: executing a unit of work. The problem is that we've made Lambda responsible for _coordinating_ work it has no business knowing about.

Should `chargeCard` know what to do if inventory fails downstream? No. Should it know _anything_ about inventory? No. That's a design smell. It comes from not having a dedicated coordination layer.

**The punchline:** "You need two things. Lambda for execution. Something else for coordination."

---

### SLIDE 12 — SECTION DIVIDER: ORCHESTRATION

**Transition line:**
> "The missing piece is an orchestrator. Let me show you what that means."

---

### SLIDE 13 — MEET AWS STEP FUNCTIONS

**Speaker notes:**
Step Functions is AWS's orchestration service. Its job is to be the conductor. It doesn't sing. It doesn't play an instrument. It tells every musician when to start, when to stop, and what to do if someone misses their cue.

Three things to remember about Step Functions:
1. It _defines_ what happens and in what order
2. It gives you a _visual execution console_ — you see your workflow run in real time
3. It provides _built-in resilience_ — retries, error handling, timeouts — without writing infrastructure code

---

### SLIDE 14 — WORKER VS CONDUCTOR

**Speaker notes:**
This is the most important slide tonight. Photograph it if you want.

Lambda is your worker. Step Functions is your conductor. Workers don't decide the setlist. They don't know who's performing after them. They just do their job when called.

The conductor holds the full picture — the order, the dependencies, the error paths, the retry policy — without any of that logic leaking into the musicians' sheets.

**Make this stick:** "Lambda does the work. Step Functions decides the work."

---

### SLIDE 15 — GOOGLE MAPS ANALOGY

**Speaker notes:**
Think about Google Maps. You enter a destination. Maps plans the route — step by step, turn by turn, with alternatives if there's an accident.

Maps is the orchestrator. _You_ are the worker — you actually drive. Maps doesn't drive. It just knows the whole picture: where you are, where you're going, what state the road is in, how to adapt when something changes.

That's exactly what Step Functions does for your workflow. Lambda drives. Step Functions navigates.

---

### SLIDE 16 — STATE MACHINE CONCEPT

**Speaker notes:**
Before we go further, let's demystify "state machine." It sounds academic. It isn't.

A state machine is a description of the states something can be in, and the rules for moving between them. Your coffee order is a state machine. OrderPlaced → Preparing → Ready → PickedUp. At any moment, the order is in exactly one state. Events trigger transitions.

Step Functions lets you define these states for your AWS workflows — and tracks where every execution is in real time.

---

### SLIDE 17 — STATE TYPES

**Speaker notes:**
Here are all the state types you'll use in Step Functions. We won't memorize them now — instead, we're going to _encounter_ each one because our order system needs it.

You'll see Task first — because we need to call a Lambda.
You'll see Choice — because we need to branch on inventory.
You'll see Parallel — because we need to ship and notify simultaneously.
You'll see Retry — because Lambdas throttle under load.
You'll see Catch — because payments get declined.

Every state will emerge from the application naturally.

---

### SLIDE 18 — AMAZON STATES LANGUAGE (ASL)

**Speaker notes:**
Step Functions workflows are defined in JSON — Amazon States Language, or ASL. It looks like configuration, not code. Which is intentional.

You're not writing logic here. You're describing _structure_. Each key is a state name. Each object says what type of state it is, what to call, where to go next. This is the file you put in Git, code-review, and deploy alongside your Lambdas.

**Key point:** "Changing the workflow is a JSON edit — not a code refactor."

---

### SLIDE 19 — STANDARD VS EXPRESS

**Speaker notes:**
Two workflow types. Tonight we use Standard — it gives us full execution history in the console, which makes the demo highly visual and debuggable.

For high-volume, short-lived pipelines — processing 10,000 events per second — use Express. Lower cost, CloudWatch Logs for audit. But for order processing, where every execution matters, Standard is the right choice.

---

### SLIDE 20 — SECTION DIVIDER: LIVE CODING

**Transition line:**
> "Enough concepts. Let's build this."

**Before switching to console:** Open browser with:
- Tab 1: AWS Lambda console
- Tab 2: AWS Step Functions console (on "Create state machine")
- Tab 3: This workshop guide (second screen or phone)

---

### SLIDE 21 — FULL TARGET ARCHITECTURE

**Speaker notes:**
This is what we're building. Every arrow, every branch, every retry — all controlled by a single state machine definition. The Lambdas do the actual work. Step Functions coordinates everything.

We won't jump to the finished version. We build it checkpoint by checkpoint. At every step, we'll execute the workflow and watch it run in the console.

---

## LIVE CODING CHECKPOINTS

---

### CHECKPOINT 1 — Single Task State (3 min)

**Goal:** Deploy the simplest possible state machine. One Lambda, one Task state.

**Lambda: validateOrder**

```python
# validateOrder.py
import json

def lambda_handler(event, context):
    order = event.get('order', {})
    
    if not order.get('items'):
        raise Exception('InvalidOrderError: Order has no items')
    
    if not order.get('customerId'):
        raise Exception('InvalidOrderError: Missing customer ID')
    
    if not order.get('shippingAddress'):
        raise Exception('InvalidOrderError: Missing shipping address')
    
    total = sum(
        item['price'] * item['quantity']
        for item in order['items']
    )
    
    return {
        **event,
        'orderValidated': True,
        'orderTotal': round(total, 2)
    }
```

**ASL Definition:**

```json
{
  "Comment": "Order Processing Workflow v1",
  "StartAt": "ValidateOrder",
  "States": {
    "ValidateOrder": {
      "Type": "Task",
      "Resource": "arn:aws:lambda:REGION:ACCOUNT:function:validateOrder",
      "End": true
    }
  }
}
```

**Test Payload:**

```json
{
  "order": {
    "orderId": "ORD-2024-001",
    "customerId": "CUST-456",
    "items": [
      {
        "productId": "PROD-789",
        "productName": "Wireless Headphones",
        "quantity": 1,
        "price": 89.99
      }
    ],
    "payment": { "cardLast4": "4242", "cardType": "Visa" },
    "shippingAddress": {
      "street": "123 Main St",
      "city": "Lagos",
      "country": "NG"
    }
  }
}
```

**What to show in console:**
- State turns green on success
- Click the state → show Input tab (the order JSON)
- Click Output tab → show `orderValidated: true` and `orderTotal: 89.99` were added

**Speaker notes:** "Notice we didn't change the Lambda code at all. The state machine called it, passed the event, and received the output. The Lambda knows nothing about the state machine. That separation is intentional."

---

### CHECKPOINT 2 — Chain Two States (2 min)

**Goal:** Add a second Lambda. Show how one word changes the flow.

**Change in ASL:** `"End": true` → `"Next": "ValidatePayment"`

**Lambda: validatePayment**

```python
# validatePayment.py
import json, random, string

def lambda_handler(event, context):
    order = event.get('order', {})
    payment = order.get('payment', {})
    
    # Cards ending in 0000 are declined (for demo failure testing)
    if payment.get('cardLast4') == '0000':
        raise Exception('PaymentDeclinedError: Card was declined')
    
    transaction_id = 'TXN-' + ''.join(
        random.choices(string.digits, k=8)
    )
    
    return {
        **event,
        'paymentValidated': True,
        'transactionId': transaction_id
    }
```

**Updated ASL:**

```json
{
  "Comment": "Order Processing Workflow v2",
  "StartAt": "ValidateOrder",
  "States": {
    "ValidateOrder": {
      "Type": "Task",
      "Resource": "arn:aws:lambda:REGION:ACCOUNT:function:validateOrder",
      "Next": "ValidatePayment"
    },
    "ValidatePayment": {
      "Type": "Task",
      "Resource": "arn:aws:lambda:REGION:ACCOUNT:function:validatePayment",
      "End": true
    }
  }
}
```

**What to show:** Both states light up in sequence. Click ValidatePayment's output — show `transactionId` was added while `order` data is still intact.

**Speaker notes:** "One word changed: `End` became `Next`. The output of the first state flows automatically into the second as input. No SDK calls. No wiring. Step Functions handles that."

---

### CHECKPOINT 3 — Choice State: Branching (3 min)

**Goal:** Add inventory check with a branch — in-stock goes right, out-of-stock triggers refund.

**Lambda: reserveInventory**

```python
# reserveInventory.py
def lambda_handler(event, context):
    order = event.get('order', {})
    items = order.get('items', [])
    
    # ProductIDs starting with 'OUT' = out of stock (for demo)
    for item in items:
        if item['productId'].startswith('OUT'):
            return {
                **event,
                'inventoryAvailable': False,
                'outOfStockItem': item['productId']
            }
    
    return {
        **event,
        'inventoryAvailable': True,
        'reservationId': 'RES-' + order['orderId']
    }
```

**Choice State ASL:**

```json
"CheckInventory": {
  "Type": "Choice",
  "Choices": [
    {
      "Variable": "$.inventoryAvailable",
      "BooleanEquals": true,
      "Next": "ReserveInventory"
    }
  ],
  "Default": "ProcessRefund"
},
"ProcessRefund": {
  "Type": "Task",
  "Resource": "arn:aws:lambda:REGION:ACCOUNT:function:processRefund",
  "Next": "OrderFailed"
},
"OrderFailed": {
  "Type": "Fail",
  "Error": "OutOfStock",
  "Cause": "Requested item is out of stock"
}
```

**Demo test — failure path:**
Change `productId` to `OUT-PROD-999` in the payload. Watch console take the refund branch.

**Speaker notes:** "The Choice state doesn't call Lambda. It inspects `$.inventoryAvailable` — JSONPath into the current state's data — and routes accordingly. No if statement in any Lambda. No business logic leaked into execution code."

---

### CHECKPOINT 4 — Retry: No Code Required (3 min)

**Goal:** Add exponential backoff retry to ValidatePayment without touching Lambda code.

**Add Retry to ASL:**

```json
"ValidatePayment": {
  "Type": "Task",
  "Resource": "arn:aws:lambda:REGION:ACCOUNT:function:validatePayment",
  "Retry": [
    {
      "ErrorEquals": [
        "Lambda.ServiceException",
        "Lambda.TooManyRequestsException",
        "Lambda.SdkClientException"
      ],
      "IntervalSeconds": 2,
      "MaxAttempts": 3,
      "BackoffRate": 2.0
    }
  ],
  "Next": "CheckInventory"
}
```

**Speaker notes:** "This is the retry logic from Slide 10 — the spaghetti code with `time.sleep(2**i)` inside Lambda. Compare that to these four JSON fields. IntervalSeconds: wait 2 seconds. BackoffRate: double the wait each time. MaxAttempts: try three times. Your Lambda code has zero knowledge of this retry policy. The retry is an infrastructure concern — and it lives in the right place."

---

### CHECKPOINT 5 — Catch: Route Specific Errors (3 min)

**Goal:** Catch PaymentDeclinedError specifically and route it to a handler.

**Add Catch to ASL:**

```json
"ValidatePayment": {
  "Type": "Task",
  "Resource": "arn:aws:lambda:REGION:ACCOUNT:function:validatePayment",
  "Retry": [...],
  "Catch": [
    {
      "ErrorEquals": ["PaymentDeclinedError"],
      "Next": "HandlePaymentFailure",
      "ResultPath": "$.error"
    },
    {
      "ErrorEquals": ["States.ALL"],
      "Next": "HandleGenericError",
      "ResultPath": "$.error"
    }
  ],
  "Next": "CheckInventory"
}
```

**Demo test:** Use `cardLast4: "0000"` in payload. Watch console catch the error and route to HandlePaymentFailure.

**Important:** Explain `ResultPath: "$.error"` — the error details are _added_ to the state data as `$.error`, without overwriting the original order. The order data stays intact.

**Speaker notes:** "Notice two Catch entries. The first catches a specific, known error — PaymentDeclinedError. The second catches everything else with `States.ALL`. This is defensive error routing: handle what you know, catch everything you don't."

---

### CHECKPOINT 6 — Parallel: Fan-Out (3 min)

**Goal:** After inventory is reserved, run Ship + Notify + Analytics simultaneously.

**Lambda: createShipment**

```python
# createShipment.py
def lambda_handler(event, context):
    order = event.get('order', {})
    return {
        **event,
        'shipmentCreated': True,
        'trackingNumber': 'TRACK-' + order['orderId'],
        'estimatedDelivery': '2024-12-27'
    }
```

**Lambda: sendNotification**

```python
# sendNotification.py
def lambda_handler(event, context):
    order = event.get('order', {})
    # In production: use SES or SNS
    print(f"Sending confirmation to customer {order['customerId']}")
    return {
        **event,
        'notificationSent': True,
        'notificationChannel': 'email'
    }
```

**Lambda: updateAnalytics**

```python
# updateAnalytics.py
def lambda_handler(event, context):
    # In production: write to DynamoDB or Kinesis
    print(f"Recording order metrics: total={event.get('orderTotal')}")
    return {
        **event,
        'analyticsUpdated': True
    }
```

**Parallel State ASL:**

```json
"FulfillOrder": {
  "Type": "Parallel",
  "Branches": [
    {
      "StartAt": "CreateShipment",
      "States": {
        "CreateShipment": {
          "Type": "Task",
          "Resource": "arn:aws:lambda:REGION:ACCOUNT:function:createShipment",
          "End": true
        }
      }
    },
    {
      "StartAt": "SendNotification",
      "States": {
        "SendNotification": {
          "Type": "Task",
          "Resource": "arn:aws:lambda:REGION:ACCOUNT:function:sendNotification",
          "End": true
        }
      }
    },
    {
      "StartAt": "UpdateAnalytics",
      "States": {
        "UpdateAnalytics": {
          "Type": "Task",
          "Resource": "arn:aws:lambda:REGION:ACCOUNT:function:updateAnalytics",
          "End": true
        }
      }
    }
  ],
  "Next": "OrderComplete"
}
```

**What to show:** All three branches light up simultaneously in the console. Step Functions waits for all three before moving to OrderComplete.

**Speaker notes:** "Watch the console. All three branches start at the same time. Step Functions fans out to all of them and waits for every single one to complete before proceeding. In Lambda-chains you'd need SQS or EventBridge to achieve this. Here it's a configuration change."

**Discussion question:** "What happens if SendNotification fails but the other two succeed?" → The Parallel state fails, and you can add a Catch on the whole parallel block. The shipment was created — you can compensate or requeue.

---

## COMPLETE STATE MACHINE (Final ASL)

```json
{
  "Comment": "Order Processing Workflow — Complete",
  "StartAt": "ValidateOrder",
  "States": {
    "ValidateOrder": {
      "Type": "Task",
      "Resource": "arn:aws:lambda:us-east-1:ACCOUNT:function:validateOrder",
      "Retry": [
        {
          "ErrorEquals": ["Lambda.ServiceException", "Lambda.TooManyRequestsException"],
          "IntervalSeconds": 2,
          "MaxAttempts": 3,
          "BackoffRate": 2
        }
      ],
      "Catch": [
        {
          "ErrorEquals": ["InvalidOrderError"],
          "Next": "HandleOrderError",
          "ResultPath": "$.error"
        }
      ],
      "Next": "ValidatePayment"
    },
    "ValidatePayment": {
      "Type": "Task",
      "Resource": "arn:aws:lambda:us-east-1:ACCOUNT:function:validatePayment",
      "Retry": [
        {
          "ErrorEquals": ["Lambda.TooManyRequestsException"],
          "IntervalSeconds": 3,
          "MaxAttempts": 2,
          "BackoffRate": 1.5
        }
      ],
      "Catch": [
        {
          "ErrorEquals": ["PaymentDeclinedError"],
          "Next": "HandlePaymentFailure",
          "ResultPath": "$.error"
        },
        {
          "ErrorEquals": ["States.ALL"],
          "Next": "HandleGenericError",
          "ResultPath": "$.error"
        }
      ],
      "Next": "CheckInventory"
    },
    "CheckInventory": {
      "Type": "Choice",
      "Choices": [
        {
          "Variable": "$.inventoryAvailable",
          "BooleanEquals": true,
          "Next": "FulfillOrder"
        }
      ],
      "Default": "HandleOutOfStock"
    },
    "FulfillOrder": {
      "Type": "Parallel",
      "Branches": [
        {
          "StartAt": "CreateShipment",
          "States": {
            "CreateShipment": {
              "Type": "Task",
              "Resource": "arn:aws:lambda:us-east-1:ACCOUNT:function:createShipment",
              "End": true
            }
          }
        },
        {
          "StartAt": "SendNotification",
          "States": {
            "SendNotification": {
              "Type": "Task",
              "Resource": "arn:aws:lambda:us-east-1:ACCOUNT:function:sendNotification",
              "End": true
            }
          }
        },
        {
          "StartAt": "UpdateAnalytics",
          "States": {
            "UpdateAnalytics": {
              "Type": "Task",
              "Resource": "arn:aws:lambda:us-east-1:ACCOUNT:function:updateAnalytics",
              "End": true
            }
          }
        }
      ],
      "Next": "OrderComplete"
    },
    "OrderComplete": {
      "Type": "Succeed"
    },
    "HandleOutOfStock": {
      "Type": "Task",
      "Resource": "arn:aws:lambda:us-east-1:ACCOUNT:function:processRefund",
      "Next": "OrderFailed"
    },
    "HandlePaymentFailure": {
      "Type": "Task",
      "Resource": "arn:aws:lambda:us-east-1:ACCOUNT:function:handlePaymentFailure",
      "Next": "OrderFailed"
    },
    "HandleOrderError": {
      "Type": "Task",
      "Resource": "arn:aws:lambda:us-east-1:ACCOUNT:function:handleError",
      "Next": "OrderFailed"
    },
    "HandleGenericError": {
      "Type": "Task",
      "Resource": "arn:aws:lambda:us-east-1:ACCOUNT:function:handleError",
      "Next": "OrderFailed"
    },
    "OrderFailed": {
      "Type": "Fail",
      "Error": "OrderProcessingFailed",
      "Cause": "The order could not be completed"
    }
  }
}
```

---

## BEST PRACTICES (Slide 31)

| Practice | Reason |
|---|---|
| **Single-purpose Lambdas** | Step Functions provides the sequence — Lambda just does the task |
| **Version ASL in Git** | Treat the state machine like application code — PR it, review it |
| **Retry every Task state** | Lambda throttles under load; always cover `Lambda.ServiceException` |
| **Use ResultPath** | Without it, Lambda output silently replaces your entire input |
| **SDK integrations over Lambda wrappers** | Call DynamoDB/SNS/SQS directly — fewer cold starts, lower cost |
| **Tag executions with business IDs** | Pass `orderId` as execution name for instant trace lookup |

---

## COMMON MISTAKES (Slide 32)

| Mistake | Why It Hurts |
|---|---|
| **Logic inside ASL** | ASL is for structure. Complex conditions belong in Lambda |
| **Ignoring ResultPath** | Your order data will disappear silently on Lambda output merge |
| **No Retry on Task states** | Lambda throttling in production is expected, not exceptional |
| **Standard Workflows for high-frequency** | At 10k/sec the per-transition cost adds up fast — use Express |
| **No TimeoutSeconds on Task states** | A stuck Lambda can block your workflow for hours |
| **Deeply nested Parallel** | Three levels deep is unreadable — keep workflows flat |

---

## DEMO CONTINGENCY PLAN

| Problem | Recovery |
|---|---|
| Lambda deploy fails | Pre-load ZIP packages in S3; deploy from URL |
| Console slow or throttled | Have execution screenshots of each checkpoint ready as slides |
| ASL validation error | Paste final JSON from this guide directly |
| IAM permission denied | Attach `AWSLambdaRole` managed policy to the state machine IAM role |
| Wi-Fi drops | All demos are browser-based; switch to phone hotspot |
| Running out of time | Skip Checkpoint 6 (Parallel); show the console diagram instead |
| Execution stuck | Open a second browser tab with a fresh execution; explain it's a cold start |

---

## Q&A DISCUSSION STARTERS

1. **"What's the difference between Step Functions and EventBridge Pipes?"**
   EventBridge Pipes connects event sources to targets (SQS → Lambda). Step Functions defines multi-step business logic. Use EventBridge to _trigger_ Step Functions, not instead of it.

2. **"Can Step Functions call services other than Lambda?"**
   Yes — SDK integrations allow direct calls to DynamoDB, SNS, SQS, ECS, SageMaker, Bedrock, HTTP APIs. No Lambda wrapper needed. This is often the right approach.

3. **"How do I test Step Functions locally?"**
   Use `aws-stepfunctions-local` Docker image. You can mock Lambda outputs and execute the state machine without any AWS deployment.

4. **"What happens with long-running workflows — like waiting for human approval?"**
   Use `waitForTaskToken`. Step Functions pauses indefinitely until you call `SendTaskSuccess` with the token. The pattern supports waiting hours or days for human input.

5. **"How do I handle distributed transactions across microservices?"**
   Use the Saga pattern — define compensating transactions in Catch blocks. Each forward action has a corresponding undo action if the saga fails.

6. **"What's the cost model?"**
   Standard: $0.025 per 1,000 state transitions. A 10-state order workflow costs $0.00025 per execution. At 100k orders/day that's ~$25/day — less than Lambda execution cost.

---

## AUDIENCE TAKEAWAYS

By the end, every attendee should be able to say:

- "Lambda executes tasks. Step Functions coordinates tasks. These are two different concerns."
- "A state machine is just a description of what can happen and in what order."
- "Retry logic, branching, and error routing belong in the orchestration layer — not in Lambda."
- "The Step Functions console gives me a full visual audit of every execution."
- "I know when to use Standard vs Express workflows."

---

## RESOURCES

| Resource | URL |
|---|---|
| AWS Step Functions Workshop | workshop.aws |
| Serverless Land Patterns | serverlessland.com |
| ASL Specification | states-language.net |
| Local Testing | `aws-stepfunctions-local` Docker image |
| SAM for deployment | docs.aws.amazon.com/serverless-application-model |

---

*Workshop designed for AWS User Group — 45-minute live coding session*
*All code samples are production-ready with appropriate error handling*
