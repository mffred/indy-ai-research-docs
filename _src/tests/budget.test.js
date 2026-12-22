const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const page = fs.readFileSync(path.join(__dirname, "../budget.html"), "utf8");
const books = require("../budget-vs-actual-data/data.json");

// Police and fire pensions count as public safety in every year, on the explorer as on budget vs. actual.
test("explorer public safety includes pensions, matching the department tables", () => {
  for (const year of [2019, 2020, 2021]) {
    const shown = Number(page.match(new RegExp(`\\{y:${year},s:'A', ps:([\\d.]+)`))[1]);
    assert.strictEqual(shown, Math.round(books.cats.actual[year].ps / 1e5) / 10, String(year));
  }
});
