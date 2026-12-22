"""AI-written summaries for a claim and for the dashboard."""
import json
import logging
import os
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from openai import OpenAI, OpenAIError
from sqlalchemy import select
from sqlalchemy.orm import Session

from auth import current_user
from dashboard import build_dashboard
from database import get_db
from models import Activity, Claim, Payment

logger = logging.getLogger(__name__)
router = APIRouter(dependencies=[Depends(current_user)])

CLAIM_PROMPT = (
    "You help insurance claim analysts. Summarize this claim in under 120 words of plain English. "
    "Use only the facts given. Notes record what payer representatives said, and they are often wrong, "
    "so write 'the rep said' and never treat it as confirmed. Money counts as received only if it is "
    "listed under payments."
)
DASHBOARD_PROMPT = (
    "Write a short report for a manager, under 120 words of plain English, about the money recovered. "
    "Use only the numbers given and do not calculate new ones."
)


def ask_model(instructions, facts):
    base_url = os.getenv("LLM_BASE_URL")
    model = os.getenv("LLM_MODEL")
    if not base_url or not model:
        raise HTTPException(503, "AI is not set up. Add LLM_BASE_URL and LLM_MODEL to the .env file.")

    client = OpenAI(base_url=base_url, api_key=os.getenv("LLM_API_KEY") or "not-needed", timeout=120)
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": instructions},
                {"role": "user", "content": json.dumps(facts, default=str)},
            ],
        )
    except OpenAIError as error:
        logger.warning("AI request failed: %s", type(error).__name__)
        raise HTTPException(502, "The AI service is not responding. Please try again later.")
    return response.choices[0].message.content


def claim_facts(db: Session, claim: Claim):
    """What the model is allowed to see. The patient reference is left out on purpose."""
    activities = db.scalars(
        select(Activity).where(Activity.claim_id == claim.id).order_by(Activity.activity_date, Activity.id)
    ).all()
    replaced = {a.corrects_id for a in activities if a.corrects_id}
    payments = db.scalars(select(Payment).where(Payment.claim_id == claim.id).order_by(Payment.payment_date))

    return {
        "today": date.today(),
        "status": claim.status,
        "payer": claim.payer_name,
        "denial_reason": claim.denial_reason,
        "denial_date": claim.denial_date,
        "denial_letter_received": claim.denial_received_date,
        "expected_dollars": claim.expected_cents / 100,
        "payments": [{"date": p.payment_date, "dollars": p.amount_cents / 100} for p in payments],
        "notes": [
            {"date": a.activity_date, "type": a.type, "note": a.note} for a in activities if a.id not in replaced
        ],
    }


@router.post("/claims/{claim_id}/summary")
def summarize_claim(claim_id: int, db: Session = Depends(get_db)):
    claim = db.get(Claim, claim_id)
    if claim is None:
        raise HTTPException(404, "Claim not found")
    return {"summary": ask_model(CLAIM_PROMPT, claim_facts(db, claim))}


@router.post("/dashboard/summary")
def summarize_dashboard(db: Session = Depends(get_db)):
    return {"summary": ask_model(DASHBOARD_PROMPT, build_dashboard(db, date.today()))}