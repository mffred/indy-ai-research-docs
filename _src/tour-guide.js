/* Guided tours on the regular pages. A link with ?tour=<id>&stop=<n> shows a note card: what to look for here,
   with Back and Next moving between pages. The retro desktop has its own version of the card. */
(function(){
  if (document.documentElement.classList.contains("in-desktop")) return;
  const KEY = "mffTour", q = new URLSearchParams(location.search);
  const store = {get(){ try { return JSON.parse(sessionStorage.getItem(KEY)); } catch(e) { return null; } },
    set(v){ try { v ? sessionStorage.setItem(KEY, JSON.stringify(v)) : sessionStorage.removeItem(KEY); } catch(e) {} }};
  const link = (id, i) => `${MFF_TOURS[id].steps[i].url}?tour=${id}&stop=${i + 1}`;
  const path = p => p.replace(/\/(index\.html)?$/, "") || "/";
  let id = q.get("tour"), i = (parseInt(q.get("stop"), 10) || 1) - 1;
  const linked = !!MFF_TOURS[id] && !!MFF_TOURS[id].steps[i] && path(MFF_TOURS[id].steps[i].url) === path(location.pathname);
  if (!linked) {
    // wandered off the tour: offer the way back
    const s = store.get();
    if (!s || !MFF_TOURS[s.id] || !MFF_TOURS[s.id].steps[s.i] || path(location.pathname) === "/") return;
    ({id, i} = s);
  }
  const t = MFF_TOURS[id], st = t.steps[i], last = i === t.steps.length - 1;
  const css = document.createElement("style");
  css.textContent = `#tourCard{position:fixed;right:16px;bottom:16px;width:340px;max-height:60vh;overflow:auto;z-index:9000;box-sizing:border-box;padding:12px 16px 14px;background:#fff3a0;color:#1c2150;border:2px solid #1c2150;border-radius:8px;box-shadow:4px 4px 0 rgba(28,33,80,.45);font:16px/1.45 system-ui,sans-serif;text-align:left}
#tourCard .th{display:flex;justify-content:space-between;align-items:flex-start;gap:8px}
#tourCard .tn{margin:4px 0 0;font-size:13px;opacity:.75}
#tourCard .hd{margin:8px 0 0;font-weight:700;font-size:18px;line-height:1.25}
#tourCard .note{margin:6px 0 12px}
#tourCard a,#tourCard button{font:700 15px/1.2 system-ui,sans-serif;color:#1c2150;background:#fffbe0;border:1px solid #1c2150;border-radius:5px;padding:10px 16px;min-height:42px;box-sizing:border-box;cursor:pointer;text-decoration:none;display:inline-block}
#tourCard .nx{background:#1c2150;color:#fff}
#tourCard .row{display:flex;justify-content:space-between;gap:10px}
#tourCard .more{display:block;margin-bottom:10px;text-align:center}
#tourCard .tools{display:flex;gap:6px;flex:none}
#tourCard .tools button{padding:2px 10px;min-height:32px}
#tourCard.small .body{display:none}
#tourCard [hidden]{display:none}
@media (max-width:600px){#tourCard{left:8px;right:8px;bottom:8px;width:auto;max-height:45vh}}
@media print{#tourCard{display:none}}`;
  document.head.appendChild(css);
  const el = document.createElement("aside");
  el.id = "tourCard"; el.setAttribute("aria-label", "Guided tour: " + t.q);
  el.innerHTML = `<div class="th"><b></b><span class="tools"><button type="button" class="min"></button><button type="button" class="end" aria-label="End tour">×</button></span></div><div class="body"></div>`;
  el.querySelector(".th b").textContent = t.q;
  const body = el.querySelector(".body"), min = el.querySelector(".min");
  const add = (tag, cls, text, href, to) => { const x = document.createElement(tag); x.className = cls; x.textContent = text; if (href) x.href = href; (to || body).appendChild(x); return x; };
  add("p", "tn", `Stop ${i + 1} of ${t.steps.length}`);
  if (linked) {
    add("p", "hd", st.h);
    add("p", "note", st.note);
    if (st.more) add("a", "more", st.more[1], st.more[0]);
    const row = add("div", "row", "");
    if (i) add("a", "bk", "← Back", link(id, i - 1), row); else add("a", "bk", "All questions", "/#questions", row);
    add("a", "nx", last ? "Pick another question" : "Next →", last ? "/#questions" : link(id, i + 1), row);
    store.set({id, i});
  } else {
    add("a", "nx more", "Back to the tour", link(id, i));
  }
  // room to scroll the end of the page out from under the card
  const room = () => { document.body.style.paddingBottom = (el.offsetHeight + 24) + "px"; };
  const size = small => { el.classList.toggle("small", small); min.textContent = small ? "Show" : "Hide"; min.setAttribute("aria-expanded", !small); room(); };
  document.body.appendChild(el); size(false);
  min.onclick = () => size(!el.classList.contains("small"));
  el.querySelector(".end").onclick = () => {
    store.set(null); el.remove(); document.body.style.paddingBottom = "";
    const u = new URL(location.href); u.searchParams.delete("tour"); u.searchParams.delete("stop"); history.replaceState(null, "", u);
  };
  if (!linked || !st.at) return;
  // Pages draw their charts after loading, so keep looking for the heading until it stops moving, or the reader scrolls.
  let touched = false, tries = 0, lastTop = null, steady = 0;
  ["wheel", "touchstart", "keydown", "mousedown"].forEach(ev => addEventListener(ev, () => { touched = true; }, {once: true, passive: true}));
  (function seek(){
    if (touched || !el.isConnected) return;
    const h = [...document.querySelectorAll("h1,h2,h3")].find(x => x.textContent.trim().startsWith(st.at) && x.getClientRects().length);
    if (h) {
      h.style.background = "#fff3a0"; h.style.color = "#1c2150"; h.style.boxShadow = "0 0 0 5px #fff3a0";
      const top = Math.round(h.getBoundingClientRect().top + scrollY);
      steady = top === lastTop ? steady + 1 : 0; lastTop = top;
      scrollTo({top: Math.max(0, top - 16), behavior: "instant"});
      if (steady >= 3) return;
    }
    if (++tries < 40) setTimeout(seek, 200);
  })();
})();
