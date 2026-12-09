  // Shared by the two housing pages (build.py inlines this): point-in-shape, folding tables, address lookup.
  function inRing(pt, r) { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [xi, yi] = r[i], [xj, yj] = r[j]; if ((yi > pt[1]) !== (yj > pt[1]) && pt[0] < (xj - xi) * (pt[1] - yi) / (yj - yi) + xi) c = !c; } return c; }
  const inRings = (pt, rings) => rings.reduce((c, r) => inRing(pt, r) ? !c : c, false);

  function folds() {
    document.querySelectorAll(".fold").forEach((f) => {
      const keep = +(f.dataset.rows || 8), body = f.querySelector(".fold-body"), btn = f.querySelector(".fold-more");
      const label = () => { const n = f.querySelectorAll("tbody tr").length, open = f.classList.contains("open"); f.classList.toggle("short", n <= keep + 1); btn.setAttribute("aria-expanded", open); btn.textContent = open ? "Show fewer ▴" : "Show all " + n + " " + f.dataset.unit + " ▾"; };
      const mark = () => { f.querySelectorAll("tbody tr").forEach((r, i) => r.classList.toggle("fold-hide", !r.classList.contains("sel") && i >= keep)); label(); };
      new MutationObserver(mark).observe(body.querySelector("tbody"), { childList: true });
      mark(); btn.onclick = () => { f.classList.toggle("open"); label(); };
    });
  }

  function addressSearch(onPoint) {
      let sugg = [], active = -1, timer = null, seq = 0;
      const LOCATOR = "https://gis.indy.gov/server/rest/services/Locators/IndyAddresses/GeocodeServer";
      const found = (msg, err) => { const f = $("#dtFound"); f.hidden = !msg; f.textContent = msg || ""; f.classList.toggle("err", !!err); };
      const inp = $("#dtAddr"), ul = $("#dtSugg");
      function list() { ul.innerHTML = sugg.map((s, i) => '<li role="option" aria-selected="' + (i === active) + '">' + esc(s.text) + "</li>").join(""); ul.hidden = !sugg.length; inp.setAttribute("aria-expanded", sugg.length ? "true" : "false"); ul.querySelectorAll("li").forEach((li, i) => li.addEventListener("mousedown", (e) => { e.preventDefault(); inp.value = sugg[i].text; const s = sugg[i]; close(); geocode(s.text, s.magicKey); })); }
      function close() { clearTimeout(timer); seq++; sugg = []; active = -1; list(); }
      async function suggest(text) { const my = ++seq; try { const r = await (await fetch(LOCATOR + "/suggest?f=json&maxSuggestions=6&location=-86.15,39.77&text=" + encodeURIComponent(text))).json(); if (my !== seq) return; sugg = (r.suggestions || []).filter((s) => !s.isCollection); active = -1; list(); } catch (e) { } }
      async function geocode(text, key) {
        found("Looking up the address…");
        try {
          const r = await (await fetch(LOCATOR + "/findAddressCandidates?f=json&outSR=4326&maxLocations=6&location=-86.15,39.77&SingleLine=" + encodeURIComponent(text) + (key ? "&magicKey=" + encodeURIComponent(key) : ""))).json();
          const c = (r.candidates || []).find((x) => x.score >= 80);
          if (!c) return found("No match for that address in Marion County. Check the spelling, or add the city.", true);
          onPoint([c.location.x, c.location.y], c.address, found);
        } catch (e) { found("The city's address service didn't respond. Try again in a moment.", true); }
      }
      inp.addEventListener("input", () => { clearTimeout(timer); const t = inp.value.trim(); if (t.length < 4) return close(); timer = setTimeout(() => suggest(t), 250); });
      inp.addEventListener("keydown", (e) => { if (!sugg.length) return; if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); active = (active + (e.key === "ArrowDown" ? 1 : sugg.length - 1)) % sugg.length; list(); } else if (e.key === "Escape") close(); else if (e.key === "Enter" && active >= 0) { e.preventDefault(); const s = sugg[active]; inp.value = s.text; close(); geocode(s.text, s.magicKey); } });
      inp.addEventListener("blur", () => setTimeout(close, 150));
      $("#dtSearch").addEventListener("submit", (e) => { e.preventDefault(); const t = inp.value.trim(); if (!t) return; close(); geocode(t); });
    }
