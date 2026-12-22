"""Loads the sample CSV files from the data folder. Run: python load_sample_data.py"""
from pathlib import Path

from database import Base, SessionLocal, engine
from importer import import_files

DATA_FOLDER = Path(__file__).parent.parent / "data"

Base.metadata.create_all(engine)
files = [(path.name, path.read_bytes()) for path in DATA_FOLDER.glob("*.csv")]

with SessionLocal() as db:
    for report in import_files(db, files):
        print(report)