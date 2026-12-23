const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const read = (p) => fs.readFileSync(path.join(__dirname, '..', '..', p), 'utf8');

test('the health page describes the CDC model and its limits correctly', () => {
  const page = read('health/index.html');
  assert.doesNotMatch(page, /race, income and other traits/);
  assert.match(page, /education and local poverty/);
  assert.match(page, /track local change over time/);
});

test('the county figures quoted in the method note match the data', () => {
  const { measures } = JSON.parse(read('health/data.json'));
  const page = read('health/index.html');
  const county = (id) => measures.find((m) => m.id === id).county;
  assert.ok(page.includes(`food insecurity is ${county('FOODINSECU')}% here`));
  assert.ok(page.includes(`lack of transportation ${county('LACKTRPT')}% and`));
});
