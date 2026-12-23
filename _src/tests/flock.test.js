const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const page = (p) => fs.readFileSync(path.join(__dirname, '..', '..', p, 'index.html'), 'utf8');

test('Flock pages report the December 16 committee vote and House Bill 1054', () => {
  for (const p of ['flock', 'flock/proposal-395', 'flock/record', 'flock/get-involved']) {
    const html = page(p);
    assert.match(html, /recommend|advance/i, p);
    assert.doesNotMatch(html, /Next meets Dec 16|next meetings<\/b> are December|Neither agenda had been confirmed|Pressel has said he is drafting/i, p);
  }
  for (const p of ['flock', 'flock/record', 'flock/get-involved']) assert.match(page(p), /House Bill 1054/, p);
});

test("Fort Wayne's cameras are not described as still standing", () => {
  const html = page('flock-cancellations');
  assert.doesNotMatch(html, /cameras were still standing|removal date for the cameras was unclear|Cameras stayed up|Pressel: drafting/i);
  assert.match(html, /fort-waynes-flock-cameras-are-offline-and-coming-down/);
});
