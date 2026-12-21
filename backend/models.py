"""Database tables. Money is stored in cents (whole numbers) to avoid rounding errors."""
from datetime import date, datetime, timezone

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


def now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]
    full_name: Mapped[str]


class Account(Base):
    __tablename__ = "accounts"
    account_id: Mapped[str] = mapped_column(primary_key=True)
    hospital_name: Mapped[str]
    city: Mapped[str]
    state: Mapped[str]


class Claim(Base):
    __tablename__ = "claims"
    # The same claim number can exist at two different hospitals.
    __table_args__ = (UniqueConstraint("account_id", "claim_number"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.account_id"))
    claim_number: Mapped[str]
    patient_ref: Mapped[str]
    payer_name: Mapped[str | None]
    date_of_service: Mapped[date | None]
    billed_cents: Mapped[int]
    expected_cents: Mapped[int]
    denial_date: Mapped[date | None]
    denial_received_date: Mapped[date | None]
    denial_reason: Mapped[str]
    status: Mapped[str]
    next_follow_up: Mapped[date | None]
    source_created_at: Mapped[datetime]  # decides which version is newest


class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (UniqueConstraint("account_id", "reference"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[str]
    claim_number: Mapped[str]
    # Empty when no claim matches the payment.
    claim_id: Mapped[int | None] = mapped_column(ForeignKey("claims.id"))
    payment_date: Mapped[date]
    amount_cents: Mapped[int]
    reference: Mapped[str]


class Activity(Base):
    __tablename__ = "activities"
    id: Mapped[int] = mapped_column(primary_key=True)
    claim_id: Mapped[int] = mapped_column(ForeignKey("claims.id"))
    activity_date: Mapped[date]
    type: Mapped[str]
    author: Mapped[str]
    note: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(default=now)
    # A correction points to the entry it replaces, so nothing is erased.
    corrects_id: Mapped[int | None] = mapped_column(ForeignKey("activities.id"))


class StatusChange(Base):
    __tablename__ = "status_history"
    id: Mapped[int] = mapped_column(primary_key=True)
    claim_id: Mapped[int] = mapped_column(ForeignKey("claims.id"))
    old_status: Mapped[str]
    new_status: Mapped[str]
    reason: Mapped[str | None]
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    changed_at: Mapped[datetime] = mapped_column(default=now)