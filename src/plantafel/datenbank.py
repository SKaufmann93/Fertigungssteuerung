import os
from contextlib import closing, nullcontext
from pathlib import Path

import sqlanydb
from dotenv import load_dotenv

from .planning import build_snapshot, clean


VERBINDUNGSVARIABLEN = ("USER_NAME", "PASSWORD", "MACHINE", "DATABASE", "ADRESS")


class Datenbankfehler(RuntimeError):
    pass


def _dll_verzeichnis():
    if os.name != "nt":
        return nullcontext()

    pfad = os.getenv("SQLANY_API_DLL")
    if pfad:
        dll = Path(pfad).expanduser().resolve()
        if not dll.is_file():
            raise Datenbankfehler("SQLANY_API_DLL muss auf die installierte dbcapi.dll zeigen.")
    else:
        dll = Path(os.getenv("ProgramFiles", r"C:\Program Files")) / "SQL Anywhere 17" / "Bin64" / "dbcapi.dll"
        if not dll.is_file():
            return nullcontext()  # sqlanydb kann auch über SQLANY17 suchen.

    os.environ["SQLANY_API_DLL"] = str(dll)
    return os.add_dll_directory(str(dll.parent))


def erstelle_verbindung(name=None, password=None, machine=None, database=None, adress=None):
    load_dotenv(Path(".env"))
    argumente = (name, password, machine, database, adress)
    werte = [wert or os.getenv(variable) for wert, variable in zip(argumente, VERBINDUNGSVARIABLEN)]
    fehlend = [variable for variable, wert in zip(VERBINDUNGSVARIABLEN, werte) if not wert]
    if fehlend:
        raise Datenbankfehler("Fehlende SQL-Anywhere-Einstellungen: " + ", ".join(fehlend))

    with _dll_verzeichnis():
        return sqlanydb.connect(**dict(zip(("uid", "pwd", "eng", "dbn", "host"), werte)))


def _ergebnis(cursor, als_dict):
    if not als_dict:
        return cursor.fetchall()
    spalten = [feld[0].strip().lower() for feld in cursor.description]
    return [
        {name: clean(wert) for name, wert in zip(spalten, zeile, strict=True)}
        for zeile in cursor.fetchall()
    ]


