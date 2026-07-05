import asyncio
from temporalio.client import Client
from temporalio.worker import Worker

from app.temporal.workflow import OrderWorkflow

from app.temporal.activities import (
    run_ai_agent,
    send_customer_message,
    create_internal_note,
    escalate_issue,
    mark_order_for_review,
    schedule_next_wakeup,
    close_workflow,
)

from app.temporal.db_activities import (
    log_event,
    log_decision,
)


async def main():
    client = await Client.connect("localhost:7233")

    worker = Worker(
        client,
        task_queue="order-task-queue",
        workflows=[OrderWorkflow],
        activities=[
            run_ai_agent,
            send_customer_message,
            create_internal_note,
            escalate_issue,
            mark_order_for_review,
            schedule_next_wakeup,
            close_workflow,

            # ✅ IMPORTANT FIX
            log_event,
            log_decision,
        ],
    )

    print("✅ Worker Started")

    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())