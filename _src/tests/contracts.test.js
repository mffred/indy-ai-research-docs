const test = require('node:test');
const assert = require('node:assert');
const contracts = require('../contracts-data/contracts.json');
const data = require('../contracts-data/data.json');
const funding = require('../police-data/funding.json');

// The earliest documents share a start and expiration date but name different amounts, so which
// amount came first can't be known. It must never be guessed from the amounts.
function orderUnknown(c) {
  let docs = c.files.filter((f) => f.amt && !(f.amt >= 9e6 && String(f.amt).startsWith('999')));
  if (c.odd) {
    const max = Math.max(...docs.map((f) => f.amt));
    docs = docs.filter((f) => f.amt !== max);
  }
  if (!docs.length) return false;
  const key = (f) => `${f.date || ''}|${f.exp || ''}`;
  const earliest = docs.map(key).sort()[0];
  return new Set(docs.filter((f) => key(f) === earliest).map((f) => f.amt)).size > 1;
}

test('contracts with tied earliest documents have no first amount', () => {
  const unknown = contracts.filter(orderUnknown);
  assert.ok(unknown.length > 0);
  assert.deepStrictEqual(contracts.filter((c) => c.unk).map((c) => c.no), unknown.map((c) => c.no));
  assert.deepStrictEqual(unknown.filter((c) => c.first !== null).map((c) => c.no), []);
  assert.strictEqual(data.unk, unknown.length);
});

test('growth totals leave out contracts whose order is unknown, IMPD included', () => {
  const grown = (cs) => cs.filter((c) => !c.unk && c.value && c.first && c.value > c.first);
  const sum = (cs) => cs.reduce((a, c) => a + c.value - c.first, 0);
  const impd = data.byDept.find((d) => d.name === 'IMPD');
  const impdGrown = grown(contracts.filter((c) => c.dept === impd.code));
  assert.deepStrictEqual([impd.grew, impd.growth], [impdGrown.length, sum(impdGrown)]);
  assert.deepStrictEqual([funding.contracts.grew, funding.contracts.growth, funding.contracts.unk], [impd.grew, impd.growth, impd.unk]);
  const total = data.byDept.reduce((a, d) => a + d.growth, 0);
  assert.strictEqual(total, sum(grown(contracts)));
});
