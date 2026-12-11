import {day, isoWeek, midnight, visibleBars, wallTime, weekend} from "./timeline.mjs";

const el = selector => document.querySelector(selector);
const node = (tag, className, value) => {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (value !== undefined) element.textContent = value;
  return element;
};
const ui = Object.fromEntries(["profile", "search", "message", "timeline", "details",
  "detail-title", "detail-count", "diagnostics", "zoom", "refresh"].map(id => [id, el("#" + id)]));
const dateFormat = new Intl.DateTimeFormat("de-DE", {
  timeZone: "UTC", day: "2-digit", month: "2-digit", year: "numeric",
  hour: "2-digit", minute: "2-digit",
});
const shortDate = new Intl.DateTimeFormat("de-DE", {timeZone: "UTC", day: "2-digit", month: "2-digit"});
const statusTime = new Intl.DateTimeFormat("de-DE", {
  timeZone: "UTC", hour: "2-digit", minute: "2-digit", second: "2-digit",
});
const format = value => Number.isFinite(wallTime(value)) ? dateFormat.format(wallTime(value)).replace(", ", " ") : "—";
const display = value => value ?? "—";
const order = ref => [ref?.planitem_ref_bab_typ, ref?.planitem_ref_bab_nr].filter(value => value != null).join(" ");
const operation = ref => [order(ref), ref?.planitem_ref_afo_nr].filter(value => value != null && value !== "").join(".");
const unique = values => [...new Set(values.filter(value => value != null && value !== ""))].join(" / ") || "—";
const itemId = item => JSON.stringify(item.key);
const days = 14;

let snapshot;
let current;
let loadedAt;
let start;
let resourceId;
let selectedItem;
let pendingLoad;

function resources() {
  return snapshot?.resources[ui.profile.value] ?? [];
}

function textMatch(value, query) {
  return String(value ?? "").toLocaleLowerCase("de").includes(query);
}

function itemMatch(item, query) {
  return textMatch(item.nr, query) || item.references.some(ref =>
    [operation(ref), ref.bab_art_nr, ref.art_suchwort, ref.bab_suchwort]
      .some(value => textMatch(value, query)));
}

function selectResource(id, item) {
  resourceId = id;
  selectedItem = item ? itemId(item) : undefined;
  render();
  if (item) ui.details.querySelector("tr.selected")?.scrollIntoView({block: "nearest"});
}

function position(element, offset, width) {
  element.style.left = offset + "px";
  element.style.width = width + "px";
}

function barLabel(item) {
  const ref = item.references[0];
  return [
    operation(ref) || item.nr, ref?.bab_art_nr, ref?.art_suchwort || ref?.bab_suchwort,
    item.values[0]?.menge, ref?.bab_liefertermin && format(ref.bab_liefertermin), ref?.bab_pers_nr,
  ].filter(value => value != null && value !== "" && value !== "—").join(" · ");
}

const refFields = {
  bab_art_nr: "Artikel", bab_suchwort: "Auftragssuchwort", art_suchwort: "Artikelsuchwort",
  planitem_ref_menge: "Referenzmenge", bab_liefertermin: "Liefertermin", bab_pers_nr: "Kundennummer",
  pers_name1: "Kunde", cf_bde_header_nr: "BDE-Bezug", cf_status_vorafo: "Vor-Afo (Rohwert)",
  cf_min_bab_koppelprod_nr: "Koppelprodukt (exportiertes Minimum)", art_werkstoff: "Werkstoff",
};
function tooltip(item) {
  const lines = [item.nr, format(item.start) + " – " + format(item.end)];
  for (const values of item.values) {
    lines.push("Menge: " + display(values.menge) + " · tr / te / teg: " +
      [values.tr, values.te, values.teg].map(display).join(" / "));
  }
  for (const ref of item.references) {
    lines.push(operation(ref) || "Ohne BA-Afo");
    for (const [field, label] of Object.entries(refFields)) {
      if (ref[field] != null) lines.push(label + ": " + ref[field]);
    }
  }
  return lines.join("\n");
}

function hue(value) {
  let hash = 0;
  for (const char of value) hash = (Math.imul(31, hash) + char.codePointAt(0)) >>> 0;
  return hash % 360;
}

