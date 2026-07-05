from app.agent.memory import update_memory


def run_agent(state, event):

    event_name = event["event"]

    state.memory_summary = update_memory(
        state.memory_summary,
        event,
    )

    action = None

    if event_name == "shipment_delayed":
        action = "escalate_issue"

    elif event_name == "refund_requested":
        action = "mark_review"

    elif event_name == "customer_message_received":
        action = "send_customer_message"

    elif event_name == "delivered":
        action = "close_workflow"

    return action