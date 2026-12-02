// Run: npm test   (Node's built-in test runner; no network, no Google credentials needed)
const test = require("node:test");
const assert = require("node:assert/strict");
const { validateFeedback, isFeedbackHoneypotHit, buildFeedbackRow, HEADER, KINDS } = require("../../lib/feedback-validate");
const { makeSheetWriter, readSheetsEnv } = require("../../lib/crew-sheets");
const { createFeedbackHandler } = require("../../api/feedback");
const { createRateLimiter } = require("../../api/crew");

const valid = () => ({
  page: "/budget/vs-actual",
  section: "Every department",
  kind: "Correction",
  message: "The 2024 IMPD actual should be $309,979,580, per the 2027 book p. 56.",
  source: "https://example.org/book.pdf#page=56",
  name: "Pat",
  email: "pat@example.com",
  website: "",
});

function fakeReq(body, { method = "POST", ip = "10.0.0.9" } = {}) {
  return { method, headers: { "content-type": "application/json" }, body, socket: { remoteAddress: ip } };
}
function fakeRes() {
  const res = { statusCode: 200, headers: {}, body: "" };
  res.setHeader = (k, v) => (res.headers[k.toLowerCase()] = v);
  res.end = (chunk) => { res.body = chunk === undefined ? res.body : String(chunk); };
  return res;
}

test("accepts a complete note and drops the honeypot field", () => {
  const r = validateFeedback(valid());
  assert.equal(r.ok, true);
  assert.equal(r.values.page, "/budget/vs-actual");
  assert.equal("website" in r.values, false);
});

test("only the page, kind and message are required", () => {
  const r = validateFeedback({ page: "/tif", kind: KINDS[2], message: "Where does this number come from?" });
  assert.equal(r.ok, true);
  assert.equal(r.values.source, "");
});

test("rejects a short message, a bad kind, a bad page and a non-web source", () => {
  const r = validateFeedback({ ...valid(), message: "wrong", kind: "Spam", page: "https://evil.example/x", source: "javascript:alert(1)" });
  assert.equal(r.ok, false);
  assert.deepEqual(Object.keys(r.fields).sort(), ["kind", "message", "page", "source"]);
});

test("rejects a bad email but allows leaving it blank", () => {
  assert.equal(validateFeedback({ ...valid(), email: "not-an-email" }).fields.email !== undefined, true);
  assert.equal(validateFeedback({ ...valid(), email: "" }).ok, true);
});

test("rejects unknown fields and non-string values", () => {
  assert.equal(validateFeedback({ ...valid(), extra: "x" }).ok, false);
  assert.equal(validateFeedback({ ...valid(), message: ["a", "b"] }).ok, false);
});

test("the message may have line breaks; single-line fields may not", () => {
  assert.equal(validateFeedback({ ...valid(), message: "Line one is wrong.\nLine two too." }).ok, true);
  assert.equal(validateFeedback({ ...valid(), name: "Pat\nSmith" }).ok, false);
});

test("caps lengths", () => {
  assert.equal(validateFeedback({ ...valid(), message: "x".repeat(5001) }).ok, false);
  assert.equal(validateFeedback({ ...valid(), section: "x".repeat(301) }).ok, false);
});

test("honeypot", () => {
  assert.equal(isFeedbackHoneypotHit({ website: "http://spam" }), true);
  assert.equal(isFeedbackHoneypotHit({ website: "  " }), false);
});

test("row follows the header, starts as New, and neutralises formulas", () => {
  const r = validateFeedback({ ...valid(), message: "=HYPERLINK(\"http://x\") this is wrong" });
  const row = buildFeedbackRow(r.values, new Date("2026-12-01T15:00:00Z"));
  assert.equal(row.length, HEADER.length);
  assert.equal(row[0], "2026-12-01T10:00:00-05:00");
  assert.equal(row[1], "/budget/vs-actual");
  assert.ok(row[4].startsWith("'="));
  assert.equal(row[HEADER.indexOf("Status")], "New");
});

test("handler saves a valid note", async () => {
  const rows = [];
  const h = createFeedbackHandler({ writeRow: async (r) => rows.push(r), now: () => new Date("2026-12-01T15:00:00Z") });
  const res = fakeRes();
  await h(fakeReq(valid()), res);
  assert.equal(res.statusCode, 200);
  assert.deepEqual(JSON.parse(res.body), { ok: true });
  assert.equal(rows.length, 1);
});

test("handler: honeypot hit pretends success and stores nothing", async () => {
  const rows = [];
  const h = createFeedbackHandler({ writeRow: async (r) => rows.push(r) });
  const res = fakeRes();
  await h(fakeReq({ ...valid(), website: "spam" }), res);
  assert.equal(res.statusCode, 200);
  assert.equal(rows.length, 0);
});

test("handler: invalid note gets 400 with field messages", async () => {
  const h = createFeedbackHandler({ writeRow: async () => {} });
  const res = fakeRes();
  await h(fakeReq({ ...valid(), message: "no" }), res);
  assert.equal(res.statusCode, 400);
  assert.ok(JSON.parse(res.body).fields.message);
});

test("handler: a failed sheet write is a 503, with no details leaked", async () => {
  const h = createFeedbackHandler({ writeRow: async () => { throw Object.assign(new Error("secret key path"), { code: "CONFIG" }); } });
  const res = fakeRes();
  const err = console.error; console.error = () => {};
  await h(fakeReq(valid()), res);
  console.error = err;
  assert.equal(res.statusCode, 503);
  assert.equal(res.body.includes("secret"), false);
});

test("handler: only POST, and rate limited", async () => {
  const h = createFeedbackHandler({ writeRow: async () => {}, rateLimiter: createRateLimiter({ max: 2 }) });
  const get = fakeRes();
  await h(fakeReq(valid(), { method: "GET" }), get);
  assert.equal(get.statusCode, 405);
  for (let i = 0; i < 2; i++) await h(fakeReq(valid(), { ip: "1.2.3.4" }), fakeRes());
  const third = fakeRes();
  await h(fakeReq(valid(), { ip: "1.2.3.4" }), third);
  assert.equal(third.statusCode, 429);
});

test("feedback sheet uses its own ID and tab, the crew sheet keeps its defaults", () => {
  const env = { GOOGLE_SERVICE_ACCOUNT_EMAIL: "svc@x", GOOGLE_PRIVATE_KEY: "k\\nk", GOOGLE_SHEET_ID: "crew", FEEDBACK_SHEET_ID: "fb" };
  assert.deepEqual(readSheetsEnv(env), { email: "svc@x", key: "k\nk", spreadsheetId: "crew", tab: "Responses" });
  assert.equal(readSheetsEnv(env, { prefix: "FEEDBACK_SHEET", defaultTab: "Feedback" }).spreadsheetId, "fb");
  assert.equal(readSheetsEnv(env, { prefix: "FEEDBACK_SHEET", defaultTab: "Feedback" }).tab, "Feedback");
  assert.equal(readSheetsEnv({ ...env, FEEDBACK_SHEET_ID: "" }, { prefix: "FEEDBACK_SHEET" }), null);
});

test("the sheet writer writes the feedback header to an empty sheet", async () => {
  const calls = [];
  const sheets = { spreadsheets: { values: {
    get: async () => ({ data: { values: [] } }),
    update: async (a) => calls.push(a.requestBody.values[0]),
    append: async () => {},
  } } };
  await makeSheetWriter({ sheets, spreadsheetId: "fb", tab: "Feedback", header: HEADER }).appendRow(["x"]);
  assert.deepEqual(calls[0], HEADER);
});
