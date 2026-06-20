"""
Local demo — runs purchase, refund, and result handlers
without needing AWS credentials or a deployed Lambda.
"""

from purchase_handler import lambda_handler as purchase
from refund_handler   import lambda_handler as refund
from result_handler   import lambda_handler as result


GOOD_ORDER = {
    "order": {
        "orderId": "ORD-001",
        "customerId": "CUST-42",
        "payment": {"cardLast4": "4242", "amount": 124.98},
        "items": [{"productId": "PROD-1", "name": "Headphones", "price": 89.99, "quantity": 1}],
    }
}

DECLINED_ORDER = {
    "order": {
        "orderId": "ORD-002",
        "customerId": "CUST-99",
        "payment": {"cardLast4": "0000", "amount": 34.99},
        "items": [{"productId": "PROD-2", "name": "Laptop Stand", "price": 34.99, "quantity": 1}],
    }
}


def run(label, fn, event):
    print("\n" + "-"*55)
    print("  " + label)
    print("-"*55)
    try:
        output = fn(event, None)
        print(f"  result  : {output.get('result')}")
        for key in ("transactionId", "refundId", "refundedTransactionId", "status", "message"):
            if key in output:
                print(f"  {key:<22}: {output[key]}")
    except Exception as exc:
        print(f"  ERROR   : {exc}")
    print()


if __name__ == "__main__":
    print("\n===  TRANSACTION DEMO  ===")

    # -- Test 1: successful purchase
    purchase_out = purchase(GOOD_ORDER, None)
    run("TEST 1 - Purchase (card 4242)", purchase, GOOD_ORDER)

    # -- Test 2: purchase -> refund -> result
    run("TEST 2 - Refund after purchase", refund, purchase_out)
    refund_out = refund(purchase_out, None)
    run("TEST 2 - Result after refund",   result, refund_out)

    # -- Test 3: declined card
    run("TEST 3 - Declined card (0000)", purchase, DECLINED_ORDER)

    # -- Test 4: successful purchase -> result
    run("TEST 4 - Result after purchase", result, purchase_out)
