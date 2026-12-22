"""One claim: view it, log work on it, correct an entry and change its status."""
import logging
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from auth import current_user
from database import get_db
from models import Account, Activity, Claim, Payment, StatusChange, User
from worklist import appeal_deadline

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/claims", dependencies=[Depends(current_user)])


class ActivityIn(BaseModel):
    type: Literal["Call", "Email", "Chat", "Note"]
    note: str = Field(min_length=1, max_length=4000)


class StatusIn(BaseModel):
    status: Literal["New", "In Review", "Appealed", "Paid", "Denied - Final"]
    reason: str | None = None


def get_claim(claim_id: int, db: Session = Depends(get_db)) -> Claim:
    claim = db.get(Claim, claim_id)
    if claim is None:
        raise HTTPException(404, "Claim not found")
    return claim


def as_dict(row):
    return {column.name: getattr(row, column.name) for column in row.__table__.columns}


def rows_for(db, model, claim_id, order_by):
    return [as_dict(r) for r in db.scalars(select(model).where(model.claim_id == claim_id).order_by(order_by, model.id))]


def status_history(db, claim_id):
    """Each change, with the name of the person who made it."""
    changes = rows_for(db, StatusChange, claim_id, StatusChange.changed_at)
    for change in changes:
        change["changed_by"] = db.get(User, change["user_id"]).full_name
    return changes


@router.get("")
def find_claims(search: str = "", db: Session = Depends(get_db)):
    """All claims, including paid and denied ones, so they can be opened again."""
    query = (
        select(Claim.id, Claim.claim_number, Claim.status, Account.hospital_name.label("hospital"))
        .join(Account, Claim.account_id == Account.account_id)
        .where(Claim.claim_number.contains(search.strip().upper()))
        .order_by(Claim.claim_number)
        .limit(100)
    )
    return [dict(row._mapping) for row in db.execute(query)]


@router.get("/{claim_id}")
def view_claim(claim: Claim = Depends(get_claim), db: Session = Depends(get_db)):
    return {
        "claim": as_dict(claim),
        "hospital": db.get(Account, claim.account_id).hospital_name,
        "appeal_deadline": appeal_deadline(claim)[0],
        "payments": rows_for(db, Payment, claim.id, Payment.payment_date),
        "activities": rows_for(db, Activity, claim.id, Activity.activity_date),
        "status_history": status_history(db, claim.id),
    }


@router.post("/{claim_id}/activities", status_code=201)
def add_activity(
    entry: ActivityIn,
    claim: Claim = Depends(get_claim),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    activity = Activity(claim_id=claim.id, activity_date=date.today(), author=user.full_name, **entry.model_dump())
    db.add(activity)
    db.commit()
    return as_dict(activity)


@router.post("/{claim_id}/activities/{activity_id}/correct", status_code=201)
def correct_activity(
    activity_id: int,
    entry: ActivityIn,
    claim: Claim = Depends(get_claim),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    """The old entry is kept. The new one says which entry it replaces."""
    old = db.get(Activity, activity_id)
    if old is None or old.claim_id != claim.id:
        raise HTTPException(404, "Entry not found on this claim")
    if db.scalar(select(Activity.id).filter_by(corrects_id=old.id)):
        raise HTTPException(409, "This entry was already corrected. Correct the newest version.")
    new = Activity(
        claim_id=claim.id,
        activity_date=old.activity_date,
        author=user.full_name,
        corrects_id=old.id,
        **entry.model_dump(),
    )
    db.add(new)
    db.commit()
    return as_dict(new)


@router.post("/{claim_id}/status")
def change_status(
    change: StatusIn,
    claim: Claim = Depends(get_claim),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    reason = (change.reason or "").strip() or None
    if change.status == claim.status:
        raise HTTPException(400, f"The claim is already '{claim.status}'")
    if claim.status == "Denied - Final" and reason is None:
        raise HTTPException(400, "Please say why you are reopening this claim")
    if change.status == "Paid":
        received = sum(p.amount_cents for p in db.scalars(select(Payment).filter_by(claim_id=claim.id)))
        if received < claim.expected_cents:
            raise HTTPException(400, "A claim is Paid only after the full payment has arrived")
    db.add(
        StatusChange(
            claim_id=claim.id, old_status=claim.status, new_status=change.status, reason=reason, user_id=user.id
        )
    )
    claim.status = change.status
    db.commit()
    logger.info("user %s changed claim %s to %s", user.id, claim.id, change.status)
    return as_dict(claim)