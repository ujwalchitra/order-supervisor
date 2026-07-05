from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.db import Base, engine, SessionLocal, OrderLog
from app.temporal.client import get_temporal_client
from app.temporal.workflow import OrderWorkflow

# ----------------------------------------
# Create Database Tables
# ----------------------------------------

Base.metadata.create_all(bind=engine)

# ----------------------------------------
# Create FastAPI App
# ----------------------------------------

app = FastAPI(title="Order Supervisor")

# ----------------------------------------
# Enable CORS
# ----------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ----------------------------------------
# Request Model
# ----------------------------------------

class EventRequest(BaseModel):
    event: str
    reason: str | None = None

# ----------------------------------------
# Home
# ----------------------------------------

@app.get("/")
async def home():
    return {
        "message": "Order Supervisor Backend Running"
    }

# ----------------------------------------
# Start Workflow
# ----------------------------------------

@app.post("/start-order/{order_id}")
async def start_order(order_id: str):

    client = await get_temporal_client()

    handle = await client.start_workflow(
        OrderWorkflow.run,
        order_id,
        id=f"order-{order_id}",
        task_queue="order-task-queue",
    )

    return {
        "message": "Workflow Started",
        "workflow_id": handle.id,
        "run_id": handle.result_run_id,
    }

# ----------------------------------------
# Send Event
# ----------------------------------------

@app.post("/runs/{order_id}/events")
async def send_event(
    order_id: str,
    event: EventRequest,
):

    client = await get_temporal_client()

    handle = client.get_workflow_handle(
        workflow_id=f"order-{order_id}"
    )

    await handle.signal(
        OrderWorkflow.add_event,
        {
            "event": event.event,
            "reason": event.reason,
        },
    )

    return {
        "message": "Event Sent Successfully",
        "workflow_id": f"order-{order_id}",
        "event": event.event,
    }

# ----------------------------------------
# Get Order Logs
# ----------------------------------------

@app.get("/orders/{order_id}")
async def get_order(order_id: str):

    db = SessionLocal()

    logs = (
        db.query(OrderLog)
        .filter(OrderLog.order_id == order_id)
        .order_by(OrderLog.timestamp.asc())
        .all()
    )

    db.close()

    return {
        "order_id": order_id,
        "logs": [
            {
                "id": log.id,
                "type": log.type,
                "data": log.data,
                "timestamp": log.timestamp,
            }
            for log in logs
        ],
    }