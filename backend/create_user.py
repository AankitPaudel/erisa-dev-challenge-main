"""Creates an analyst account. Run: python create_user.py"""
from getpass import getpass

from auth import passwords
from database import Base, SessionLocal, engine
from models import User

Base.metadata.create_all(engine)
username = input("Username: ").strip()
full_name = input("Full name: ").strip()
password = getpass("Password (hidden while you type): ")

with SessionLocal() as db:
    db.add(User(username=username, full_name=full_name, password_hash=passwords.hash(password)))
    db.commit()
print("User created.")