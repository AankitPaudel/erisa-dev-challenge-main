"""Used for the hosted demo: one server for both the API and the built React screens."""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select

from main import app as api
from auth import passwords
from database import Base, SessionLocal, engine
from importer import import_files
from models import User

ROOT = Path(__file__).parent.parent
SCREENS = ROOT / "frontend" / "dist"


def prepare_demo():
    """The free host loses its files on restart, so rebuild the demo data every time."""
    Base.metadata.create_all(engine)
    username, password = os.getenv("DEMO_USERNAME"), os.getenv("DEMO_PASSWORD")
    with SessionLocal() as db:
        import_files(db, [(path.name, path.read_bytes()) for path in (ROOT / "data").glob("*.csv")])
        if username and password and not db.scalar(select(User).filter_by(username=username)):
            db.add(User(username=username, full_name="Demo Analyst", password_hash=passwords.hash(password)))
            db.commit()


@asynccontextmanager
async def lifespan(site: FastAPI):
    prepare_demo()
    yield


site = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
site.mount("/api", api)
site.mount("/assets", StaticFiles(directory=SCREENS / "assets"))


@site.get("/{path:path}")
def screens(path: str):
    return FileResponse(SCREENS / "index.html")  # React decides which screen to show