def fertigungsplanung_abfragen(name=None, password=None, machine=None, database=None, adress=None, *, als_dict=False):
    with closing(erstelle_verbindung(name, password, machine, database, adress)) as conn:
        with closing(conn.cursor()) as cursor:
            cursor.execute(
                    """
                    SELECT
                        "planitem"."nr",
                        "planitem_res"."kst_id" AS 'planitem_res_kst_id',
                        "planitem"."plan_start",
                        "planitem"."plan_ende",
                        "planitem"."menge",
                        "planitem"."tr",
                        "planitem"."te",
                        "planitem"."teg",
                        "planitem"."bez",
                        "planitem"."fix",
                        "planitem"."tr_jn",
                        "planitem"."material_termin",
                        "planitem_ref"."bab_typ" AS 'planitem_ref_bab_typ',
                        "planitem_ref"."bab_nr" AS 'planitem_ref_bab_nr',
                        "planitem_ref"."afo_nr" AS 'planitem_ref_afo_nr',
                        "planitem_ref"."menge" AS 'planitem_ref_menge',
                        "planitem"."status",
                        "planitem"."level",
                        "planitem"."prio",
                        "planitem"."plan_termin",
                        "planitem"."tf",
                        "planitem"."plan_modus",
                        "planitem"."plan_art",
                        "planitem"."plan_deadline",
                        "planitem"."prio2",
                        "planitem"."gruppe",
                        "planitem"."fruehest_start",
                        "planitem"."fruehest_start_grund",
                        "planitem"."spaetest_end",
                        "planitem"."spaetest_end_grund",
                        "planitem"."stueck_pro_te",
                        "planitem"."wz_termin",
                        "planitem"."plan_ende_ruest",
                        "pm_profilpos"."lfdnr" AS 'pm_profilpos_lfdnr',
                        "pm_profilpos"."profil_id" AS 'pm_profilpos_profil_id',
                        "pers"."name1" AS 'pers_name1',
                        "planitem"."merge_type",
                        "kst"."status" AS 'kst_status',
                        "art"."suchwort" AS 'art_suchwort',
                        "art"."werkstoff" AS 'art_werkstoff',
                        "planitem_ref"."typ" AS 'planitem_ref_typ',
                        "bab"."art_nr" AS 'bab_art_nr',
                        "bab"."artbez1" AS 'bab_artbez1',
                        "bab"."pers_typ" AS 'bab_pers_typ',
                        "bab"."pers_nr" AS 'bab_pers_nr',
                        "bab"."menge_bab" AS 'bab_menge_bab',
                        "bab"."sperre" AS 'bab_sperre',
                        "bab_afo"."rueckm_menge" AS 'bab_afo_rueckm_menge',
                        "bab_afo"."ausschuss" AS 'bab_afo_ausschuss',
                        "bab_afo"."umlauf_menge" AS 'bab_afo_umlauf_menge',
                        "bab_afo"."freig_menge" AS 'bab_afo_freig_menge',
                        "bab_afo"."freig_status" AS 'bab_afo_freig_status',
                        "bab_afo"."gewicht" AS 'bab_afo_gewicht',
                        "bab_afo"."gesperrt_menge" AS 'bab_afo_gesperrt_menge',
                        "bab"."art" AS 'bab_art',
                        "bab"."suchwort" AS 'bab_suchwort',
                        "bab"."liefertermin" AS 'bab_liefertermin',
                        "pers"."suchwort" AS 'pers_suchwort',
                        "bab_afo"."proz_charg_untertyp" AS 'bab_afo_proz_charg_untertyp',
                        "proz_charg_untertyp"."bez" AS 'proz_charg_untertyp_bez',
                        "bab"."zeich_nr" AS 'bab_zeich_nr',
                        "bab_afo"."arbgkat_nr" AS 'bab_afo_arbgkat_nr',
                        "bab_afo"."bez1" AS 'bab_afo_bez1',
                        "planitem"."auto",
                        "planitem"."split_type",
                        "bab_afo"."status" AS 'bab_afo_status',
                        "bab"."kpbab_typ" AS 'bab_kpbab_typ',
                        "bab"."wz" AS 'bab_wz',
                        "planitem_res"."bab_res_lfdnr" AS 'planitem_res_bab_res_lfdnr',
                        "planitem_res"."lfdnr" AS 'planitem_res_lfdnr',
                        "bab"."artbez2" AS 'bab_artbez2',
                        "bab"."gefertigt" AS 'bab_gefertigt',
                        "bab_afo"."programm_id" AS 'bab_afo_programm_id',
                        "bab"."aus_arbpl_nr" AS 'bab_aus_arbpl_nr',
                        (CAST ('#00FFFFFF' as CHAR(10))) AS "cf_farbe",
                        (CAST ('' as CHAR(200))) AS "cf_bez",
                        ((
                            SELECT Min(lfdnr)
                            FROM planitem_ref
                            WHERE planitem_ref.nr = planitem.nr
                        )) AS "cf_min_lfdnr",
                        ((
                            SELECT Count()
                            FROM planitem_ref
                            WHERE planitem_ref.nr = planitem.nr
                        )) AS "cf_anz_ref",
                        (COALESCE((
                            SELECT FIRST bk.nr
                            FROM bab_koppelprod bk
                            WHERE bk.bab_typ = bab.typ
                            AND bk.bab_nr = bab.nr
                            ORDER BY bk.nr
                        ), 0)) AS "cf_min_bab_koppelprod_nr", 
                        (
                            SELECT FIRST prz.kst_id || ' - ' || kst.bez1
                            FROM planitem_res prz, kst
                            WHERE prz.nr = planitem.nr
                            AND prz.kst_id = kst.id
                            AND kst.typ = 40
                        ) AS "cf_wz_display",
                        (CAST (
                            IF cf_dbstatus_vorafo = 30 THEN 20
                            ELSE
                                IF cf_dbstatus_vorafo = 99 THEN 30
                                ELSE COALESCE(cf_dbstatus_vorafo, 0)
                                END IF
                            END IF
                            AS integer
                        )) AS "cf_status_vorafo",
                        (
                            SELECT FIRST status
                            FROM bab_afo
                            WHERE bab_typ = planitem_ref_bab_typ
                            AND bab_nr = planitem_ref_bab_nr
                            AND afo_nr = (
                                SELECT Max(bab_afo2.afo_nr)
                                FROM bab_afo bab_afo2
                                WHERE bab_afo2.bab_typ = planitem_ref_bab_typ
                                    AND bab_afo2.bab_nr = planitem_ref_bab_nr
                                    AND bab_afo2.afo_nr < planitem_ref_afo_nr
                            )
                        ) AS "cf_dbstatus_vorafo",
                        (CAST (0 as double)) AS "cf_led_mat",
                        (
                            SELECT Max(pl.plan_ende)               
                        FROM planitem pl, planitem_ref plref
                            WHERE pl.nr = plref.nr
                            AND plref.bab_typ = planitem_ref_bab_typ
                            AND plref.bab_nr = planitem_ref_bab_nr
                            AND plref.afo_nr < planitem_ref_afo_nr
                        ) AS "cf_vorafo_planende",
                        (
                            SELECT Min(pl.plan_start)
                            FROM planitem pl, planitem_ref plref
                            WHERE pl.nr = plref.nr
                            AND plref.bab_typ = planitem_ref_bab_typ
                            AND plref.bab_nr = planitem_ref_bab_nr
                            AND plref.afo_nr > planitem_ref_afo_nr
                        ) AS "cf_nachafo_planstart",
                        (
                            SELECT FIRST kst.status
                            FROM kst, qs_pppos
                            WHERE qs_pppos.bab_typ = planitem_ref_bab_typ
                            AND qs_pppos.bab_nr = planitem_ref_bab_nr
                            AND qs_pppos.afo = planitem_ref_afo_nr
                            AND kst.id = qs_pppos.pruefmid
                        ) AS "cf_pm_status",
                        (
                            SELECT Max(pl.plan_ende)
                            FROM planitem pl, planitem_nodes n, planitem_ref plref
                            WHERE n.nachfolger_planitem = planitem.nr
                            AND n.vorgaenger_planitem = pl.nr
                            AND pl.nr = plref.nr
                            AND (
                                plref.bab_typ <> planitem_ref_bab_typ
                                OR plref.bab_nr <> planitem_ref_bab_nr
                            )
                        ) AS "cf_vorbab_planende",
                        (
                            SELECT Min(pl.plan_start)
                            FROM planitem pl, planitem_nodes n, planitem_ref plref
                            WHERE n.vorgaenger_planitem = planitem.nr
                            AND n.nachfolger_planitem = pl.nr
                            AND pl.nr = plref.nr
                            AND (
                                plref.bab_typ <> planitem_ref_bab_typ
                                OR plref.bab_nr <> planitem_ref_bab_nr
                            )
                        ) AS "cf_nachbab_planstart",
                        (
                            SELECT FIRST Coalesce(bde_header.nr, 0)
                            FROM bde_afo, bde_header
                            WHERE bde_header.nr = bde_afo.bde_header_nr
                            AND Coalesce(bde_header.status, 0) = 0
                            AND bde_afo.bab_typ = planitem_ref_bab_typ
                            AND bde_afo.bab_nr = planitem_ref_bab_nr
                            AND bde_afo.bab_afo = planitem_ref_afo_nr
                        ) AS "cf_bde_header_nr",
                        (
                            SELECT FIRST art.werkstoff || ' - ' || art_werkstoff.bez
                            FROM art, bab_koppelprod, art_werkstoff
                            WHERE art.artnr = bab_koppelprod.artnr
                            AND bab_koppelprod.bab_typ = planitem_ref.bab_typ
                            AND bab_koppelprod.bab_nr = planitem_ref.bab_nr
                            AND art.werkstoff = art_werkstoff.id
                            AND bab_koppelprod.typ = 10
                        ) AS "cf_mat_display"
                    FROM "planitem"
                    INNER JOIN "planitem_res"
                        ON ("planitem"."nr" = "planitem_res"."nr")
                    INNER JOIN "planitem_ref"
                        ON ("planitem"."nr" = "planitem_ref"."nr")
                    INNER JOIN "kst"
                        ON ("planitem_res"."kst_id" = "kst"."id")
                    INNER JOIN "pm_profilpos"
                        ON ("planitem_res"."kst_id" = "pm_profilpos"."kst_id")
                    LEFT OUTER JOIN "bab_afo"
                        ON ((("planitem_ref"."bab_typ" = "bab_afo"."bab_typ")
                        AND ("planitem_ref"."bab_nr" = "bab_afo"."bab_nr"))
                        AND ("planitem_ref"."afo_nr" = "bab_afo"."afo_nr"))
                    LEFT OUTER JOIN "proz_charg_untertyp"
                        ON ("bab_afo"."proz_charg_untertyp" = "proz_charg_untertyp"."id")
                    LEFT OUTER JOIN "bab"
                        ON (("bab_afo"."bab_typ" = "bab"."typ")
                        AND ("bab_afo"."bab_nr" = "bab"."nr"))
                    LEFT OUTER JOIN "pers"
                        ON (("bab"."pers_typ" = "pers"."typ")
                        AND ("bab"."pers_nr" = "pers"."nr"))
                    LEFT OUTER JOIN "bab_koppelprod"
                        ON (("bab"."typ" = "bab_koppelprod"."bab_typ")
                        AND ("bab"."nr" = "bab_koppelprod"."bab_nr"))
                    LEFT OUTER JOIN "art"
                        ON ("bab_koppelprod"."artnr" = "art"."artnr")
                    WHERE planitem.plan_art in (10, 20)
                        AND planitem.status = 20
                    ORDER BY "planitem"."plan_start" ASC
                    """
            )
            return _ergebnis(cursor, als_dict)


