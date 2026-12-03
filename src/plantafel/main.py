import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from openpyxl.utils.exceptions import InvalidFileException
from zipfile import BadZipFile

from .excel import ExcelRepository


def create_app(repository=None):
    @asynccontextmanager
    async def lifespan(app):
        data = Path(os.getenv("PLANTAFEL_DATA_DIR", "data"))
        source = repository or ExcelRepository(
            Path(os.getenv("PLANTAFEL_PLAN_FILE", str(data / "Plantafel2.xlsx"))),
            data / "PMProfile.xlsx",
            data / "Kostenstellen.xlsx",
        )
        app.state.zone = ZoneInfo(os.getenv("PLANTAFEL_TIMEZONE", "Europe/Berlin"))
        try:
            app.state.snapshot = source.load()
        except (OSError, ValueError, KeyError, BadZipFile, InvalidFileException):
            logging.getLogger(__name__).exception("Excel-Import fehlgeschlagen")
            app.state.snapshot = None
        yield

    app = FastAPI(title="Plantafel", lifespan=lifespan)

    @app.get("/api/planning")
    def planning(request: Request):
        snapshot = request.app.state.snapshot
        if snapshot is None:
            raise HTTPException(503, "Excel-Import fehlgeschlagen. Prüfen Sie Datei, Blatt und Spalten.")
        now = datetime.now(request.app.state.zone).replace(tzinfo=None)
        return {**snapshot, "now": now.isoformat(), "timezone": request.app.state.zone.key}

    app.mount("/", StaticFiles(directory=Path(__file__).with_name("static"), html=True), name="static")
    return app


app = create_app()