function renderTimeline(query) {
  const scrollLeft = ui.timeline.scrollLeft;
  const scrollTop = ui.timeline.scrollTop;
  const width = 94 * Number(ui.zoom.value) / 100;
  const end = start + days * day;
  const px = value => (value - start) / day * width;
  const now = current + (Date.now() - loadedAt);
  const fragment = document.createDocumentFragment();

  const ruler = node("div", "ruler");
  ruler.append(node("div", "kst", "KST · Bezeichnung"));
  const scale = node("div", "track");
  scale.style.width = days * width + "px";
  for (let index = 0; index < days; index++) {
    const value = start + index * day;
    const label = node("div", "day" + (weekend(value) ? " weekend" : ""), shortDate.format(value));
    position(label, index * width, width);
    scale.append(label);
    const weekday = new Date(value).getUTCDay() || 7;
    if (index === 0 || weekday === 1) {
      const {week, year} = isoWeek(value);
      const group = node("div", "week", "KW " + week + " · " + year);
      position(group, index * width, Math.min(8 - weekday, days - index) * width);
      scale.append(group);
    }
  }
  ruler.append(scale);
  fragment.append(ruler);

  let visibleCount = 0;
  for (const resource of resources()) {
    const kstMatch = [resource.id, resource.name].some(value => textMatch(value, query));
    const items = kstMatch || !query ? resource.items : resource.items.filter(item => itemMatch(item, query));
    if (query && !kstMatch && !items.length) continue;
    visibleCount++;
    const active = resource.id === resourceId;
    const row = node("div", "resource" + (active ? " selected" : ""));
    const select = node("button", "kst");
    select.setAttribute("aria-pressed", active);
    select.append(node("span", "", resource.id + " · " + display(resource.name)));
    select.append(node("small", "", "Status: " + display(resource.status)));
    select.onclick = () => selectResource(resource.id);
    row.append(select);
    const track = node("div", "track");
    track.style.width = days * width + "px";
    const {bars, laneCount} = visibleBars(items, start, end);
    track.style.height = Math.max(49, laneCount * 29 + 10) + "px";
    for (let index = 0; index < days; index++) {
      const cell = node("div", "grid-day" + (weekend(start + index * day) ? " weekend" : ""));
      position(cell, index * width, width);
      track.append(cell);
    }
    for (const {item, from, to, lane} of bars) {
      const bar = node("button", "bar" + (itemId(item) === selectedItem ? " selected" : ""), barLabel(item));
      position(bar, px(from), px(to) - px(from));
      bar.style.top = (5 + lane * 29) + "px";
      bar.style.setProperty("--hue", hue(order(item.references[0]) || item.nr));
      bar.title = tooltip(item);
      bar.setAttribute("aria-label", bar.title);
      bar.onclick = () => selectResource(resource.id, item);
      track.append(bar);
    }
    if (now >= start && now < end) {
      const line = node("div", "now");
      line.style.left = px(now) + "px";
      track.append(line);
    }
    row.append(track);
    fragment.append(row);
  }
  if (!visibleCount) fragment.append(node("p", "empty", query ? "Keine Treffer." : "Keine KST im Profil."));
  ui.timeline.replaceChildren(fragment);
  ui.timeline.scrollLeft = scrollLeft;
  ui.timeline.scrollTop = scrollTop;
}

function renderDetails() {
  const resource = resources().find(entry => entry.id === resourceId);
  ui["detail-title"].textContent = resource ? resource.id + " · " + display(resource.name) : "Details";
  ui["detail-count"].textContent = resource ? resource.items.length + " Planungsobjekte" : "";
  if (!resource?.items.length) {
    ui.details.replaceChildren(node("p", "empty", resource ? "Keine Planungsobjekte." : "Keine KST ausgewählt."));
    return;
  }
  const headers = ["Nr.", "Material", "Vor-Afo", "BDE", "Fix", "Start", "Ende", "BA-Afo",
    "Artikel", "Suchwort", "Menge", "Zeit", "Werkzeug", "Werkstoff", "Arbeitsgangkatalog",
    "Prozesscharge", "Bezeichnung"];
  const table = node("table");
  const heading = table.createTHead().insertRow();
  heading.append(...headers.map(label => node("th", "", label)));
  const body = table.createTBody();
  for (const item of resource.items) {
    const row = body.insertRow();
    row.classList.toggle("unscheduled", Boolean(item.issue));
    row.classList.toggle("selected", itemId(item) === selectedItem);
    const refs = field => unique(item.references.map(ref => ref[field]));
    const values = field => unique(item.values.map(value => value[field]));
    const columns = [item.nr, "—", refs("cf_status_vorafo"), refs("cf_bde_header_nr"), values("fix"),
      format(item.start), format(item.end), unique(item.references.map(operation)), refs("bab_art_nr"),
      unique(item.references.map(ref => ref.art_suchwort || ref.bab_suchwort)), values("menge"),
      "—", refs("cf_wz_display") === "—" ? refs("bab_wz") : refs("cf_wz_display"), refs("art_werkstoff"),
      refs("bab_afo_arbgkat_nr"), refs("proz_charg_untertyp_bez"), values("bez")];
    row.append(...columns.map(value => node("td", "", value)));
    if (item.issue) row.firstChild.append(node("small", "", item.issue));
    const disclosure = node("details");
    disclosure.append(node("summary", "", "Exportdetails"));
    const data = node("pre", "", JSON.stringify({
      Zeitstempel: item.intervals, Planobjekt: item.values, Referenzen: item.references,
    }, null, 2));
    disclosure.append(data);
    row.lastChild.append(disclosure);
  }
  ui.details.replaceChildren(table);
}

