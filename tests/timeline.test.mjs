import assert from "node:assert/strict";
import test from "node:test";
import {isoWeek, visibleBars, wallTime, weekend} from "../src/plantafel/static/timeline.mjs";

test("ISO week and weekend across the year boundary", () => {
  assert.deepEqual(isoWeek(wallTime("2027-01-01T00:00:00")), {week: 53, year: 2026});
  assert.deepEqual(isoWeek(wallTime("2027-01-04T00:00:00")), {week: 1, year: 2027});
  assert.equal(weekend(wallTime("2027-01-02T00:00:00")), true);
});

test("clips intervals and shows overlapping bars on separate lanes", () => {
  const start = "2026-12-31T00:00:00";
  const middle = "2027-01-01T00:00:00";
  const end = "2027-01-02T00:00:00";
  const {bars, laneCount} = visibleBars([
    {start: "2026-12-29T00:00:00", end: middle},
    {start, end},
    {start: middle, end},
    {start, end, issue: "Ungültiger Zeitstempel"},
  ], wallTime(start), wallTime(end));
  assert.equal(laneCount, 2);
  assert.deepEqual(bars.map(bar => bar.lane), [0, 1, 0]);
  assert.equal(bars[0].from, wallTime(start));
  assert.equal(bars[0].to, wallTime(middle));
});
