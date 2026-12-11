from pathlib import Path

from openpyxl import load_workbook

from .planning import build_snapshot, clean


def rows(path, required, sheet=None):
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        table = book[sheet] if sheet else book.active
        values = table.values
        headers = [str(cell).strip().lower() for cell in next(values, ())]
        missing = required - set(headers)
        if missing:
            raise ValueError(f"{path.name}: Fehlende Spalten {', '.join(sorted(missing))}")
        for values_row in values:
            row = {key: clean(value) for key, value in zip(headers, values_row)}
            if any(value is not None for value in row.values()):
                yield row
    finally:
        book.close()


class ExcelRepository:
    def __init__(self, path: Path, profiles: Path, resources: Path):
        self.path = path
        self.profiles = profiles
        self.resources = resources

    def load(self):
        warnings = []
        profile_rows = None
        resource_rows = None
        plan_rows = []

        if self.profiles.is_file():
            profile_rows = rows(self.profiles, {"id", "bez"})
        else:
            warnings.append("PMProfile.xlsx fehlt. Profilstammdaten sind unvollständig.")

        if self.resources.is_file():
            resource_rows = rows(self.resources, {"profil_id", "kst_id", "lfdnr"})
        else:
            warnings.append("Kostenstellen.xlsx fehlt. Unbelegte KST und KST-Bezeichnungen können fehlen.")

        if self.path.is_file():
            required = {"nr", "planitem_res_kst_id", "planitem_res_lfdnr", "plan_start", "plan_ende"}
            plan_rows = rows(self.path, required, "xsql_table")
        else:
            warnings.append("Plantafel2.xlsx fehlt. Es sind keine Planungsobjekte geladen.")

        return build_snapshot(plan_rows, profile_rows, resource_rows, warnings=warnings)
