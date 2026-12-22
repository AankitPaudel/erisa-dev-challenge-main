"""AI-written summaries for a claim and for the dashboard."""
import json
import logging
import os
import re
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from openai import OpenAI, OpenAIError
from sqlalchemy import select
from sqlalchemy.orm import Session

from auth import current_user
from dashboard import build_dashboard
from database import get_db
from models import Account, Activity, Claim, Payment

logger = logging.getLogger(__name__)
router = APIRouter(dependencies=[Depends(current_user)])

CLAIM_PROMPT = (
    "You help insurance claim analysts. Summarize this claim in under 120 words of plain English. "
    "Use exactly these four bold headings, each on its own line with a blank line before it: "
    "**Where it stands** (one sentence), **What happened** (up to 4 short bullet points, oldest first), "
    "**Check this** (anything that disagrees or is missing, or 'Nothing found') and **Next step** "
    "(one suggested action). Write dates like Dec 22, 2026. Do not use tables. "
    "Use only the facts given and do not guess what happened. Notes record what was written or what a "
    "payer representative said, and reps are often wrong, so write 'the rep said' and never treat it "
    "as confirmed. Do not say an appeal was filed unless the status is Appealed. If the notes disagree "
    "with the status, say that the analyst should check it. Money counts as received only if it is "
    "listed under payments."
)
DASHBOARD_PROMPT = (
    "Write a short report for a manager in plain English about the money recovered. "
    "Start with one sentence under the bold heading **Summary**. Then, under the bold heading "
    "**Highlights**, give one short bullet point each for this month, the all-time total, the strongest "
    "month, the top hospital and the top payer. Do not use tables and do not list every number. "
    "'Unknown payer' is money from claims with no payer name. Never say how many payments or claims "
    "make up an amount unless that count is given. Use only the numbers given and do not "
    "calculate new ones."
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
            temperature=0,  # less creative, more factual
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


def unmatched_note(db: Session):
    """Written by code, not by the AI, so it is always exact."""
    lines = []
    for payment in db.scalars(select(Payment).where(Payment.claim_id.is_(None))):
        account = db.get(Account, payment.account_id)
        hospital = account.hospital_name if account else payment.account_id
        lines.append(
            f"Not included in the totals: ${payment.amount_cents / 100:,.2f} from {hospital} "
            f"(reference {payment.reference}), because no claim {payment.claim_number} exists at this hospital."
        )
    return "\n\n".join(lines)


def has_unknown_amounts(text, figures):
    """True if the text mentions a dollar amount that is not one of our figures."""
    rows = figures["over_time"] + figures["by_hospital"] + figures["by_payer"]
    known = {round(row["amount"], 2) for row in rows} | {figures["total"], figures["this_month"]}
    mentioned = re.findall(r"\$\s?(\d[\d,]*(?:\.\d+)?)", text)
    return any(round(float(amount.replace(",", "")), 2) not in known for amount in mentioned)


@router.post("/dashboard/summary")
def summarize_dashboard(db: Session = Depends(get_db)):
    figures = build_dashboard(db, date.today())
    del figures["unmatched"]  # we report this ourselves, below
    text = ask_model(DASHBOARD_PROMPT, figures)
    if has_unknown_amounts(text, figures):
        raise HTTPException(502, "The AI report had a wrong number, so it is not shown. Please try again.")
    return {"summary": f"{text}\n\n{unmatched_note(db)}".strip()}