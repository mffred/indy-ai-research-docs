"""Which cited sites can retro mode's Browser window show? Writes _src/frame-hosts.json.

Run from the repo root after building: python3 _src/check-frames.py, then build again.
A site says whether other websites may display it in its response headers; a page can't override or
detect that, so the desktop only loads sites listed here and shows a card for everything else.
A site is listed whole only if every sampled link that answered allows it. Where a site is mixed
(indy.gov blocks its pages but not its contract PDFs), the sections that allow it are listed as "host/section/"."""
import concurrent.futures as cf, datetime, json, pathlib, re, urllib.request
from urllib.parse import urlsplit

ROOT = pathlib.Path(__file__).resolve().parent.parent
SAMPLES = 3   # links tested per site section (the first part of the path)

links = {}
for f in [*ROOT.rglob("*.html"), *ROOT.rglob("*.json")]:
    if f.relative_to(ROOT).parts[0] in ("_src", ".claude", "node_modules", "desktop", "games"):
        continue
    for u in re.findall(r'"(https://[^"\s<>\\$`{}]+)"', f.read_text(errors="ignore")):
        u = u.replace("&amp;", "&")
        h = urlsplit(u).hostname or ""
        if "." in h and not h.endswith("myfriendfred.org") and not h.startswith("fonts."):
            links.setdefault(h, set()).add(u)

def check(url):
    """(allowed, is_pdf), or None if the site didn't answer."""
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20)
    except Exception:
        return None
    h = r.headers
    csp = [re.search(r"frame-ancestors([^;]*)", c) for c in h.get_all("Content-Security-Policy") or []]
    blocked = (h.get("X-Frame-Options") or any(m and "*" not in m.group(1).split() for m in csp)
               or "attachment" in h.get("Content-Disposition", "") or urlsplit(r.url).scheme != "https")
    return not blocked, h.get("Content-Type", "").startswith("application/pdf")

def section(url):
    u = urlsplit(url)
    return u.hostname + "/" + (u.path.split("/") + [""])[1] + "/"

sections = {}
for urls in links.values():
    for u in urls:
        sections.setdefault(section(u), []).append(u)
sample = []
for host, urls in links.items():
    # the busiest sections of each site, a few links from each
    mine = sorted((k for k in sections if k.split("/")[0] == host), key=lambda k: (-len(sections[k]), k))
    for k in mine[:8]:
        us = sorted(sections[k])
        sample += us[::max(1, len(us) // SAMPLES)][:SAMPLES]

with cf.ThreadPoolExecutor(12) as pool:
    results = {u: r for u, r in zip(sample, pool.map(check, sample)) if r}

allow, pdf, answered = [], [], set()
def judge(key, urls):
    got = [results[u] for u in urls if u in results]
    if got and all(ok for ok, _ in got):
        allow.append(key)
        if all(p for _, p in got):
            pdf.append(key)
        return True
    return False

for host in sorted(links):
    answered.update([host] if any(u in results for u in links[host]) else [])
    if not judge(host, links[host]):
        for k in sorted(k for k in sections if k.split("/")[0] == host):
            judge(k, sections[k])
(ROOT / "_src" / "frame-hosts.json").write_text(
    json.dumps({"checked": datetime.date.today().isoformat(), "allow": allow, "pdf": pdf}, indent=1) + "\n")
ok = sum(u.split("/")[2] in allow or section(u) in allow for urls in links.values() for u in urls)
print(f"{ok} of {sum(map(len, links.values()))} links can show; {len(links) - len(answered)} of {len(links)} sites didn't answer")
