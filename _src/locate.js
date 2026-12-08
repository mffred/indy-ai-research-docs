// Shared address lookup, inlined by build.py into the pages with an address search.
// Street names repeat across Marion County's cities, so never swap in a match from somewhere else:
// a typed ZIP or suburb has to match, and two places that fit equally well are offered as a choice.
// The composite locator finds suburb addresses that IndyAddresses misses, but only IndyAddresses has /suggest.
const indyLocate = (function () {
  const FIND = "https://gis.indy.gov/server/rest/services/Locators/IndyComposite/GeocodeServer/findAddressCandidates?f=json&outSR=4326&maxLocations=10&outFields=Addr_type&location=-86.15,39.77&SingleLine=";
  const bare = (a) => a.toUpperCase().replace(/\bIN\b|[^A-Z0-9]/g, "");
  let seq = 0;

  function narrow(text, list) {
    // A full address picked from the suggestions needs no second question
    const same = list.find((x) => bare(x.address) === bare(text));
    if (same) return { places: [same], sure: true, fits: true };
    const typed = text.toUpperCase().trim(), zip = (typed.match(/[ ,](46\d{3})(-\d{4})?$/) || [])[1];
    const city = ["BEECH GROVE", "LAWRENCE", "SPEEDWAY", "SOUTHPORT"].find((c) => new RegExp("[, ]" + c + "(,? *IN)?(,? *46\\d{3}(-\\d{4})?)?$").test(typed));
    const fits = list.filter((x) => (!zip || x.address.includes(zip)) && (!city || x.address.toUpperCase().includes(", " + city)));
    const pool = fits.length ? fits : list, top = Math.max(...pool.map((x) => x.score)), places = [];
    pool.filter((x) => x.score >= top - 2).forEach((x) => {
      if (!places.some((y) => bare(y.address) === bare(x.address) || (Math.abs(y.location.x - x.location.x) < 0.003 && Math.abs(y.location.y - x.location.y) < 0.003))) places.push(x);
    });
    return { places: places.slice(0, 4), sure: fits.length > 0 && places.length === 1, fits: fits.length > 0 };
  }

  // say(message, isError) writes to the page's status element, box; pick(candidate) shows the result.
  return async function (text, { box, say, pick }) {
    const my = ++seq;
    const use = async (c) => {
      await pick(c);
      if ((c.attributes || {}).Addr_type === "StreetAddress") box.append(" This point is estimated from the street's address numbers.");
    };
    say("Looking up the address…");
    try {
      const good = ((await (await fetch(FIND + encodeURIComponent(text))).json()).candidates || []).filter((x) => x.score >= 80 && (x.attributes || {}).Addr_type !== "StreetName") // a whole street has no one district
        .map((x) => ({ ...x, address: x.address.replace(/^\d+, (?=\d)/, "") })); // parcel matches lead with a parcel number
      if (my !== seq) return;
      if (!good.length) return say("No match for that address in Marion County. Check the house number and spelling, or add the city.", true);
      const r = narrow(text, good);
      if (r.sure) return await use(r.places[0]);
      say(r.fits ? "Which address do you mean? If none of these is yours, check the spelling or add the ZIP code."
        : "No match with that city or ZIP code. Did you mean one of these?");
      r.places.forEach((c) => {
        const b = document.createElement("button");
        b.type = "button"; b.textContent = c.address;
        b.style.cssText = "display:block;font:inherit;font-size:14px;margin-top:6px;padding:6px 10px;border:1px solid #8a8f98;background:#fff;color:#111;cursor:pointer;text-align:left";
        b.addEventListener("click", async () => { seq++; say("Looking up the address…"); try { await use(c); } catch (e) { say("Something didn't load. Try again in a moment.", true); } });
        box.appendChild(b);
      });
    } catch (e) { if (my === seq) say("The city's address service didn't respond. Try again in a moment.", true); }
  };
})();
