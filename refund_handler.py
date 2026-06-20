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
