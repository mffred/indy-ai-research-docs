const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const root = path.join(__dirname, '..', '..');
const json = (p) => JSON.parse(fs.readFileSync(path.join(root, p), 'utf8'));
const members = json('_src/council-data/members.json').members;
const current = Object.fromEntries(members.filter((m) => !m.former && m.district).map((m) => [m.district, m.name]));

test('District 11 is Jaclyn Fries, and Wells is listed as former', () => {
  assert.strictEqual(current[11], 'Jaclyn Fries');
  assert.strictEqual(members.find((m) => m.name === 'Crista Lee Wells').former, true);
  const quiz = json('council-quiz/data.json').councilors.filter((c) => c.district === 'District 11' && !c.former);
  assert.deepStrictEqual(quiz.map((c) => c.name), ['Jaclyn Fries']);
  assert.strictEqual(json('_src/council-data/contacts.json').councilors.find((c) => c.district === 11).name, 'Jaclyn Fries');
});

test('every published district list names the current councilor', () => {
  const files = ['census', 'housing', 'public-works', 'traffic-safety', 'turnout']
    .map((d) => `${d}/data.json`).concat('housing/need.json', 'housing/owners.json', 'housing/prices.json', '_src/flock-data/data.json');
  for (const f of files) {
    const d = json(f).districts.find((x) => Number(x.n) === 11);
    assert.strictEqual(d.member, 'Jaclyn Fries', f);
  }
  for (const p of ['flock', 'flock/proposal-395', 'flock/get-involved']) {
    assert.doesNotMatch(fs.readFileSync(path.join(root, p, 'index.html'), 'utf8'), /Crista Lee Wells/, p);
  }
});
