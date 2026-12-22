"""The claims an analyst should work, most urgent first."""
from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from auth import current_user
from database import get_db
from models import Account, Claim, Payment

APPEAL_DAYS = 180
NOT_YET_APPEALED = {"New", "In Review"}

router = APIRouter()


def appeal_deadline(claim):
    """Returns (deadline, is_estimate). Only claims not yet appealed have a deadline."""
    if claim.status not in NOT_YET_APPEALED:
        return None, False
    # Without a received date we use the denial date: it is earlier, so it is safer.
    start = claim.denial_received_date or claim.denial_date
    if start is None:
        return None, False
    return start + timedelta(days=APPEAL_DAYS), claim.denial_received_date is None


def sort_key(item):
    """1. Open deadlines, soonest first. 2. Everything else. 3. Missed deadlines. Ties: most money owed."""
    days = item["days_left"]
    if days is None:
        return (1, 0, -item["owed"])
    if days < 0:
        return (2, 0, -item["owed"])
    return (0, days, -item["owed"])


def build_worklist(db: Session, today: date):
    paid = dict(
        db.execute(select(Payment.claim_id, func.sum(Payment.amount_cents)).group_by(Payment.claim_id)).all()
    )
    hospitals = dict(db.execute(select(Account.account_id, Account.hospital_name)).all())
    items = []
    for claim in db.scalars(select(Claim).where(Claim.status != "Denied - Final")):
        owed = claim.expected_cents - paid.get(claim.id, 0)
        if owed <= 0:
            continue  # the money has arrived, so there is nothing left to do
        deadline, estimated = appeal_deadline(claim)
        items.append(
            {
                "id": claim.id,
                "claim_number": claim.claim_number,
                "hospital": hospitals.get(claim.account_id),
                "payer": claim.payer_name or "Unknown payer",
                "status": claim.status,
                "owed": owed / 100,
                "appeal_deadline": deadline,
                "deadline_is_estimate": estimated,
                "days_left": (deadline - today).days if deadline else None,
            }
        )
    return sorted(items, key=sort_key)


@router.get("/worklist", dependencies=[Depends(current_user)])
def worklist(db: Session = Depends(get_db)):
    return build_worklist(db, date.today())