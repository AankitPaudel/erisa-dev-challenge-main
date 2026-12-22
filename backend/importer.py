"""Reads hospital CSV files, cleans them and saves them. Safe to run more than once."""
import csv
import io
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from models import Account, Activity, Claim, Payment, StatusChange

STATUSES = {"New", "In Review", "Appealed", "Paid", "Denied - Final"}


def clean_text(value):
    return " ".join((value or "").split())


def clean_claim_number(value):
    """'  001895285' and '1895285' are the same claim; so are '437517a' and '437517A'."""
    number = clean_text(value).upper().lstrip("0")
    if not number:
        raise ValueError("claim number is blank")
    return number


def clean_status(value):
    """Accepts 'new', 'NEW' or 'denied-final' and returns the standard spelling."""
    key = "".join((value or "").split()).lower()
    for status in STATUSES:
        if status.replace(" ", "").lower() == key:
            return status
    raise ValueError(f"unknown status '{value}'")


def clean_payer(value):
    name = clean_text(value)
    if name.isupper():
        name = name.title()
    return name or None


def parse_date(value):
    """Accepts 2026-08-24 or 08/24/2026. Blank and placeholder dates (before 2000) become None."""
    text = clean_text(value)
    if not text:
        return None
    pattern = "%m/%d/%Y" if "/" in text else "%Y-%m-%d"
    parsed = datetime.strptime(text, pattern).date()
    return parsed if parsed >= date(2000, 1, 1) else None


def required_date(value):
    parsed = parse_date(value)
    if parsed is None:
        raise ValueError(f"date is missing or invalid: '{value}'")
    return parsed


def parse_cents(value):
    """'$27,118.42' becomes 2711842."""
    text = clean_text(value).replace("$", "").replace(",", "")
    amount = Decimal(text) if text.replace(".", "", 1).lstrip("-").isdigit() else None
    if amount is None:
        raise ValueError(f"not an amount: '{value}'")
    return int(round(amount * 100))


def find_claim(db: Session, account_id, claim_number):
    return db.scalar(select(Claim).filter_by(account_id=account_id, claim_number=claim_number))


def import_account(db, row):
    db.merge(Account(**{key: clean_text(row[key]) for key in ("account_id", "hospital_name", "city", "state")}))
    return "saved"


def import_claim(db, row):
    account_id = clean_text(row["account_id"])
    if db.get(Account, account_id) is None:
        raise ValueError(f"unknown hospital '{account_id}'")
    status = clean_status(row["status"])

    values = dict(
        account_id=account_id,
        claim_number=clean_claim_number(row["claim_number"]),
        patient_ref=clean_text(row["patient_ref"]),
        payer_name=clean_payer(row["payer_name"]),
        date_of_service=parse_date(row["date_of_service"]),
        billed_cents=parse_cents(row["billed_amount"]),
        expected_cents=parse_cents(row["expected_amount"]),
        denial_date=parse_date(row["denial_date"]),
        denial_received_date=parse_date(row["denial_received_date"]),
        denial_reason=clean_text(row["denial_reason"]),
        status=status,
        next_follow_up=parse_date(row["next_follow_up"]),
        source_created_at=datetime.fromisoformat(clean_text(row["created_at"])),
    )

    claim = find_claim(db, account_id, values["claim_number"])
    if claim is None:
        db.add(Claim(**values))
        return "saved"
    if values["source_created_at"] <= claim.source_created_at:
        return "skipped"  # we already have this version or a newer one

    # Do not undo a status an analyst set after this version was created.
    changed = db.scalar(
        select(StatusChange.id).where(
            StatusChange.claim_id == claim.id, StatusChange.changed_at > values["source_created_at"]
        )
    )
    if changed:
        del values["status"], values["next_follow_up"]
    for key, value in values.items():
        setattr(claim, key, value)
    return "updated"


def import_payment(db, row):
    account_id = clean_text(row["account_id"])
    reference = clean_text(row["reference"]).upper()
    if not reference:
        raise ValueError("payment reference is blank")
    if db.scalar(select(Payment.id).filter_by(account_id=account_id, reference=reference)):
        return "skipped"
    claim_number = clean_claim_number(row["claim_number"])
    claim = find_claim(db, account_id, claim_number)
    db.add(
        Payment(
            account_id=account_id,
            claim_number=claim_number,
            claim_id=claim.id if claim else None,
            payment_date=required_date(row["payment_date"]),
            amount_cents=parse_cents(row["amount"]),
            reference=reference,
        )
    )
    return "saved" if claim else "unmatched"


def import_activity(db, row):
    claim = find_claim(db, clean_text(row["account_id"]), clean_claim_number(row["claim_number"]))
    if claim is None:
        raise ValueError(f"no claim '{row['claim_number']}' at this hospital")
    values = dict(
        claim_id=claim.id,
        activity_date=required_date(row["activity_date"]),
        type=clean_text(row["type"]),
        author=clean_text(row["author"]),
        note=clean_text(row["note"]),
    )
    if db.scalar(select(Activity.id).filter_by(**values).limit(1)):
        return "skipped"
    db.add(Activity(**values))
    return "saved"


# Order matters: hospitals first, then claims, then the things that belong to claims.
# Each file type is recognised by its columns, so the file name does not matter.
FILE_TYPES = [
    ("accounts", {"account_id", "hospital_name", "city", "state"}, import_account),
    ("claims", {"account_id", "claim_number", "patient_ref", "payer_name", "date_of_service",
                "billed_amount", "expected_amount", "denial_date", "denial_received_date",
                "denial_reason", "status", "next_follow_up", "created_at"}, import_claim),
    ("payments", {"account_id", "claim_number", "payment_date", "amount", "reference"}, import_payment),
    ("activities", {"account_id", "claim_number", "activity_date", "type", "author", "note"}, import_activity),
]


def import_files(db: Session, files: list[tuple[str, bytes]]):
    """files is a list of (file name, file content). Returns a report for each file."""
    parsed, reports = [], []
    for name, content in files:
        try:
            reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
            columns = set(reader.fieldnames or [])
            order = next((i for i, (_, needed, _) in enumerate(FILE_TYPES) if needed <= columns), None)
            if order is None:
                raise ValueError("columns do not match any known file type")
            parsed.append((order, name, list(reader)))
        except (UnicodeDecodeError, ValueError, csv.Error) as error:
            reports.append({"file": name, "errors": [str(error)]})

    for order, name, rows in sorted(parsed, key=lambda item: item[0]):
        kind, _, handler = FILE_TYPES[order]
        report = {"file": name, "type": kind, "saved": 0, "updated": 0, "skipped": 0, "unmatched": 0, "errors": []}
        for line, row in enumerate(rows, start=2):
            try:
                report[handler(db, row)] += 1
            except (ValueError, TypeError, ArithmeticError) as error:
                report["errors"].append(f"line {line}: {error}")
        reports.append(report)

    # A payment may arrive before its claim, so try to match the waiting ones again.
    for payment in db.scalars(select(Payment).where(Payment.claim_id.is_(None))):
        claim = find_claim(db, payment.account_id, payment.claim_number)
        if claim:
            payment.claim_id = claim.id

    db.commit()
    return reports