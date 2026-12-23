const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const read = (p) => fs.readFileSync(path.join(__dirname, '..', '..', p), 'utf8');

test('the jobs page was computed with the same frequent stops as the transit page', () => {
  const { county } = JSON.parse(read('jobs/data.json'));
  const share = Math.round((100 * county.frequent) / county.jobs);
  assert.ok(read('jobs/index.html').includes(`<b>${share}% of jobs</b>`));
  // the corrected stop list adds routes that share a stop
  assert.strictEqual(county.frequent, 229925);
});
