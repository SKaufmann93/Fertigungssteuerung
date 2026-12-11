from collections import defaultdict
from datetime import datetime


def clean(value):
    if isinstance(value, str):
        value = value.strip()
        if not value or value.upper() == "NULL":
            return None
    return value


def identifier(value):
    return str(value) if value is not None else ""


def timestamp(value):
    if isinstance(value, datetime) and value.tzinfo is None:
        return value
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value)
            if parsed.tzinfo is None:
                return parsed
        except ValueError:
            pass
        for pattern in ("%d.%m.%Y %H:%M:%S", "%d.%m.%Y %H:%M"):
            try:
                return datetime.strptime(value, pattern)
            except ValueError:
                continue
    return None


def resource_order(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return float("inf")


def distinct(entries):
    return list({tuple(sorted(entry.items())): entry for entry in entries}.values())


def build_snapshot(plan_rows, profile_rows=None, resource_rows=None, *, warnings=()):
    warnings = list(warnings)
    profiles = {identifier(row["id"]): row["bez"] for row in profile_rows or ()}
    memberships = {}
    items = defaultdict(list)

    for row in resource_rows or ():
        profile = identifier(row["profil_id"])
        profiles.setdefault(profile, None)
        memberships[profile, identifier(row["kst_id"])] = row

    for row in plan_rows:
        kst = identifier(row["planitem_res_kst_id"])
        nr = identifier(row["nr"])
        if not nr or not kst:
            warnings.append("Zeile ohne Planobjektnummer oder KST übersprungen.")
            continue
        items[nr, identifier(row["planitem_res_lfdnr"]), kst].append(row)
        profile = identifier(row.get("pm_profilpos_profil_id"))
        if not profile:
            continue
        profiles.setdefault(profile, None)
        if resource_rows is None:
            candidate = {"lfdnr": row.get("pm_profilpos_lfdnr"), "kst_status": row.get("kst_status")}
            previous = memberships.get((profile, kst))
            if previous is None or resource_order(candidate["lfdnr"]) < resource_order(previous["lfdnr"]):
                memberships[profile, kst] = candidate

    planning = defaultdict(list)
    for key, group in items.items():
        nr, _, kst = key
        intervals = {
            (timestamp(row["plan_start"]), timestamp(row["plan_ende"]))
            for row in group
        }
        start, end = next(iter(intervals)) if len(intervals) == 1 else (None, None)
        issue = None
        if len(intervals) > 1:
            issue = "Widersprüchliche Start-/Endwerte"
        elif start is None or end is None:
            issue = "Fehlender oder ungültiger Zeitstempel"
        elif end <= start:
            issue = "Ende liegt am oder vor dem Start"
        if issue:
            warnings.append(f"{nr} / {kst}: {issue}")

        fields = ("menge", "tr", "te", "teg", "fix", "bez", "plan_ende_ruest")
        raw = distinct({field: row.get(field) for field in fields} for row in group)
        references = distinct(
            {field: value for field, value in row.items()
             if field.startswith(("planitem_ref_", "bab_", "art_", "pers_", "proz_charg_"))
             or field in {"cf_status_vorafo", "cf_bde_header_nr", "cf_wz_display", "cf_min_bab_koppelprod_nr", "cf_anz_ref"}}
            for row in group
        )
        references.sort(key=lambda ref: tuple(identifier(ref.get("planitem_ref_" + field))
                                              for field in ("bab_nr", "afo_nr", "bab_typ")))
        planning[kst].append({
            "key": key, "nr": nr, "start": start, "end": end, "issue": issue,
            "values": raw, "references": references,
            "intervals": sorted({(identifier(row["plan_start"]), identifier(row["plan_ende"])) for row in group}),
        })

    profile_list = [{"id": code, "name": name} for code, name in sorted(profiles.items()) if code]
    by_profile = defaultdict(list)
    for (profile, kst), row in sorted(memberships.items(), key=lambda entry: (resource_order(entry[1]["lfdnr"]), entry[0][1])):
        if profile and kst:
            by_profile[profile].append({
                "id": kst, "name": row.get("kst_bez"), "status": row.get("kst_status"),
                "items": sorted(planning[kst], key=lambda item: (item["issue"] is not None, item["start"] or datetime.max, item["key"])),
            })

    return {"profiles": profile_list, "resources": by_profile, "warnings": list(dict.fromkeys(warnings))}
