import random
import string


def _txn_id():
    return "TXN-" + "".join(random.choices(string.digits, k=8))


def lambda_handler(event, context):
    order = event.get("order", {})
    payment = order.get("payment", {})

    # Simulate a declined card for testing
    if payment.get("cardLast4") == "0000":
        raise Exception("PaymentDeclinedError: card ending 0000 is declined")

    return {
        **event,
        "transactionId": _txn_id(),
        "result": "PURCHASE_PROCESSED_SUCCESS",
    }
