"""Starts the API and creates the tables if they do not exist."""
import logging
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, UploadFile
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)
load_dotenv()  # read .env before the modules below look for settings

import models
from ai_summaries import router as ai_router
from auth import current_user, router as auth_router
from claims import router as claims_router
from dashboard import router as dashboard_router
from database import Base, engine, get_db
from importer import import_files
from worklist import router as worklist_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Mini Claims CRM", lifespan=lifespan)
app.include_router(auth_router)
app.include_router(worklist_router)
app.include_router(claims_router)
app.include_router(dashboard_router)
app.include_router(ai_router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/import")
def import_csv(
    files: list[UploadFile],
    db: Session = Depends(get_db),
    user: models.User = Depends(current_user),
):
    logger.info("user %s imported %s file(s)", user.id, len(files))
    return import_files(db, [(f.filename, f.file.read()) for f in files])


@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/docs")


# Make the test page show "Choose File" buttons for uploads.
default_openapi = app.openapi


def openapi_with_file_buttons():
    schema = default_openapi()
    for body in schema["components"]["schemas"].values():
        for field in body.get("properties", {}).values():
            items = field.get("items", {})
            if "contentMediaType" in items:
                del items["contentMediaType"]
                items["format"] = "binary"
    return schema


app.openapi = openapi_with_file_buttons