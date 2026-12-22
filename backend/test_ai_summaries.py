from ai_summaries import has_unknown_amounts

FIGURES = {
    "total": 300.5,
    "this_month": 0.0,
    "over_time": [{"month": "2026-11", "amount": 300.5}],
    "by_hospital": [{"name": "A", "amount": 300.5}],
    "by_payer": [{"name": "B", "amount": 300.5}],
}


def test_real_amounts_are_accepted():
    assert not has_unknown_amounts("We recovered $300.50 in total and $0.00 this month.", FIGURES)


def test_invented_amounts_are_rejected():
    assert has_unknown_amounts("We recovered $999.00.", FIGURES)