def pmprofile_abfragen(name=None, password=None, machine=None, database=None, adress=None, *, als_dict=False):
    with closing(erstelle_verbindung(name, password, machine, database, adress)) as conn:
        with closing(conn.cursor()) as cursor:
            cursor.execute("Select id, bez FROM pm_profil ORDER BY bez")
            return _ergebnis(cursor, als_dict)


def kostenstellen_abfragen(name=None, password=None, machine=None, database=None, adress=None, *, als_dict=False):
    with closing(erstelle_verbindung(name, password, machine, database, adress)) as conn:
        with closing(conn.cursor()) as cursor:
            cursor.execute(
                """
                        SELECT
                                p.profil_id,
                                p.lfdnr,
                                p.kst_id,
                                k.bez1 AS kst_bez,
                                k.status AS kst_status,
                                k.typ AS kst_typ
                            FROM pm_profilpos p
                            INNER JOIN kst k
                                ON p.kst_id = k.id
                            ORDER BY
                                p.profil_id,
                                p.lfdnr
                """
            )

            return _ergebnis(cursor, als_dict)


class SqlAnywhereRepository:
    def load(self):
        try:
            profile = pmprofile_abfragen(als_dict=True)
            kostenstellen = kostenstellen_abfragen(als_dict=True)
            planung = fertigungsplanung_abfragen(als_dict=True)
            return build_snapshot(planung, profile, kostenstellen)
        except (sqlanydb.InterfaceError, OSError) as exc:
            raise Datenbankfehler("SQL-Anywhere-Client konnte nicht geladen werden. Client und DLL-Pfad prüfen.") from exc
        except sqlanydb.Error as exc:
            raise Datenbankfehler("SQL-Anywhere-Abfrage fehlgeschlagen. Verbindung und Leserechte prüfen.") from exc
        except (TypeError, ValueError, KeyError) as exc:
            raise Datenbankfehler("Die Abfrageergebnisse haben ein unerwartetes Format.") from exc
