export const day = 86_400_000;

// UTC arithmetic here represents the ERP wall clock, with no browser-zone conversion.
export const wallTime = value => value ? Date.parse(value + "Z") : NaN;
export const midnight = value => Math.floor(value / day) * day;

export function isoWeek(value) {
  const date = new Date(midnight(value));
  date.setUTCDate(date.getUTCDate() + 4 - (date.getUTCDay() || 7));
  const year = date.getUTCFullYear();
  const week = Math.ceil(((date - Date.UTC(year, 0, 1)) / day + 1) / 7);
  return {year, week};
}

export function visibleBars(items, start, end) {
  const lanes = [];
  const bars = [];
  for (const item of items) {
    if (item.issue) continue;
    const from = Math.max(start, wallTime(item.start));
    const to = Math.min(end, wallTime(item.end));
    if (!(to > from)) continue;
    let lane = lanes.findIndex(previousEnd => previousEnd <= from);
    if (lane === -1) lane = lanes.length;
    lanes[lane] = to;
    bars.push({item, from, to, lane});
  }
  return {bars, laneCount: lanes.length};
}

export function weekend(value) {
  return [0, 6].includes(new Date(value).getUTCDay());
}
