/* Puts a "suggest a correction" flag next to each section of a document page: every h2, each
   campaign card on /flock-cancellations and each open department on /budget. The flag opens a short
   feedback form right on the page. It posts to /api/feedback, which saves the note to a private
   Google Sheet that reviewers check and resolve. No account or login is needed. If saving fails,
   the form offers the GitHub correction form (.github/ISSUE_TEMPLATE/correction.yml) instead.
   Loaded on every page by _src/build.py; pages render some sections in the browser, so it rescans
   whenever the content changes. */
(function () {
  var SITE = "https://airesearch.myfriendfred.org";
  var GITHUB = "https://github.com/mffred/indy-ai-research-docs/issues/new";
  var ICON = '<svg viewBox="0 0 16 16" aria-hidden="true" shape-rendering="crispEdges">' +
    '<rect class="pole" x="3" y="1" width="2" height="14"/><path class="cloth" d="M5 2h8l-2 3 2 3H5z"/></svg>';
  var KINDS = ["Correction", "A record or source", "Question or idea"];

  var win = document.querySelector("[data-ps-title]");
  var path = location.pathname.replace(/\/+$/, "") || "/";
  if (!win || path === "/") return; // the home page is an index, not a document

  function short(section) {
    return section.length > 120 ? section.slice(0, 117).replace(/\s+\S*$/, "") + "..." : section;
  }

  function githubUrl(section, message) {
    var q = new URLSearchParams({
      template: "correction.yml",
      title: "Correction: " + short(section),
      page: SITE + path,
      claim: "Section: " + section + "\n\n" + (message || "")
    });
    return GITHUB + "?" + q.toString().replace(/\+/g, "%20"); // spaces as %20; a literal + is already %2B
  }

  // ---------- The form (one dialog, shared by every flag) ----------
  var dlg, form, status, current = "";
  function build() {
    dlg = document.createElement("dialog");
    dlg.className = "fb";
    dlg.setAttribute("aria-labelledby", "fb-title");
    dlg.innerHTML =
      '<form method="dialog" novalidate>' +
      '<div class="fb-head"><h2 id="fb-title">Suggest a correction</h2><button type="button" class="fb-x" aria-label="Close">×</button></div>' +
      '<p class="fb-where">About: <b class="fb-section"></b></p>' +
      '<fieldset class="fb-kinds"><legend>What kind of note is this?</legend>' +
      KINDS.map(function (k, i) { return '<label><input type="radio" name="kind" value="' + k + '"' + (i ? "" : " checked") + "> " + k + "</label>"; }).join("") +
      "</fieldset>" +
      '<label class="fb-f">What should it say, or what did you find?<textarea name="message" rows="5" maxlength="5000" required></textarea><span class="fb-err" data-for="message"></span></label>' +
      '<label class="fb-f">Link to your source <span class="fb-opt">(optional, but it helps us check)</span><input name="source" type="url" maxlength="500" placeholder="https://"><span class="fb-err" data-for="source"></span></label>' +
      '<div class="fb-row"><label class="fb-f">Your name <span class="fb-opt">(optional)</span><input name="name" maxlength="100" autocomplete="name"></label>' +
      '<label class="fb-f">Email <span class="fb-opt">(optional, only if you want a reply)</span><input name="email" type="email" maxlength="254" autocomplete="email"><span class="fb-err" data-for="email"></span></label></div>' +
      '<label class="fb-hp" aria-hidden="true">Website <input name="website" tabindex="-1" autocomplete="off"></label>' +
      '<p class="fb-note">Notes go to a private review sheet, not straight onto the site. Someone checks each one against its source before anything changes. Please don\'t include anything private.</p>' +
      '<p class="fb-status" role="status" aria-live="polite"></p>' +
      '<div class="fb-actions"><button type="button" class="fb-cancel">Cancel</button><button type="submit" class="fb-send">Send</button></div>' +
      "</form>";
    document.body.appendChild(dlg);
    form = dlg.querySelector("form");
    status = dlg.querySelector(".fb-status");
    dlg.querySelector(".fb-x").onclick = function () { dlg.close(); };
    form.addEventListener("submit", send);
  }

  function resetActions() {
    form.querySelector(".fb-actions").innerHTML = '<button type="button" class="fb-cancel">Cancel</button><button type="submit" class="fb-send">Send</button>';
    form.querySelector(".fb-cancel").onclick = function () { dlg.close(); };
  }

  function open(section) {
    if (!dlg) build();
    current = section;
    form.reset();
    resetActions();
    dlg.querySelectorAll(".fb-err").forEach(function (e) { e.textContent = ""; });
    status.textContent = ""; status.className = "fb-status";
    dlg.querySelector(".fb-section").textContent = short(section) || document.title;
    dlg.showModal();
    form.querySelector("textarea").focus();
  }

  function send(e) {
    e.preventDefault();
    var data = {
      page: path, section: current,
      kind: (form.querySelector('input[name="kind"]:checked') || {}).value || "",
      message: form.elements.message.value, source: form.elements.source.value,
      name: form.elements.name.value, email: form.elements.email.value,
      website: form.elements.website.value
    };
    dlg.querySelectorAll(".fb-err").forEach(function (el) { el.textContent = ""; });
    if (data.message.trim().length < 10) {
      dlg.querySelector('[data-for="message"]').textContent = "Please say a little more (at least 10 characters).";
      return;
    }
    var btn = dlg.querySelector(".fb-send");
    btn.disabled = true;
    status.className = "fb-status"; status.textContent = "Sending…";
    fetch("/api/feedback", { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json" }, body: JSON.stringify(data) })
      .then(function (r) { return r.json().catch(function () { return { ok: false }; }).then(function (j) { j.status = r.status; return j; }); })
      .then(function (j) {
        if (j.ok) {
          status.className = "fb-status ok";
          status.textContent = "Thanks! Your note is in the review queue.";
          form.querySelector(".fb-actions").innerHTML = '<button type="button" class="fb-send">Close</button>';
          form.querySelector(".fb-actions button").onclick = function () { dlg.close(); };
          return;
        }
        if (j.status === 400 && j.fields) {
          Object.keys(j.fields).forEach(function (k) {
            var el = dlg.querySelector('[data-for="' + k + '"]');
            if (el) el.textContent = j.fields[k];
          });
          status.className = "fb-status bad"; status.textContent = j.error || "Please check the form.";
          btn.disabled = false;
          return;
        }
        fail(data, j.status === 429 ? j.error : "");
      })
      .catch(function () { fail(data); });
  }

  // Saving didn't work (the sheet isn't reachable, or there's no server, as in a local preview):
  // offer the GitHub form with the note already filled in
  function fail(data, msg) {
    status.className = "fb-status bad";
    status.innerHTML = (msg ? msg.replace(/[&<>]/g, "") + " " : "We couldn't save your note right now. ") +
      'Try again in a few minutes, or <a target="_blank" rel="noopener">send it through GitHub</a> instead (needs a free GitHub account).';
    status.querySelector("a").href = githubUrl(data.section, data.message + (data.source ? "\n\nSource: " + data.source : ""));
    dlg.querySelector(".fb-send").disabled = false;
  }

  // ---------- Flags ----------
  function flag(section, label) {
    var b = document.createElement("button");
    b.type = "button";
    b.className = "fix";
    b.title = "Suggest a correction to this section";
    b.setAttribute("aria-label", "Suggest a correction to “" + section + "”");
    b.innerHTML = ICON + (label ? "<span>" + label + "</span>" : "");
    b.addEventListener("click", function (e) { e.preventDefault(); e.stopPropagation(); open(section); });
    return b;
  }

  function text(el) { return el ? el.textContent.replace(/\s+/g, " ").trim() : ""; }

  function scan() {
    win.querySelectorAll("h2").forEach(function (h) {
      if (h.querySelector(".fix") || h.closest("a")) return;
      h.appendChild(flag(text(h)));
    });
    win.querySelectorAll(".card .title-row").forEach(function (row) {
      if (row.querySelector(".fix")) return;
      row.appendChild(flag(text(row.querySelector("h3"))));
    });
    win.querySelectorAll(".dept.open > .detail").forEach(function (d) {
      if (d.querySelector(":scope > .fix-row")) return;
      var name = text(d.parentElement.querySelector(".dept-name small")) || text(d.parentElement.querySelector(".dept-name b"));
      var row = document.createElement("div");
      row.className = "fix-row";
      row.appendChild(flag(name, "Suggest a correction"));
      d.insertBefore(row, d.firstChild);
    });
  }

  // Any page can open the form from its own link or button: <a href="#" data-feedback="Section name">
  document.addEventListener("click", function (e) {
    var t = e.target.closest && e.target.closest("[data-feedback]");
    if (!t) return;
    e.preventDefault();
    open(t.getAttribute("data-feedback") || document.title);
  });

  var queued = false;
  new MutationObserver(function () {
    if (queued) return;
    queued = true;
    requestAnimationFrame(function () { queued = false; scan(); });
  }).observe(win, { childList: true, subtree: true });
  scan();
})();
