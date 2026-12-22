"""Sign-in: passwords are stored only as hashes, and each request carries a signed token."""
import logging
import os
import secrets
import time
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from models import User

# Set SECRET_KEY in real use. Without it, everyone is signed out when the app restarts.
SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
TOKEN_HOURS = 8  # one working day

MAX_FAILURES = 5
LOCK_SECONDS = 15 * 60

logger = logging.getLogger(__name__)
failures: dict[str, list[float]] = {}  # username -> times of recent wrong passwords
passwords = PasswordHash.recommended()
token_from_request = OAuth2PasswordBearer(tokenUrl="login")
router = APIRouter()


@router.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    recent = [t for t in failures.get(form.username, []) if time.time() - t < LOCK_SECONDS]
    if len(recent) >= MAX_FAILURES:
        raise HTTPException(429, "Too many wrong passwords. Please wait 15 minutes.")
    user = db.scalar(select(User).filter_by(username=form.username))
    if user is None or not passwords.verify(form.password, user.password_hash):
        failures[form.username] = recent + [time.time()]
        logger.warning("failed sign-in")
        raise HTTPException(401, "Wrong username or password")
    failures.pop(form.username, None)
    logger.info("user %s signed in", user.id)
    expires = datetime.now(timezone.utc) + timedelta(hours=TOKEN_HOURS)
    token = jwt.encode({"sub": str(user.id), "exp": expires}, SECRET_KEY, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer"}


def current_user(token: str = Depends(token_from_request), db: Session = Depends(get_db)) -> User:
    """Add this to any endpoint that needs a signed-in analyst."""
    try:
        user_id = int(jwt.decode(token, SECRET_KEY, algorithms=["HS256"])["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise HTTPException(401, "Please sign in again")
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(401, "Please sign in again")
    return user