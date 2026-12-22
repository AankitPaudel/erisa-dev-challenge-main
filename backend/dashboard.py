"""Money recovered. Only payments that actually arrived are counted."""
from collections import defaultdict
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from auth import current_user
from database import get_db
from models import Account, Claim, Payment

router = APIRouter()


def biggest_first(totals):
    return [{"name": name, "amount": cents / 100} for name, cents in sorted(totals.items(), key=lambda t: -t[1])]


def build_dashboard(db: Session, today: date):
    rows = db.execute(
        select(Payment.payment_date, Payment.amount_cents, Account.hospital_name, Claim.payer_name)
        .join(Claim, Payment.claim_id == Claim.id)
        .join(Account, Claim.account_id == Account.account_id)
    ).all()

    months, hospitals, payers = defaultdict(int), defaultdict(int), defaultdict(int)
    for paid_on, cents, hospital, payer in rows:
        months[paid_on.strftime("%Y-%m")] += cents
        hospitals[hospital] += cents
        payers[payer or "Unknown payer"] += cents

    unmatched = db.scalars(select(Payment.amount_cents).where(Payment.claim_id.is_(None))).all()
    return {
        "total": sum(months.values()) / 100,
        "this_month": months.get(today.strftime("%Y-%m"), 0) / 100,
        "over_time": [{"month": month, "amount": months[month] / 100} for month in sorted(months)],
        "by_hospital": biggest_first(hospitals),
        "by_payer": biggest_first(payers),
        # Shown separately so this money is noticed, not guessed at.
        "unmatched": {"count": len(unmatched), "amount": sum(unmatched) / 100},
    }


@router.get("/dashboard", dependencies=[Depends(current_user)])
def dashboard(db: Session = Depends(get_db)):
    return build_dashboard(db, date.today())