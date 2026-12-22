import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from claims import StatusIn, change_status
from database import Base
from models import Claim, User


@pytest.fixture
def db():
    engine = create_engine("sqlite://")  # a temporary database in memory
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def make_claim(status):
    return Claim(id=1, status=status, expected_cents=10000)


def test_reopening_a_final_denial_needs_a_reason(db):
    with pytest.raises(HTTPException) as error:
        change_status(StatusIn(status="In Review", reason="  "), make_claim("Denied - Final"), db, User(id=1))
    assert error.value.status_code == 400


def test_cannot_mark_paid_before_the_money_arrives(db):
    with pytest.raises(HTTPException) as error:
        change_status(StatusIn(status="Paid"), make_claim("Appealed"), db, User(id=1))
    assert error.value.status_code == 400