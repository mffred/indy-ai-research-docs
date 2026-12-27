const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const read = (p) => fs.readFileSync(path.join(__dirname, '..', '..', p), 'utf8');

test('a bus that loops past a stop twice is counted once', () => {
  const d = JSON.parse(read('transit/data.json'));
  assert.strictEqual(d.routes.find((r) => r.route === '38').minutes, 60);
  assert.ok(read('transit/districts/index.html').includes('counts once'));
});

test('the headline share matches the data', () => {
  const { county } = JSON.parse(read('transit/data.json'));
  const share = Math.round((100 * county.frequent) / county.pop);
  assert.ok(read('transit/index.html').includes(`<b>${share}%</b> live that close`));
});
