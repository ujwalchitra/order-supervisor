from dataclasses import dataclass, field
from datetime import timedelta

from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    from app.temporal.activities import (
        run_ai_agent,
        send_customer_message,
        create_internal_note,
        escalate_issue,
        mark_order_for_review,
        close_workflow,
    )

    # NEW IMPORTS (DB LOGGING)
    from app.temporal.db_activities import (
        log_event,
        log_decision,
    )


# -----------------------------
# STATE
# -----------------------------

@dataclass
class OrderState:
    order_id: str
    status: str = "CREATED"

    timeline: list = field(default_factory=list)
    memory_summary: str = "Order created."
    instructions: list = field(default_factory=list)

    completed: bool = False


# -----------------------------
# WORKFLOW
# -----------------------------

@workflow.defn
class OrderWorkflow:

    def __init__(self):
        self.state = None
        self.pending_events = []

    # -----------------------------
    # SIGNAL
    # -----------------------------
    @workflow.signal
    def add_event(self, event: dict):
        self.pending_events.append(event)

    # -----------------------------
    # RUN
    # -----------------------------
    @workflow.run
    async def run(self, order_id: str):

        self.state = OrderState(order_id)
        self.state.timeline.append({"event": "order_created"})

        while not self.state.completed:

            # -----------------------------
            # WAIT FOR EVENT
            # -----------------------------
            await workflow.wait_condition(
                lambda: len(self.pending_events) > 0 or self.state.completed
            )

            if self.state.completed:
                break

            # -----------------------------
            # GET EVENT
            # -----------------------------
            latest_event = self.pending_events.pop(0)
            self.state.timeline.append(latest_event)

            workflow.logger.info(f"📩 EVENT RECEIVED: {latest_event}")

            # -----------------------------
            # 🔥 DB LOG: EVENT
            # -----------------------------
            await workflow.execute_activity(
                log_event,
                args=[order_id, latest_event],
                start_to_close_timeout=timedelta(seconds=10),
            )

            # -----------------------------
            # AI DECISION
            # -----------------------------
            decision = await workflow.execute_activity(
                run_ai_agent,
                args=[
                    {
                        "memory_summary": self.state.memory_summary,
                        "timeline": self.state.timeline,
                        "instructions": self.state.instructions,
                    },
                    latest_event,
                ],
                start_to_close_timeout=timedelta(seconds=60),
            )

            workflow.logger.info(f"🧠 AI DECISION: {decision}")

            # Update memory
            self.state.memory_summary = decision.get(
                "memory",
                self.state.memory_summary
            )

            action = decision["action"]
            reason = decision.get("reason", "")
            sleep_hours = decision.get("sleep_hours", 0)

            # -----------------------------
            # 🔥 DB LOG: DECISION
            # -----------------------------
            await workflow.execute_activity(
                log_decision,
                args=[order_id, decision],
                start_to_close_timeout=timedelta(seconds=10),
            )

            # -----------------------------
            # TOOL EXECUTION
            # -----------------------------

            if action == "send_customer_message":

                await workflow.execute_activity(
                    send_customer_message,
                    reason,
                    start_to_close_timeout=timedelta(seconds=30),
                )

            elif action == "create_internal_note":

                await workflow.execute_activity(
                    create_internal_note,
                    reason,
                    start_to_close_timeout=timedelta(seconds=30),
                )

            elif action == "escalate_issue":

                await workflow.execute_activity(
                    escalate_issue,
                    reason,
                    start_to_close_timeout=timedelta(seconds=30),
                )

            elif action == "mark_order_for_review":

                await workflow.execute_activity(
                    mark_order_for_review,
                    reason,
                    start_to_close_timeout=timedelta(seconds=30),
                )

            elif action == "close_workflow":

                await workflow.execute_activity(
                    close_workflow,
                    start_to_close_timeout=timedelta(seconds=30),
                )

                self.state.status = "COMPLETED"
                self.state.completed = True
                break

            # -----------------------------
            # REAL SLEEP (TEMPORAL TIMER)
            # -----------------------------

            if sleep_hours > 0:
                workflow.logger.info(f"🛌 Sleeping for {sleep_hours} hour(s)")
                await workflow.sleep(sleep_hours * 60 * 60)

        return {
            "status": self.state.status,
            "timeline": self.state.timeline,
            "memory": self.state.memory_summary,
        }