function render() {
  if (!snapshot) return;
  renderTimeline(ui.search.value.trim().toLocaleLowerCase("de"));
  renderDetails();
}

function showToday() {
  start = midnight(current + (Date.now() - loadedAt));
  ui.timeline.scrollLeft = 0;
  render();
}

function chooseProfile() {
  const list = resources();
  const resource = list.find(entry => entry.id === resourceId) ?? list[0];
  resourceId = resource?.id;
  if (selectedItem && !resource?.items.some(item => itemId(item) === selectedItem)) selectedItem = undefined;
  render();
}

function initialStart() {
  const today = midnight(current);
  let earliest = Infinity;
  for (const list of Object.values(snapshot.resources)) {
    for (const resource of list) {
      for (const item of resource.items) {
        if (item.issue) continue;
        const from = wallTime(item.start);
        if (from < today + days * day && wallTime(item.end) > today) return today;
        earliest = Math.min(earliest, from);
      }
    }
  }
  return Number.isFinite(earliest) ? midnight(earliest) : today;
}

function dataStatus(data, refreshed = false) {
  const updated = statusTime.format(wallTime(data.loaded_at));
  const action = refreshed ? "Aktualisiert um " : "Daten geladen um ";
  const status = data.data_source + " · " + action + updated + " Uhr.";
  return data.profiles.length ? status : status + " Die Datenquelle hat keine Profile geliefert.";
}

async function load(refresh = false) {
  pendingLoad?.abort();
  const request = new AbortController();
  pendingLoad = request;
  ui.refresh.disabled = true;
  if (refresh) ui.message.textContent = "Planung wird aktualisiert …";

  try {
    const url = refresh ? "/api/planning?refresh=true" : "/api/planning";
    const response = await fetch(url, {cache: "no-store", signal: request.signal});
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.detail || "Planung konnte nicht geladen werden.");
    if (request.signal.aborted) return;
    const profileId = ui.profile.value;
    snapshot = payload;
    current = wallTime(snapshot.now);
    loadedAt = Date.now();
    const options = snapshot.profiles.map(profile => {
      const option = node("option", "", profile.name ? profile.id + " · " + profile.name : profile.id);
      option.value = profile.id;
      return option;
    });
    ui.profile.replaceChildren(...options);
    if (snapshot.profiles.some(profile => profile.id === profileId)) ui.profile.value = profileId;
    ui.profile.disabled = options.length === 0;
    ui.diagnostics.hidden = !snapshot.warnings.length;
    ui.diagnostics.querySelector("summary").textContent = snapshot.warnings.length + " Importhinweise";
    ui.diagnostics.querySelector("ul").replaceChildren(...snapshot.warnings.map(value => node("li", "", value)));
    start ??= initialStart();
    chooseProfile();
    ui.message.textContent = dataStatus(snapshot, refresh);
  } catch (error) {
    if (request.signal.aborted) return;
    const message = error.message || "Planung konnte nicht geladen werden.";
    ui.message.textContent = refresh && snapshot
      ? "Aktualisierung fehlgeschlagen. " + dataStatus(snapshot) + " " + message
      : message;
  } finally {
    if (pendingLoad === request) {
      pendingLoad = undefined;
      ui.refresh.disabled = false;
    }
  }
}

ui.profile.onchange = () => {
  selectedItem = undefined;
  if (snapshot?.refresh_on_profile_change) load(true);
  chooseProfile();
};
ui.refresh.onclick = () => load(true);
ui.search.oninput = () => snapshot && renderTimeline(ui.search.value.trim().toLocaleLowerCase("de"));
ui.zoom.oninput = render;
el("#today").onclick = () => snapshot && showToday();
el("#previous").onclick = () => { if (snapshot) { start -= 7 * day; render(); } };
el("#next").onclick = () => { if (snapshot) { start += 7 * day; render(); } };
load();
