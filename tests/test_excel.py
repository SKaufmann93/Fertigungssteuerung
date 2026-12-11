from openpyxl import Workbook
import pytest
from fastapi.testclient import TestClient

from plantafel.excel import ExcelRepository
from plantafel.main import create_app


def export(path, columns, records, name="xsql_table"):
    book = Workbook()
    sheet = book.active
    sheet.title = name
    sheet.append(columns)
    for record in records:
        sheet.append(record)
    book.save(path)


@pytest.fixture
def repository(tmp_path):
    plan = tmp_path / "Plantafel2.xlsx"
    profiles = tmp_path / "PMProfile.xlsx"
    resources = tmp_path / "Kostenstellen.xlsx"
    columns = ["nr", "planitem_res_lfdnr", "planitem_res_kst_id", "plan_start", "plan_ende",
               "pm_profilpos_profil_id", "pm_profilpos_lfdnr", "planitem_ref_bab_nr", "menge", "art_werkstoff"]
    export(plan, columns, [
        [1, 1, "M0103", "31.12.2026 23:30", "2027-01-01 02:00", "A&B", 2, 12, 4, "Al"],
        [1, 1, "M0103", "31.12.2026 23:30", "2027-01-01 02:00", "X", 1, 12, 4, "Al"],
        [1, 1, "M0103", "31.12.2026 23:30", "2027-01-01 02:00", "X", 1, 12, 4, "Fe"],
        [1, 1, "M0103", "31.12.2026 23:30", "2027-01-01 02:00", "X", 1, 13, 4, "Al"],
        [2, 1, "M0103", "NULL", "", "A&B", 2, None, None, None],
        [3, 1, "M0103", "2027-01-02 12:00", "2027-01-02 08:00", "A&B", 2, None, None, None],
        [4, 1, "M0103", "2027-01-02 09:00", "2027-01-02 10:00", "A&B", 2, None, None, None],
        [4, 1, "M0103", "2027-01-02 10:00", "2027-01-02 11:00", "A&B", 2, None, None, None],
    ])
    export(profiles, ["id", "bez"], [["A&B", "Abkanten"], ["X", "Weitere"], ["LEER", "Leer"]])
    export(resources, ["profil_id", "kst_id", "lfdnr", "kst_bez"], [
        ["A&B", "M0103", 2, "Presse"], ["A&B", "M0102", 2, "Reserve"],
        ["A&B", "M0105", 1, "Erste"], ["X", "M0103", 1, "Presse"],
    ])
    return ExcelRepository(plan, profiles, resources)


def test_grouping_and_resource_order(repository):
    snapshot = repository.load()
    assert [r["id"] for r in snapshot["resources"]["A&B"]] == ["M0105", "M0102", "M0103"]
    reserve, press = snapshot["resources"]["A&B"][1:]
    assert reserve["items"] == []
    assert press["items"] == snapshot["resources"]["X"][0]["items"]
    assert [item["nr"] for item in press["items"]] == ["1", "3", "2", "4"]
    first = press["items"][0]
    assert len(first["references"]) == 3
    assert {ref["art_werkstoff"] for ref in first["references"]} == {"Al", "Fe"}
    assert [value["menge"] for value in first["values"]] == [4]
    assert first["start"].isoformat() == "2026-12-31T23:30:00"
    assert all(item["issue"] for item in press["items"][1:])


def test_missing_master_exports(repository):
    repository.profiles.unlink()
    repository.resources.unlink()
    snapshot = repository.load()
    assert [profile["id"] for profile in snapshot["profiles"]] == ["A&B", "X"]
    assert [r["id"] for r in snapshot["resources"]["A&B"]] == ["M0103"]
    assert any("Unbelegte KST" in warning for warning in snapshot["warnings"])


def test_planning_api(repository):
    with TestClient(create_app(repository)) as client:
        response = client.get("/api/planning")
        assert response.status_code == 200
        payload = response.json()
        assert "LEER" in {profile["id"] for profile in payload["profiles"]}
        assert not payload["resources"].get("LEER")
        assert payload["resources"]["A&B"][2]["items"][0]["end"] == "2027-01-01T02:00:00"
        page = client.get("/")
        assert page.status_code == 200
        assert page.headers["Cache-Control"] == "no-cache"
        assert client.get("/app.js").headers["Cache-Control"] == "no-cache"


def test_invalid_workbook_returns_service_error(repository):
    repository.path.write_bytes(b"not an Excel file")
    with TestClient(create_app(repository)) as client:
        assert client.get("/api/planning").status_code == 503
