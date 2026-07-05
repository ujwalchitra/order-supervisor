IMPORTANT_EVENTS = {
    "shipment_delayed",
    "refund_requested",
    "customer_message_received",
    "payment_failed",
    "delivered",
}


def should_wake(event_type: str) -> bool:
    return event_type in IMPORTANT_EVENTS