from temporalio import activity
from app.db import SessionLocal, OrderLog


@activity.defn
async def log_event(order_id: str, event: dict):

    db = SessionLocal()

    log = OrderLog(
        order_id=order_id,
        type="event",
        data=event
    )

    db.add(log)
    db.commit()
    db.close()

    return True


@activity.defn
async def log_decision(order_id: str, decision: dict):

    db = SessionLocal()

    log = OrderLog(
        order_id=order_id,
        type="decision",
        data=decision
    )

    db.add(log)
    db.commit()
    db.close()

    return True