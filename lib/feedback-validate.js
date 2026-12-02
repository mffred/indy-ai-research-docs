// Server-side validation and sheet-row building for the on-page feedback form (assets/corrections.js).
// Pure functions only (no network, no env), so tests can run them directly.
// Cell safety and timestamps are shared with the crew form.

const { safeCell, indyTimestamp } = require("./crew-validate");

const KINDS = ["Correction", "A record or source", "Question or idea"];
const HONEYPOT = "website";
const FIELDS = ["page", "section", "kind", "message", "source", "name", "email", HONEYPOT];
const LIMITS = { page: 200, section: 300, message: 5000, source: 500, name: 100, email: 254 };
const MIN_MESSAGE = 10;

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
// Single-line fields: no control characters at all. The message may keep line breaks and tabs.
const CONTROL_RE = /[\u0000-\u001F\u007F]/;
const MESSAGE_CONTROL_RE = /[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/;
const PAGE_RE = /^\/[A-Za-z0-9\-._~/]*$/;

// Columns the reviewers work in. The last three are filled in by hand while checking.
const HEADER = ["Received", "Page", "Section", "Type", "What they said", "Source link", "Name", "Email", "Status", "Checked by", "Notes"];

// Returns { ok: true, values } or { ok: false, fields, general }.
function validateFeedback(body) {
  const fields = {};
  if (!body || typeof body !== "object" || Array.isArray(body)) {
    return { ok: false, fields, general: "Please send the form again." };
  }
  for (const key of Object.keys(body)) {
    if (!FIELDS.includes(key)) return { ok: false, fields, general: "The form contains a field we do not recognize. Please reload and try again." };
  }
  for (const key of FIELDS) {
    if (body[key] !== undefined && typeof body[key] !== "string") fields[key] = "Please enter text.";
  }
  if (Object.keys(fields).length) return { ok: false, fields, general: "Please fix the highlighted fields and try again." };

  const v = {};
  for (const key of FIELDS) v[key] = (body[key] || "").trim();

  if (!v.page || !PAGE_RE.test(v.page)) fields.page = "Missing the page this is about. Please reload and try again.";
  if (!KINDS.includes(v.kind)) fields.kind = "Please choose what kind of note this is.";
  if (v.message.length < MIN_MESSAGE) fields.message = "Please say a little more (at least 10 characters).";
  if (MESSAGE_CONTROL_RE.test(v.message)) fields.message = "Please remove unusual characters.";
  for (const key of ["section", "source", "name", "email"]) {
    if (CONTROL_RE.test(v[key])) fields[key] = "Please remove unusual characters.";
  }
  if (v.source) {
    let ok = false;
    try { ok = ["http:", "https:"].includes(new URL(v.source).protocol); } catch (e) { ok = false; }
    if (!ok) fields.source = "Please paste a full web address starting with http:// or https://.";
  }
  if (v.email && !EMAIL_RE.test(v.email)) fields.email = "Please enter a valid email address, or leave it blank.";
  for (const [key, max] of Object.entries(LIMITS)) {
    if (v[key].length > max) fields[key] = `Please keep this under ${max} characters.`;
  }

  if (Object.keys(fields).length) return { ok: false, fields, general: "Please fix the highlighted fields and try again." };
  delete v[HONEYPOT];
  return { ok: true, values: v };
}

// True when a bot filled the hidden field.
function isFeedbackHoneypotHit(body) {
  return !!body && typeof body === "object" && typeof body[HONEYPOT] === "string" && body[HONEYPOT].trim() !== "";
}

// One row in HEADER order. Status starts as "New"; the reviewer columns start empty.
function buildFeedbackRow(v, now = new Date()) {
  return [indyTimestamp(now), v.page, v.section, v.kind, v.message, v.source, v.name, v.email, "New", "", ""].map(safeCell);
}

module.exports = { KINDS, HONEYPOT, HEADER, validateFeedback, isFeedbackHoneypotHit, buildFeedbackRow };
