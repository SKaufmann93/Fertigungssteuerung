# Plantafel für TimeLine-Feinplanung

Die Plantafel zeigt exportierte ERP-Termine je PM-Profil und Kostenstelle. Sie liest lokal bereitgestellte Excel-Dateien. Die Oberfläche benötigt keine externen Dienste oder CDN-Ressourcen.

## Installation und Start

Voraussetzungen sind Python ab 3.11 und [uv](https://docs.astral.sh/uv/). Aus dem Projektverzeichnis:

```sh
uv sync --locked
uv run --locked uvicorn plantafel.main:app --host 127.0.0.1 --port 3000
```

Die Plantafel ist im Browser unter `http://127.0.0.1:3000/` erreichbar. Der Server liest die Exporte beim Start. Nach einem Austausch der Dateien den Server neu starten.

| Datei im lokalen Ordner `data/` | Inhalt |
| --- | --- |
| `Plantafel2.xlsx` | Planung aus dem Blatt `xsql_table` |
| `PMProfile.xlsx` | Erstes Blatt mit `id` und `bez` |
| `Kostenstellen.xlsx` | Erstes Blatt mit `profil_id`, `kst_id`, `lfdnr` und optional `kst_bez`, `kst_status`, `kst_typ` |

`PLANTAFEL_DATA_DIR` kann auf einen anderen lokalen Datenordner zeigen. Mit `PLANTAFEL_PLAN_FILE` lässt sich die Planungsdatei einzeln angeben. `PLANTAFEL_TIMEZONE` bestimmt die ERP-Zeitzone für die Heute-Markierung und steht standardmäßig auf `Europe/Berlin`. Der Browser legt die exportierten Zeitstempel auf eine lokale Kalenderachse mit gleich breiten Tagen.

Produktionsdaten gehören außerhalb der Git-Historie. `data/` und Excel-Dateien sind in Git ignoriert. Für einen Betrieb im Firmennetz sind Zugriffskontrolle und ein geeigneter interner HTTPS-Endpunkt vor der Freigabe einzurichten.

## Bedienung und Datenregeln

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
- Für SQL zuerst Datenbankversion, Treiber und Kardinalitäten bestätigen. Die erste Version enthält keinen SQL-Zugriff. Weitere Zeitskalen und automatische Aktualisierung bleiben spätere Erweiterungen.
