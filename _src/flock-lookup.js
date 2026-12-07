(function () {
  const D = __DATA__;
  const SPONSORS = [7, 8, 13, 14, 18, 22];  // Proposal 395 sponsors' districts
  const LOCATOR = "https://gis.indy.gov/server/rest/services/Locators/IndyAddresses/GeocodeServer";
  const $ = (s) => document.querySelector(s);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const dist = (n) => D.districts.find((d) => d.n === n);
  const inRing = (pt, r) => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [xi, yi] = r[i], [xj, yj] = r[j]; if ((yi > pt[1]) !== (yj > pt[1]) && pt[0] < (xj - xi) * (pt[1] - yi) / (yj - yi) + xi) c = !c; } return c; };
  let map, shapes = {}, home = null, pin = null;

  const mapEl = $("#flMap");
  if (mapEl && window.L) {
    map = L.map(mapEl, { scrollWheelZoom: false, preferCanvas: true });
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' }).addTo(map);
    map.attributionControl.setPrefix(false);
    const all = [];
    D.districts.forEach((d) => {
      const g = L.polygon(d.polys.map((p) => p.map((r) => r.map(([x, y]) => [y, x]))), { color: "#17244f", weight: 1, fillOpacity: 0 }).addTo(map);
      g.bindTooltip("District " + d.n + (d.member ? " · " + esc(d.member) : "") + "<br>" + d.all + " mapped readers", { sticky: true });
      g.on("click", () => select(d.n)); shapes[d.n] = g; all.push(g);
    });
    D.points.forEach(([lat, lon, flock, n]) => L.circleMarker([lat, lon], { radius: 4, color: "#fdf7e2", weight: 1, fillColor: "#096a44", fillOpacity: 1 })
      .bindTooltip((flock ? "Flock reader" : "Plate reader") + " · District " + n).addTo(map));
    map.fitBounds(L.featureGroup(all).getBounds(), { padding: [6, 6] });
  }

  const bars = $("#flBars");
  if (bars) {
    const sorted = [...D.districts].sort((a, b) => b.all - a.all || a.n - b.n), max = sorted[0].all;
    bars.innerHTML = sorted.map((d) => '<tr data-n="' + d.n + '"><td><button type="button">District ' + d.n + "</button> <span>" + esc(d.member || "") + '</span></td><td><div><i style="width:' + (100 * d.all / max).toFixed(1) + '%"></i><b>' + d.all + "</b></div></td></tr>").join("");
    bars.querySelectorAll("tr").forEach((tr) => tr.addEventListener("click", () => { select(+tr.dataset.n); mapEl.scrollIntoView({ behavior: "smooth", block: "center" }); }));
  }

  function select(n, at) {
    if (home && shapes[home]) shapes[home].setStyle({ weight: 1, fillOpacity: 0 });
    home = n;
    document.querySelectorAll("#flBars tr").forEach((tr) => tr.classList.toggle("on", +tr.dataset.n === n));
    if (!map || !n) return;
    shapes[n].setStyle({ weight: 4, fillColor: "#096a44", fillOpacity: 0.12 });
    if (pin) pin.remove();
    if (at) { pin = L.circleMarker(at, { radius: 8, color: "#17244f", weight: 3, fillColor: "#f2c200", fillOpacity: 1 }).bindTooltip("Your address").addTo(map); map.setView(at, 13); }
    else map.fitBounds(shapes[n].getBounds(), { padding: [20, 20] });
  }

  const form = $("#flSearch");
  if (!form) return;
  const inp = $("#flAddr"), out = $("#flFound"), list = $("#flSugg");
  let timer, seq = 0;
  const say = (h, bad) => { out.innerHTML = h; out.className = "found" + (bad ? " bad" : ""); };
  async function geocode(text) {
    say("Looking up the address…");
    try {
      const r = await (await fetch(LOCATOR + "/findAddressCandidates?f=json&outSR=4326&maxLocations=6&location=-86.15,39.77&SingleLine=" + encodeURIComponent(text))).json();
      const c = (r.candidates || []).find((x) => x.score >= 80);
      if (!c) return say("No match for that address in Marion County. Check the spelling, or add the city.", true);
      const d = D.districts.find((x) => x.polys.some((p) => inRing([c.location.x, c.location.y], p[0])));
      if (!d) return say(esc(c.address) + " isn't inside a council district.", true);
      say("<b>" + esc(c.address) + "</b> is in <b>District " + d.n + "</b>" + (d.member ? ", represented by <b>" + esc(d.member) + "</b>" : "") + ". " +
        (SPONSORS.includes(d.n) ? "Your councilor is a sponsor of Proposal 395. " : "Your councilor is not listed as a sponsor of Proposal 395. ") +
        "Volunteers have mapped " + d.all + " plate readers in the district.");
      select(d.n, [c.location.y, c.location.x]);
    } catch (e) { say("The city's address service didn't respond. Try again in a moment.", true); }
  }
  inp.addEventListener("input", () => {
    clearTimeout(timer); const t = inp.value.trim(); if (t.length < 4) return;
    timer = setTimeout(async () => { const my = ++seq; try {
      const r = await (await fetch(LOCATOR + "/suggest?f=json&maxSuggestions=6&location=-86.15,39.77&text=" + encodeURIComponent(t))).json();
      if (my === seq) list.innerHTML = (r.suggestions || []).filter((s) => !s.isCollection).map((s) => '<option value="' + esc(s.text) + '">').join("");
    } catch (e) { } }, 250);
  });
  form.addEventListener("submit", (e) => { e.preventDefault(); const t = inp.value.trim(); if (t) geocode(t); });
})();
