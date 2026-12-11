# Plantafel für TimeLine-Feinplanung

Die Plantafel zeigt ERP-Termine je PM-Profil und Kostenstelle. Sie liest die Planung aus SQL Anywhere oder aus lokalen Excel-Dateien. Die Oberfläche benötigt keine externen Dienste oder CDN-Ressourcen.

## Installation und Start

Voraussetzungen sind Python ab 3.11 und [uv](https://docs.astral.sh/uv/). Aus dem Projektverzeichnis:

```sh
uv sync --locked
uv run --locked uvicorn plantafel.main:app --host 127.0.0.1 --port 3000
```

Die Plantafel ist im Browser unter `http://127.0.0.1:3000/` erreichbar. Der Server lädt die Daten beim Start.

### SQL Anywhere

Im Projektordner eine lokale `.env` mit den vorhandenen Verbindungsdaten anlegen oder ergänzen:

```dotenv
PLANTAFEL_DATA_SOURCE=sqlanywhere
USER_NAME=
PASSWORD=
MACHINE=
DATABASE=
ADRESS=
```

`MACHINE` ist der SQL-Anywhere-Servername, `DATABASE` der Datenbankname und `ADRESS` der Host, bei Bedarf mit Port. `.env` ist in Git ignoriert. In der Shell gesetzte Werte haben Vorrang. Sind alle fünf Verbindungsvariablen gesetzt, wird SQL Anywhere auch ohne `PLANTAFEL_DATA_SOURCE` gewählt. `PLANTAFEL_DATA_SOURCE=excel` wählt ausdrücklich den Excel-Modus.

Auf dem Windows-PC wird der SQL Anywhere 17 Client in der zur Python-Installation passenden Architektur benötigt. Die Anwendung sucht standardmäßig unter `C:\Program Files\SQL Anywhere 17\Bin64\dbcapi.dll`. Bei einem anderen Installationspfad `SQLANY_API_DLL` in `.env` setzen, zum Beispiel `SQLANY_API_DLL='D:\SQL Anywhere 17\Bin64\dbcapi.dll'`.

Beim Start und beim Wechsel des PM-Profils laufen die drei vorhandenen Leseabfragen für PM-Profile, Kostenstellen und Fertigungsplanung. Alle drei Ergebnisse bilden gemeinsam die Ansicht. Excel-Dateien sind für diesen Modus nicht erforderlich.

### Excel

| Datei im lokalen Ordner `data/` | Inhalt |
| --- | --- |
| `Plantafel2.xlsx` | Planung aus dem Blatt `xsql_table` |
| `PMProfile.xlsx` | Erstes Blatt mit `id` und `bez` |
| `Kostenstellen.xlsx` | Erstes Blatt mit `profil_id`, `kst_id`, `lfdnr` und optional `kst_bez`, `kst_status`, `kst_typ` |

`PLANTAFEL_DATA_DIR` kann auf einen anderen lokalen Datenordner zeigen. Mit `PLANTAFEL_PLAN_FILE` lässt sich die Planungsdatei einzeln angeben. `PLANTAFEL_TIMEZONE` bestimmt die ERP-Zeitzone für die Heute-Markierung und steht standardmäßig auf `Europe/Berlin`. Der Browser legt die exportierten Zeitstempel auf eine lokale Kalenderachse mit gleich breiten Tagen.

Produktionsdaten gehören außerhalb der Git-Historie. `data/` und Excel-Dateien sind in Git ignoriert. Für einen Betrieb im Firmennetz sind Zugriffskontrolle und ein geeigneter interner HTTPS-Endpunkt vor der Freigabe einzurichten.

## Bedienung und Datenregeln

- **Aktualisieren** liest die konfigurierte Datenquelle erneut ein. Profil, Suche, Zeitfenster und Zoom bleiben erhalten. Die gewählte KST bleibt markiert, sofern sie im Profil noch vorhanden ist. Über der Plantafel stehen die Datenquelle und die Uhrzeit des letzten erfolgreichen Abrufs. Bei einem Fehler bleiben zuvor geladene Daten sichtbar.
- Das Profil zeigt seine KST in der Reihenfolge von `lfdnr`, bei Gleichstand nach KST-ID. Die Suche findet KST, Aufträge und Artikel. Ohne Suche bleiben auch unbelegte KST sichtbar, sofern sie im Stammdatenexport enthalten sind.
- Ein Klick auf eine KST zeigt ihre gesamte Planung. Ein Balkenklick markiert zusätzlich den Detaileintrag. Herkunftswerte und mehrere Referenzen lassen sich im Detaileintrag aufklappen.
- Die Pfeile verschieben das 14-Tage-Fenster jeweils um eine Woche. Zoom ändert die Darstellungsbreite. Liegt der Export ganz außerhalb des aktuellen Fensters, startet die Ansicht am frühesten gültigen Termin.
- Der Schlüssel für einen Balken ist `(nr, planitem_res_lfdnr, planitem_res_kst_id)`. Wiederholte JOIN-Zeilen werden gruppiert. Die Mengen bleiben Rohwerte und werden nicht summiert. Die Farbe leitet sich aus der lexikografisch ersten exportierten BA-Referenz ab, ersatzweise aus der Planobjektnummer.
- Fehlende oder ungültige Intervalle bleiben mit Diagnose in den Details. Aufträge mit gleichzeitig laufenden Intervallen erhalten getrennte Spuren. Sobald Stammdaten fehlen, zeigt die Plantafel den unvollständigen Stand an und nutzt vorhandene Exportzuordnungen als Ersatz.
- `GET /api/planning` liefert den gemeinsamen Snapshot. Der Excel-Adapter ist vom Webserver getrennt. IDs werden im Profil-Dropdown als Werte verwendet und benötigen keine speziellen URL-Pfade.

## Tests

```sh
uv run --locked pytest
node --test tests/timeline.test.mjs
```

Die Node-Tests benötigen Node.js 20 oder neuer. Die Python-Tests erzeugen temporäre Arbeitsmappen mit synthetischen Testdaten.

## Offene Punkte

- Die Stammdatenexporte ergänzen und mit TimeLine abgleichen. Im Planungsexport stehen bereits KST-Reihenfolgen, aber er enthält keine vollständige Liste unbelegter Ressourcen.
- BDE-Bezug und Vor-Afo erscheinen als vorhandene Rohwerte. Materialampel, Vor-Afo- und KST-Ampellogik, Rüstphase und die Zeiteinheiten von `tr`, `te`, `teg` müssen fachlich bestätigt werden. Die Spalte „Zeit“ bleibt bis dahin leer.
- Die Koppelprodukt-Abfrage exportiert nur eine Mindestnummer und verbundene Felder. Für eine vollständige Auflistung sind zusätzliche Quelldaten nötig.
- Die Verbindung zum ERP und die Zugriffsrechte auf dem Ziel-PC prüfen. Weitere Zeitskalen und zeitgesteuerte Aktualisierung bleiben spätere Erweiterungen.
