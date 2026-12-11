import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from threading import Lock
from zoneinfo import ZoneInfo
from zipfile import BadZipFile

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from openpyxl.utils.exceptions import InvalidFileException

from .datenbank import Datenbankfehler, SqlAnywhereRepository, VERBINDUNGSVARIABLEN
from .excel import ExcelRepository


def configured_repository():
    sql_configured = all(os.getenv(name) for name in VERBINDUNGSVARIABLEN)
    mode = os.getenv("PLANTAFEL_DATA_SOURCE", "sqlanywhere" if sql_configured else "excel").strip().lower()
    if mode == "sqlanywhere":
        return SqlAnywhereRepository()
    if mode != "excel":
        raise Datenbankfehler("PLANTAFEL_DATA_SOURCE muss sqlanywhere oder excel sein.")

    data = Path(os.getenv("PLANTAFEL_DATA_DIR", "data"))
    return ExcelRepository(
        Path(os.getenv("PLANTAFEL_PLAN_FILE", str(data / "Plantafel2.xlsx"))),
        data / "PMProfile.xlsx",
        data / "Kostenstellen.xlsx",
    )


def refresh_snapshot(state):
    try:
        state.snapshot = state.repository.load()
    except Datenbankfehler as exc:
        logging.getLogger(__name__).error("%s", exc)
        return str(exc)
    except (OSError, ValueError, KeyError, BadZipFile, InvalidFileException):
        logging.getLogger(__name__).exception("Excel-Import fehlgeschlagen")
        return "Excel-Import fehlgeschlagen. Prüfen Sie Datei, Blatt und Spalten."
    return None


def create_app(repository=None):
    @asynccontextmanager
    async def lifespan(app):
        load_dotenv(Path(".env"))
        app.state.zone = ZoneInfo(os.getenv("PLANTAFEL_TIMEZONE", "Europe/Berlin"))
        app.state.snapshot = None
        app.state.repository = None
        app.state.refresh_lock = Lock()
        try:
            app.state.repository = repository if repository is not None else configured_repository()
        except Datenbankfehler as exc:
            app.state.load_error = str(exc)
            logging.getLogger(__name__).error("%s", exc)
        else:
            app.state.load_error = refresh_snapshot(app.state)
        yield

    app = FastAPI(title="Plantafel", lifespan=lifespan)

    @app.get("/api/planning")
    def planning(request: Request, refresh: bool = False):
        state = request.app.state
        if refresh and state.repository is not None:
            with state.refresh_lock:
                error = refresh_snapshot(state)
                if error:
                    raise HTTPException(503, error)
                snapshot = state.snapshot
        else:
            snapshot = state.snapshot

        if snapshot is None:
            raise HTTPException(503, state.load_error)
        now = datetime.now(state.zone).replace(tzinfo=None)
        return {
            **snapshot,
            "now": now.isoformat(),
            "timezone": state.zone.key,
            "refresh_on_profile_change": isinstance(state.repository, SqlAnywhereRepository),
        }

    app.mount("/", StaticFiles(directory=Path(__file__).with_name("static"), html=True), name="static")
    return app


app = create_app()
