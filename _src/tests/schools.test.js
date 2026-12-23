const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const read = (p) => fs.readFileSync(path.join(__dirname, '..', '..', p), 'utf8');

test('online schools are not counted in any district', () => {
  const src = read('_src/schools-data/build.py');
  assert.match(src, /ONLINE_IDS = \{"2528", "7947", "7944"\}/);
  const d = JSON.parse(read('schools/data.json'));
  assert.strictEqual(d.online, 8);
});

test('the statewide absence rate leaves out private schools', () => {
  const d = JSON.parse(read('schools/data.json'));
  assert.ok(d.stateAbsent > 0.16 && d.stateAbsent < 0.17, String(d.stateAbsent));
  assert.ok(read('schools/index.html').includes(`was about ${Math.round(100 * d.stateAbsent)}%`));
});
