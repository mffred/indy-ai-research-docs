const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const read = (p) => fs.readFileSync(path.join(__dirname, '..', '..', p), 'utf8');
const page = (p) => read(path.join(p, 'index.html'));

test('claims from the site review stay within what the data shows', () => {
  assert.match(page('tif'), /not a dollar-for-dollar loss/);
  assert.doesNotMatch(page('tif'), /Public buildings return the least/);
  assert.doesNotMatch(page('traffic-safety/about') + page('traffic-safety'), /pedestrian deaths barely change/);
  assert.match(page('traffic-safety'), /annual report counts 85 deaths/);
  assert.match(page('police/funding'), /full-time-equivalent police employees/);
  assert.doesNotMatch(page('flock-cancellations'), /Closest model for Indianapolis|Expect the same argument/);
});

test('the ticket count quoted beside the citation count matches the data', () => {
  const t = JSON.parse(read('_src/police-data/citations.json'));
  const tickets = t.byYear[t.years.indexOf(2025)].tickets.toLocaleString('en-US');
  assert.ok(page('traffic-safety/plan').includes(`${tickets} tickets`));
});
