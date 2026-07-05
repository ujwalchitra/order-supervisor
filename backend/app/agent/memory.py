def update_memory(current_memory: str, event: dict) -> str:

    event_name = event.get("event")

    reason = event.get("reason", "")

    return (
        current_memory
        + f"\n- {event_name}: {reason}"
    )