import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from database import Base
from importer import import_files
from models import Claim, Payment

ACCOUNTS = b"account_id,hospital_name,city,state\nH01,Test Hospital,Plano,TX\n"
CLAIM_HEADER = (
    "account_id,claim_number,patient_ref,payer_name,date_of_service,billed_amount,expected_amount,"
    "denial_date,denial_received_date,denial_reason,status,next_follow_up,created_at\n"
)


def claim_file(number, expected, status, created_at):
    row = f'H01,{number},PT-1,Payer,2026-01-01,500,"{expected}",02/01/2026,2026-02-05,Reason,{status},,{created_at}\n'
    return (CLAIM_HEADER + row).encode()


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        import_files(session, [("accounts.csv", ACCOUNTS)])
        yield session


def load(db, content):
    return import_files(db, [("file.csv", content)])[0]


def test_newest_version_wins_even_when_written_differently(db):
    load(db, claim_file("00123a", "$1,000.00", "New", "2026-03-02T10:00"))
    load(db, claim_file("123A", "$1.00", "New", "2026-03-01T10:00"))  # older copy
    claim = db.scalars(select(Claim)).one()
    assert claim.expected_cents == 100000


def test_status_spelling_is_forgiven(db):
    load(db, claim_file("1", "10", "denied-final", "2026-03-01T10:00"))
    assert db.scalars(select(Claim)).one().status == "Denied - Final"


def test_bad_row_is_reported(db):
    report = load(db, claim_file("1", "ten dollars", "New", "2026-03-01T10:00"))
    assert report["errors"] and report["saved"] == 0


def test_same_payment_is_counted_once(db):
    payments = b"account_id,claim_number,payment_date,amount,reference\nH01,1,2026-04-01,10,abc\nH01,1,2026-04-01,10, ABC \n"
    load(db, payments)
    assert db.scalar(select(func.count()).select_from(Payment)) == 1