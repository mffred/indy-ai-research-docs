// POST /api/feedback: the on-page feedback form behind every correction flag (assets/corrections.js).
// Validates the note and appends one row to the feedback Google Sheet, where reviewers check and resolve it.
// JSON in, JSON out. Credentials come only from environment variables; nothing sensitive is logged or returned.
//
// Env vars (Vercel dashboard or `vercel env add`; never commit them):
//   GOOGLE_SERVICE_ACCOUNT_EMAIL, GOOGLE_PRIVATE_KEY  - the same service account as the crew form
//   FEEDBACK_SHEET_ID   - the feedback spreadsheet's ID (share the sheet with the service account as an Editor)
//   FEEDBACK_SHEET_TAB  - optional tab name, default "Feedback"
// If any are missing the endpoint answers 503 and the form offers the GitHub correction form instead.

const { validateFeedback, isFeedbackHoneypotHit, buildFeedbackRow, HEADER } = require("../lib/feedback-validate");
const { makeSheetWriter, readSheetsEnv, makeSheetsClientFromEnv } = require("../lib/crew-sheets");
const { createRateLimiter, parseBody, clientIp, sendJson } = require("./crew");

function createFeedbackHandler({ writeRow, rateLimiter = createRateLimiter(), now = () => new Date() }) {
  return async function feedbackHandler(req, res) {
    if (req.method !== "POST") {
      res.setHeader("Allow", "POST");
      return sendJson(res, 405, { ok: false, error: "Method not allowed." });
    }
    if (!rateLimiter.allow(clientIp(req))) {
      return sendJson(res, 429, { ok: false, error: "Too many notes from this connection. Please try again in a few minutes." });
    }
    let body;
    try {
      body = await parseBody(req);
    } catch (err) {
      return sendJson(res, 400, { ok: false, error: "We could not read the form. Please reload and try again." });
    }
    // A bot filled the hidden field: pretend it worked, store nothing.
    if (isFeedbackHoneypotHit(body)) return sendJson(res, 200, { ok: true });

    const result = validateFeedback(body);
    if (!result.ok) return sendJson(res, 400, { ok: false, error: result.general, fields: result.fields });

    try {
      await writeRow(buildFeedbackRow(result.values, now()));
    } catch (err) {
      console.error("feedback: sheet write failed", err && err.code, String((err && err.message) || "").slice(0, 200));
      return sendJson(res, 503, { ok: false, error: "We could not save your note right now." });
    }
    return sendJson(res, 200, { ok: true });
  };
}

// Production wiring: the Sheets client is created on first use and reused by warm instances.
let sheetWriter = null;
async function writeRowToSheet(row) {
  if (!sheetWriter) {
    const config = readSheetsEnv(process.env, { prefix: "FEEDBACK_SHEET", defaultTab: "Feedback" });
    if (!config) throw Object.assign(new Error("Feedback sheet environment variables are not set"), { code: "CONFIG" });
    sheetWriter = makeSheetWriter({
      sheets: makeSheetsClientFromEnv(config),
      spreadsheetId: config.spreadsheetId,
      tab: config.tab,
      header: HEADER,
    });
  }
  return sheetWriter.appendRow(row);
}

module.exports = createFeedbackHandler({ writeRow: writeRowToSheet });
module.exports.createFeedbackHandler = createFeedbackHandler;
