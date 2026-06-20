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
