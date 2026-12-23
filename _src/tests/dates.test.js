const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const page = (p) => fs.readFileSync(path.join(__dirname, '..', '..', p, 'index.html'), 'utf8');
const dates = (html) => [...new Set([...html.matchAll(/Last updated ([A-Z][a-z]+ \d{1,2}, \d{4})/g)].map((m) => m[1]))];

test('pages show one "last updated" date, and the home page shows the newest', () => {
  for (const p of ['', 'budget', 'beech-grove-budget']) assert.strictEqual(dates(page(p)).length, 1, p || 'home');
  const sections = ['budget', 'tif', 'contracts', 'census', 'flock', 'council-votes'].map((p) => Date.parse(dates(page(p))[0]));
  assert.ok(Date.parse(dates(page(''))[0]) >= Math.max(...sections));
});

test('outdated statements stay gone', () => {
  assert.doesNotMatch(page('turnout'), /this month's general election/);
  for (const p of ['census', 'census/about', 'census/contribute']) assert.doesNotMatch(page(p), /new 5-year estimates each December/, p);
  assert.doesNotMatch(page('tif/findings'), /no new TIF bond ordinances in 2026/);
});
