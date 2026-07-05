import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from temporalio import activity

# Load .env from backend/.env
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

client = OpenAI(
    api_key=os.getenv("AI_API_KEY"),
    base_url=os.getenv("AI_BASE_URL"),
)

MODEL = os.getenv("AI_MODEL", "gpt-4o-mini")
TEMPERATURE = float(os.getenv("AI_TEMPERATURE", "0.7"))


# -----------------------------------------------------
# AI AGENT ACTIVITY
# -----------------------------------------------------

@activity.defn
async def run_ai_agent(state: dict, latest_event: dict):

    prompt = f"""
You are an AI Order Supervisor.

You supervise ONE order from creation until completion.

Current Memory:
{state["memory_summary"]}

Timeline:
{json.dumps(state["timeline"], indent=2)}

Run Instructions:
{state["instructions"]}

Latest Event:
{latest_event}

Available Tools

1. send_customer_message
2. create_internal_note
3. escalate_issue
4. mark_order_for_review
5. schedule_next_wakeup
6. close_workflow

Return ONLY valid JSON.

Example:

{{
    "action":"send_customer_message",
    "reason":"Shipment delayed due to weather.",
    "memory":"Customer informed about delay.",
    "sleep_hours":2
}}
"""

    response = client.chat.completions.create(
        model=MODEL,
        temperature=TEMPERATURE,
        messages=[
            {
                "role": "system",
                "content": "You are an expert AI Order Supervisor."
            },
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    text = response.choices[0].message.content.strip()

    print("\n========== AI RESPONSE ==========")
    print(text)
    print("=================================\n")

    return json.loads(text)


# -----------------------------------------------------
# TOOL ACTIVITIES
# -----------------------------------------------------

@activity.defn
async def send_customer_message(message: str):

    print(f"📩 Sending customer message:")
    print(message)

    return {
        "success": True,
        "tool": "send_customer_message",
    }


@activity.defn
async def create_internal_note(note: str):

    print(f"📝 Creating internal note:")
    print(note)

    return {
        "success": True,
        "tool": "create_internal_note",
    }


@activity.defn
async def escalate_issue(reason: str):

    print(f"🚨 Escalating issue:")
    print(reason)

    return {
        "success": True,
        "tool": "escalate_issue",
    }


@activity.defn
async def mark_order_for_review(reason: str):

    print(f"🔍 Marking order for review:")
    print(reason)

    return {
        "success": True,
        "tool": "mark_order_for_review",
    }


@activity.defn
async def schedule_next_wakeup(hours: int):

    print(f"⏰ Scheduling next wake-up after {hours} hour(s)")

    return {
        "success": True,
        "tool": "schedule_next_wakeup",
        "hours": hours,
    }


@activity.defn
async def close_workflow():

    print("✅ Closing workflow")

    return {
        "success": True,
        "tool": "close_workflow",
    }