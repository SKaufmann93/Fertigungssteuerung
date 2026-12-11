import pytest
import sqlanydb
from fastapi.testclient import TestClient

from plantafel.datenbank import VERBINDUNGSVARIABLEN
from plantafel.main import create_app


@pytest.fixture
def config(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for name in (*VERBINDUNGSVARIABLEN, "PLANTAFEL_DATA_SOURCE"):
        monkeypatch.setenv(name, "")
        monkeypatch.delenv(name)
    return tmp_path / ".env"


def test_api_loads_existing_queries_from_dotenv(config, monkeypatch):
    config.write_text(
        "USER_NAME=testuser\nPASSWORD=testpassword\nMACHINE=sqlserver\n"
        "DATABASE=timeline\nADRESS=erp.test:2638\n"
    )
    results = [
        ("FROM pm_profil ", ["ID", "BEZ"], [("A ", "Montage ")]),
        ("FROM pm_profilpos ", ["PROFIL_ID", "LFDNR", "KST_ID", "KST_BEZ", "KST_STATUS", "KST_TYP"], [
            ("A", 2, "M2", "Montage 2", "PRO", 1),
            ("A", 1, "M1", "Montage 1", "PRO", 1),
        ]),
        ('FROM "planitem"', [
            "NR", "PLANITEM_RES_KST_ID", "PLAN_START", "PLAN_ENDE", "PLANITEM_RES_LFDNR",
            "PM_PROFILPOS_PROFIL_ID", "MENGE", "BAB_ART_NR",
        ], [(42, "M2 ", "2027-02-17 06:35:00.000", "2027-02-17 13:00:00.000", 1, "A", 4, "ART42")] * 2),
    ]
    results.extend([
        *results[:2],
        (*results[2][:2], [(42, "M2", "2027-02-17 06:35:00.000", "2027-02-17 14:00:00.000", 1, "A", 4, "ART42")]),
    ])
    closed = []

    class Cursor:
        def execute(self, query):
            fragment, names, self.data = results.pop(0)
            assert fragment in query
            self.description = [(name,) for name in names]

        def fetchall(self):
            return self.data

        def close(self):
            closed.append("cursor")

    class Connection:
        def cursor(self):
            return Cursor()

        def close(self):
            closed.append("connection")

    def connect(**kwargs):
        assert kwargs == {
            "uid": "testuser", "pwd": "testpassword", "eng": "sqlserver",
            "dbn": "timeline", "host": "erp.test:2638",
        }
        if not results:
            raise sqlanydb.OperationalError("offline")
        return Connection()

    monkeypatch.setattr(sqlanydb, "connect", connect)
    with TestClient(create_app()) as client:
        response = client.get("/api/planning")
        assert response.status_code == 200
        assert response.headers["Cache-Control"] == "no-store"
        data = response.json()
        assert data["data_source"] == "SQL Anywhere"
        assert data["refresh_on_profile_change"] is True
        assert client.get("/api/planning").json()["loaded_at"] == data["loaded_at"]
        assert len(results) == 3

        updated = client.get("/api/planning?refresh=true")
        assert updated.status_code == 200
        refreshed = updated.json()
        assert refreshed["resources"]["A"][1]["items"][0]["end"] == "2027-02-17T14:00:00"
        assert client.get("/api/planning?refresh=true").status_code == 503
        cached = client.get("/api/planning").json()
        assert cached["loaded_at"] == refreshed["loaded_at"]
        assert cached["resources"] == refreshed["resources"]

    assert not results
    assert closed == ["cursor", "connection"] * 6
    assert data["warnings"] == []
    assert data["profiles"] == [{"id": "A", "name": "Montage"}]
    reserve, montage = data["resources"]["A"]
    assert reserve["id"] == "M1" and reserve["items"] == []
    assert montage["id"] == "M2" and montage["name"] == "Montage 2"
    assert len(montage["items"]) == 1
    item = montage["items"][0]
    assert item["start"] == "2027-02-17T06:35:00"
    assert item["end"] == "2027-02-17T13:00:00"
    assert item["references"][0]["bab_art_nr"] == "ART42"


def test_sql_mode_with_missing_settings_reports_503(config, monkeypatch):
    config.write_text("PLANTAFEL_DATA_SOURCE=sqlanywhere\nUSER_NAME=demo\n")
    monkeypatch.setattr(sqlanydb, "connect", lambda **_: pytest.fail("unexpected database connection"))
    with TestClient(create_app()) as client:
        response = client.get("/api/planning")
        assert response.status_code == 503
        assert "PASSWORD" in response.json()["detail"]
        assert "demo" not in response.json()["detail"]


def test_query_failure_closes_resources_and_omits_driver_details(config, monkeypatch, caplog):
    config.write_text("PLANTAFEL_DATA_SOURCE=sqlanywhere\n" + "\n".join(f"{key}=demo" for key in VERBINDUNGSVARIABLEN))
    closed = []

    class FailingCursor:
        def execute(self, _query):
            raise sqlanydb.OperationalError("sensitive driver detail")

        def close(self):
            closed.append("cursor")

    class Connection:
        def cursor(self):
            return FailingCursor()

        def close(self):
            closed.append("connection")

    monkeypatch.setattr(sqlanydb, "connect", lambda **_: Connection())
    with TestClient(create_app()) as client:
        response = client.get("/api/planning")
        assert response.status_code == 503
        assert "SQL-Anywhere-Abfrage fehlgeschlagen" in response.json()["detail"]
        assert "sensitive driver detail" not in response.text

    assert "sensitive driver detail" not in caplog.text
    assert closed == ["cursor", "connection"]


def test_excel_mode_does_not_connect_with_database_settings(config, monkeypatch):
    config.write_text("PLANTAFEL_DATA_SOURCE=excel\n" + "\n".join(f"{key}=demo" for key in VERBINDUNGSVARIABLEN))
    monkeypatch.setattr(sqlanydb, "connect", lambda **_: pytest.fail("unexpected database connection"))
    with TestClient(create_app()) as client:
        response = client.get("/api/planning")
        assert response.status_code == 200
        assert response.json()["data_source"] == "Excel"
        assert response.json()["refresh_on_profile_change"] is False
        assert any("Plantafel2.xlsx fehlt" in message for message in response.json()["warnings"])
        assert client.get("/api/planning?refresh=true").status_code == 200
