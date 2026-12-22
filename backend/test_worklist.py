from datetime import date

from models import Claim
from worklist import appeal_deadline, sort_key


def test_deadline_is_180_days_after_the_letter_arrived():
    claim = Claim(status="New", denial_received_date=date(2026, 1, 1), denial_date=date(2025, 12, 20))
    assert appeal_deadline(claim) == (date(2026, 6, 30), False)


def test_missing_received_date_uses_denial_date_and_says_so():
    claim = Claim(status="New", denial_received_date=None, denial_date=date(2026, 1, 1))
    assert appeal_deadline(claim) == (date(2026, 6, 30), True)


def test_soonest_deadline_first_then_money_and_missed_last():
    items = [
        {"name": "missed", "days_left": -3, "owed": 900},
        {"name": "appealed", "days_left": None, "owed": 800},
        {"name": "later", "days_left": 30, "owed": 700},
        {"name": "soon_small", "days_left": 5, "owed": 10},
        {"name": "soon_big", "days_left": 5, "owed": 500},
    ]
    order = [item["name"] for item in sorted(items, key=sort_key)]
    assert order == ["soon_big", "soon_small", "later", "appealed", "missed"]