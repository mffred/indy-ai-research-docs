const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const read = (p) => fs.readFileSync(path.join(__dirname, '..', '..', p), 'utf8');

test('the newer period matches the figures already on the census page', () => {
  const change = JSON.parse(read('census/change/data.json'));
  const { county } = JSON.parse(read('census/data.json'));
  assert.strictEqual(change.county.income.now, county.medInc);
  assert.strictEqual(change.county.poverty.now, county.poverty[0]);
  assert.strictEqual(change.county.owners.now, county.owners[0]);
});

test('the census statement about new estimates survived adding the tab', () => {
  assert.match(read('census/about/index.html'), /January 2027/); // the overview page never carried it
  assert.match(read('census/index.html'), /href="\/census\/change"/);
});
