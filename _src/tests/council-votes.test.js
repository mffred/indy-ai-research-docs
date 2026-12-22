const test = require("node:test");
const assert = require("node:assert");
const data = require("../council-data/votes.json");

// Ali Brown resigned September 10, 2026. A plain "Brown" after that is Jesse Brown (key "Brown-J").
test("no vote after her resignation is credited to Ali Brown", () => {
  const wrong = data.votes.filter((v) => v.date > "2026-09-10" && ("Brown" in v.votes || "Brown-A" in v.votes));
  assert.deepStrictEqual(wrong.map((v) => `${v.date} p${v.page}`), []);
});
