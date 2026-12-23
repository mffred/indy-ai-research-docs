const test = require('node:test');
const assert = require('node:assert');
const json = (p) => require(`../${p}`);

test('contracts: department names are readable and the renamed fuel contract counts once', () => {
  const data = json('contracts-data/data.json');
  assert.deepStrictEqual(data.byDept.map((d) => d.name).filter((n) => /^(\d+|Only|TC|PC|Rf[bq].*)$/i.test(n)), []);
  const fuel = json('contracts-data/contracts.json').filter((c) => c.v === 'CORPAY' || c.v.startsWith('FLEETCOR'));
  assert.deepStrictEqual(fuel.map((c) => c.no), ['15465']);
});

// The page text states these figures, so fail if a data refresh makes it wrong.
test('page text still matches the data', () => {
  const city = json('traffic-data/data.json').city;
  const sum = (k) => Object.values(city).reduce((a, y) => a + y[k], 0);
  assert.deepStrictEqual([sum('bikeDeaths'), sum('bikeFatal')], [25, 24]);
  const fin = json('city-finance-data/data.json');
  const fell = (k) => fin.years.filter((y, i) => i && fin.taxes[k][i] < fin.taxes[k][i - 1]);
  assert.deepStrictEqual(fell('Property'), [2017]);
  assert.deepStrictEqual(fell('Local income tax'), [2017, 2022]);
});
