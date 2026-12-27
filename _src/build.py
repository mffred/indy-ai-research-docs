"""Builds the static site from _src into the site root. Run: python3 _src/build.py"""
import pathlib, markdown, re, html, urllib.parse, json, sys, datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "_src"
UPDATED = "September 28, 2026"  # default "last updated" date; pages updated since carry their own below
VOTES_UPDATED = "December 22, 2026"
FLOCK_UPDATED = "December 22, 2026"
CANCEL_UPDATED = "December 22, 2026"
BUDGET_UPDATED = "December 22, 2026"
SITE = "https://airesearch.myfriendfred.org"
ISSUES = "https://github.com/mffred/indy-ai-research-docs/issues/new"

FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Young+Serif&family=Bitter:ital,wght@0,400;0,500;0,600;0,700;1,400&family=IBM+Plex+Mono:wght@400;500&display=swap">'

def head(title, desc):
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta name="robots" content="index, follow">
{FONTS}
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png">
<link rel="icon" type="image/png" sizes="64x64" href="/assets/favicon-64.png">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="stylesheet" href="/assets/site.css">
'''

# Site menu: grouped dropdowns. Each group is (name, [(heading or None, [(href, label, key)])]); key matches bar(current).
# bar() puts the groups, headings and pages in A-Z order (Fred's choice), with each section's overview page first
# and Social apart at the far right, so the order written here doesn't matter.
NAV_GROUPS = [
    ("City Council", [(None, [("/find-my-district", "Find my district", "finder"), ("/council-votes", "Council votes", "votes"), ("/council-votes/focus", "What the Council acts on", "focus"), ("/council-quiz", "Councilor quiz", "quiz"), ("/turnout", "Election map", "citymap")])]),
    ("Money", [("Budgets", [("/budget", "City budget", "budget"), ("/budget/vs-actual", "Budget vs. actual", "budget-vs"), ("/budget/annual-report", "Audited finances", "budget-audit"), ("/beech-grove-budget", "Beech Grove budget", "bg")]),
               ("Contracts", [("/contracts", "Who gets city contracts", "ct"), ("/contracts/vendors", "Look up a vendor", "ct-vendors"), ("/contracts/departments", "Contracts by department", "ct-depts"), ("/contracts/amendments", "Contracts that grew", "ct-amend"), ("/contracts/money-in-politics", "Money in politics", "ct-politics")]),
               ("TIF", [("/tif", "TIF districts", "tif"), ("/tif/money", "TIF money in and out", "tif-money"), ("/tif/debt", "TIF borrowing and debt", "tif-debt")])]),
    ("Neighborhoods", [("Census", [("/census", "Who lives in each district", "ce"), ("/census/tracts", "Census tract map", "ce-tracts"), ("/census/change", "How districts changed", "ce-change")]),
                       ("Health", [("/health", "Health by district", "health")]),
                       ("Jobs", [("/jobs", "Jobs by district", "jobs")]),
                       ("Schools", [("/schools", "Schools by district", "schools")]),
                       ("Housing", [("/housing", "Vacant and blighted homes", "housing"), ("/housing/prices", "Home prices and incomes", "housing-prices"), ("/housing/owners", "Out-of-state owners", "housing-owners"), ("/housing/rent", "Rent and evictions", "housing-rent"), ("/housing/homelessness", "Homelessness", "housing-need"), ("/housing/camping", "Camping law", "housing-camping")])]),
    ("Police", [("Flock cameras", [("/flock", "Flock in Indianapolis", "flock"), ("/flock/proposal-395", "Proposal 395", "flock-395"), ("/flock/options", "Options for rules", "flock-options"), ("/flock/experts", "What experts recommend", "flock-experts"), ("/flock/get-involved", "Get involved", "flock-involved"), ("/flock/prices", "Price list", "flock-prices"), ("/flock/record", "Full record", "flock-record"), ("/flock-cancellations", "How cities dropped Flock", "cancel")]),
                ("IMPD", [("/police", "Police overview", "police"), ("/police/records", "Police accountability", "police-records"), ("/police/funding", "Police funding", "police-funding"), ("/police/response-times", "Police response times", "police-response"), ("/police/crime", "Crime by district", "police-crime"), ("/police/clearance", "Cases cleared", "police-clearance"), ("/police/traffic-tickets", "Traffic tickets", "police-tickets"), ("/police/force-by-district", "Force by district", "police-force"), ("/police/records-request", "Ask for police records", "police-ask"), ("/police/data-inconsistencies", "Data inconsistencies", "police-concerns")]),
                ("Other cities", [("/police/other-cities", "All three compared", "police-cities"), ("/police/beech-grove", "Beech Grove police", "police-beech-grove"), ("/police/lawrence", "Lawrence police", "police-lawrence"), ("/police/speedway", "Speedway police", "police-speedway")]),
                ("Sheriff", [("/police/sheriff", "Marion County Sheriff", "police-sheriff")])]),
    ("Streets", [("Public works", [("/public-works", "Is the city keeping up?", "pw"), ("/public-works/my-street", "My street", "pw-street"), ("/public-works/repairs", "Potholes and repairs", "pw-repairs"), ("/public-works/paving", "Paving by district", "pw-paving"), ("/public-works/road-projects", "Road projects", "pw-roads"), ("/road-funding", "How roads are funded", "road-funding")]),
                 ("Transit", [("/transit", "Bus service by district", "transit")]),
                 ("Traffic safety", [("/traffic-safety", "Traffic safety", "ts"), ("/traffic-safety/map", "Crash map", "ts-map"), ("/traffic-safety/streets", "Most dangerous streets", "ts-streets"), ("/traffic-safety/walking-biking", "Walking and biking", "ts-walk"), ("/traffic-safety/decisions", "Safety decisions and money", "ts-decisions"), ("/traffic-safety/plan", "Vision Zero plan", "ts-plan"), ("/traffic-safety/intersection-studies", "Intersection safety studies", "ts-studies"), ("/traffic-safety/interstates", "Interstate plans", "ts-propel")])]),
    ("Social", [(None, [("https://www.instagram.com/mffred/", "Instagram @mffred", "ig"), ("https://www.youtube.com/@mffred", "YouTube @mffred", "yt"), ("https://www.tiktok.com/@mffred3", "TikTok @mffred3", "tt"), ("/year-in-review", "My year on Instagram", "yir")])]),
]
NAV_FIRST = {"/find-my-district", "/police", "/budget", "/contracts", "/tif", "/public-works", "/traffic-safety", "/census", "/police/other-cities"}
# Styles and script live inline so a cached site.css can't leave the menu half-styled.
NAV_CSS = (
    "<style>"
    ".site-bar nav{align-items:center}"
    ".site-bar .nav-group{position:relative}"
    ".site-bar .nav-group summary{list-style:none;cursor:pointer;font:500 13px/20px var(--ps-sans,inherit);color:var(--ps-navy,inherit);padding:2px 10px;margin:2px 0;user-select:none}"
    ".site-bar .nav-group summary::-webkit-details-marker{display:none}"
    # Pages with their own summary/header styles (How Cities Dropped Flock) mustn't restyle the menu
    ".site-bar .nav-group summary::before{content:none !important}"
    "header.site-bar{flex-direction:row}"
    ".site-bar .nav-group summary::after{content:\"\";display:inline-block;margin-left:6px;vertical-align:2px;border:4px solid transparent;border-top-color:currentColor;border-bottom:0}"
    ".site-bar .nav-group[open] summary,.site-bar .nav-group summary:hover{background:var(--ps-navy,#17244f);color:var(--ps-cream,#fdf7e2)}"
    ".site-bar .nav-group.has-current summary{box-shadow:inset 0 -3px 0 var(--ps-green-ink,#096a44)}"
    ".site-bar .nav-group[open].has-current summary{box-shadow:none}"
    ".site-bar .nav-group .menu{position:absolute;top:100%;left:0;z-index:1000;min-width:220px;display:flex;flex-direction:column;padding:4px 0;"
    "background:var(--ps-cream,#fdf7e2);border:1px solid var(--ps-navy,#17244f);box-shadow:var(--ps-drop-menu,2px 2px 0 0 rgba(23,36,79,.6))}"
    ".site-bar .nav-group .menu a{margin:0 !important;padding:4px 14px !important;white-space:nowrap}"
    ".site-bar .nav-group .menu a:hover{background:var(--ps-navy,#17244f);color:var(--ps-cream,#fdf7e2) !important}"
    ".site-bar .nav-toggle{display:none}"
    # Groups with headings lay them out side by side; Social sits at the far right
    ".site-bar .nav-group .menu.nav-cols{flex-direction:row;flex-wrap:wrap;align-items:flex-start;gap:0 6px;width:max-content;max-width:calc(100vw - 24px)}"
    ".site-bar .nav-group .nav-col{display:flex;flex-direction:column}"
    ".site-bar .nav-group .menu b{font:700 11px/1.4 var(--ps-sans,inherit);text-transform:uppercase;letter-spacing:.05em;color:var(--ps-green-ink,#096a44);padding:4px 14px 3px;margin-bottom:2px;border-bottom:1px solid var(--ps-peri,#768dc6)}"
    "@media (min-width:701px){header.site-bar nav{flex:1 1 auto}.site-bar .nav-group.nav-social{margin-left:auto}.site-bar .nav-social .menu{left:auto;right:0}}"
    "@media (max-width:700px){.site-bar .nav-group .menu.nav-cols{flex-direction:column;flex-wrap:nowrap;align-items:stretch;width:auto;max-width:none}.site-bar.menu-open .nav-group .menu b{padding:10px 20px 4px}.site-bar .nav-group .menu{position:static;box-shadow:none;min-width:0;margin:0 0 4px}"
    ".site-bar nav{width:100%}.site-bar .nav-group[open]{flex-basis:100%}"
    # Hamburger: the menu is folded away on phones until the button is pressed
    ".site-bar .nav-toggle{display:inline-flex;flex-direction:column;justify-content:center;gap:4px;width:42px;height:34px;padding:0 10px;margin:3px 0 3px auto;flex:none;"
    "background:var(--ps-cream,#fdf7e2);border:1px solid var(--ps-navy,#17244f);border-radius:0;cursor:pointer;box-shadow:inset 1px 1px 0 #fff,inset -1px -1px 0 var(--ps-peri,#768dc6)}"
    ".site-bar .nav-toggle span{display:block;height:3px;background:var(--ps-navy,#17244f);transition:transform .15s,opacity .15s}"
    ".site-bar.menu-open .nav-toggle{background:var(--ps-navy,#17244f)}.site-bar.menu-open .nav-toggle span{background:var(--ps-cream,#fdf7e2)}"
    ".site-bar.menu-open .nav-toggle span:nth-child(1){transform:translateY(7px) rotate(45deg)}"
    ".site-bar.menu-open .nav-toggle span:nth-child(2){opacity:0}"
    ".site-bar.menu-open .nav-toggle span:nth-child(3){transform:translateY(-7px) rotate(-45deg)}"
    "header.site-bar nav{display:none}"
    "header.site-bar.menu-open nav{display:flex;flex-direction:column;align-items:stretch;flex-wrap:nowrap;padding:2px 0 8px;max-height:calc(100dvh - 60px);overflow-y:auto}"
    ".site-bar.menu-open nav>a,.site-bar.menu-open .nav-group summary{padding:10px 8px !important;margin:0 !important;font-size:15px !important}"
    ".site-bar.menu-open .nav-group .menu a{padding:9px 20px !important;white-space:normal}}"
    "</style>"
)
NAV_JS = (
    "<script>(function(){var g=document.querySelectorAll('.site-bar .nav-group');"
    "g.forEach(function(d){d.addEventListener('toggle',function(){if(!d.open)return;g.forEach(function(o){if(o!==d)o.open=false});"
    "var m=d.querySelector('.menu');m.style.transform='';if(matchMedia('(min-width:701px)').matches){var r=m.getBoundingClientRect(),w=document.documentElement.clientWidth,x=Math.max(Math.min(0,w-8-r.right),8-r.left);if(x)m.style.transform='translateX('+x+'px)'}})});"
    "document.addEventListener('click',function(e){g.forEach(function(d){if(d.open&&!d.contains(e.target))d.open=false})});"
    "document.addEventListener('keydown',function(e){if(e.key==='Escape')g.forEach(function(d){if(d.open){d.open=false;d.querySelector('summary').focus()}})});"
    "var h=document.querySelector('header.site-bar'),t=h&&h.querySelector('.nav-toggle');if(t){"
    "function set(o){h.classList.toggle('menu-open',o);t.setAttribute('aria-expanded',String(o));t.setAttribute('aria-label',o?'Close menu':'Open menu')}"
    "t.addEventListener('click',function(){set(!h.classList.contains('menu-open'))});"
    "document.addEventListener('keydown',function(e){if(e.key==='Escape'&&h.classList.contains('menu-open')){set(false);t.focus()}});"
    "matchMedia('(min-width:701px)').addEventListener('change',function(m){if(m.matches)set(false)})}})()</script>"
)

# Retro mouse cursors (original pixel art, _src/make-cursors.py): the desktop and the pages inside its windows
_cspec = __import__("importlib.util").util.spec_from_file_location("make_cursors", SRC / "make-cursors.py")
_cur = __import__("importlib.util").util.module_from_spec(_cspec); _cspec.loader.exec_module(_cur)

# Guided tours: one list (tours.json) for the home page, the on-page tour card (tour-guide.js) and the retro desktop
TOURS = json.loads((SRC / "tours.json").read_text())
_page_urls = dict(re.findall(r'^\s*(\w+):\s*\{t:[^\n]*?\bu:\s*"([^"]+)"', (SRC / "desktop.html").read_text(), re.M))
def _tour_stops(t):
    stops, url = [], None
    for st in t["steps"]:
        url = _page_urls[st["k"]] if "k" in st else url  # the closing note stays on the last page
        s = {"url": url, "at": st.get("at", ""), "h": st["h"], "note": st["note"]}
        if "more" in st:
            s["more"] = [_page_urls[st["more"][0]], st["more"][1]]
        stops.append(s)
    return {"g": t["g"], "q": t["q"], "d": t["d"], "steps": stops}
_tours_web = {k: _tour_stops(t) for k, t in TOURS.items()}
(ROOT / "assets" / "tours.js").write_text("// Generated by _src/build.py from _src/tours.json and _src/tour-guide.js. Do not edit.\nconst MFF_TOURS = "
    + json.dumps(_tours_web) + ";\n" + (SRC / "tour-guide.js").read_text())

def bar(current):
    cur = ' aria-current="page"'
    link = lambda h, label, k: f'<a href="{h}"{cur if k == current else ""}{" target=_blank rel=noopener" if h.startswith("http") else ""}>{label}</a>'
    az = lambda item: (item[0] not in NAV_FIRST, item[1].lower())
    groups = []
    for name, sections in sorted(NAV_GROUPS, key=lambda g: (g[0] == "Social", g[0].lower())):
        # Every TIF and budget page (research, findings, contribute too) lights up the Money menu
        here = any(k == current for _, links in sections for _, _, k in links) or (name == "Money" and current.startswith(("tif", "budget")))
        cols = [(head, "".join(link(*item) for item in sorted(links, key=az))) for head, links in sorted(sections, key=lambda s: (s[0] or "").lower())]
        menu = "".join(f'<div class="nav-col"><b>{head}</b>{items}</div>' if head else items for head, items in cols)
        groups.append(f'<details class="nav-group{" has-current" if here else ""}{" nav-social" if name == "Social" else ""}"><summary>{name}</summary>'
                      f'<div class="menu{" nav-cols" if len(cols) > 1 else ""}">{menu}</div></details>')
    nav = "".join(groups)
    # "Retro mode" opens /desktop, which shows these same pages inside windows; there the bar is hidden (in-desktop).
    inframe = '<style>' + _cur.stylesheet("html.in-desktop") + 'html.in-desktop .site-bar{display:none!important}@media (max-width:700px){.site-bar a.retro-link{display:none!important}}</style><script>try{if(window.top!==window&&window.top.location.pathname.indexOf("/desktop")===0)document.documentElement.classList.add("in-desktop")}catch(e){}</script>'
    return f'{inframe}{NAV_CSS}<header class="site-bar"><a class="brand" href="/">My Friend Fred Research Docs</a><button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav" aria-label="Open menu"><span></span><span></span><span></span></button><nav id="site-nav" aria-label="Site">{nav}<a class="retro-link" href="/desktop" title="Browse this site on a retro computer desktop">Retro mode</a></nav></header>{NAV_JS}<script src="/assets/tours.js" defer></script>'

def theme(page, container, title):
    """Load the Pinstripe theme last, and turn the page's main container into a titled window."""
    page = page.replace("</head>", '<link rel="stylesheet" href="/assets/pinstripe.css">\n<script src="/assets/corrections.js" defer></script>\n</head>', 1)
    return page.replace(container, f'{container} data-ps-title="{html.escape(title)}"', 1)

def correction_url(path):
    """GitHub issue form (.github/ISSUE_TEMPLATE/correction.yml) with the page pre-filled."""
    return ISSUES + "?" + urllib.parse.urlencode({"template": "correction.yml", "page": SITE + path})

def notice(path, updated=UPDATED):
    # Document pages get a correction flag on every section (assets/corrections.js); the home page, an index, links the form directly.
    if path == "/":
        fix = f'Found an error? <a href="{html.escape(correction_url(path))}" target="_blank" rel="noopener">Send a correction</a> with a link to your source.'
    else:
        fix = "Found an error? Use the flag next to any section to send a correction with a link to your source."
    return f'''<aside class="ai-notice" role="note"><span class="tag">AI draft</span><div><b>Preliminary research, generated with AI.</b> This page was drafted with an AI assistant (Claude) from public records and news reports. It may contain mistakes or miss context. Check the linked sources before you rely on, share or cite anything. {fix} Last updated {updated}.</div></aside>'''

def foot(updated=UPDATED):
    return f'''<footer class="site-foot">My Friend Fred Research Docs is a work in progress. Figures come from the linked public documents; summaries and analysis were generated with AI and spot-checked, not independently verified. Nothing here is legal or financial advice. Last updated {updated}.<br><b>Paid for by My Friend Fred for Indy.</b><br>Researched and built by Fred Miller (MFFRED), a Garfield Park homeowner running for City-County Council in District 19. More at <a href="https://www.myfriendfred.org/" target="_blank" rel="noopener">myfriendfred.org</a>.</footer>'''

FOOT = foot()

# ---------- Retro desktop (/desktop) ----------
# A late-90s style desktop: each public page opens inside a window (an iframe of the real page). Icons are original
# pixel art from desktop-icons.py and tif-icons.py. Self-contained: no site bar, its own styles and script.
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("desktop_icons", SRC / "desktop-icons.py"); _di = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_di)
_icons = _di.all_icons(32)
# the traffic safety and public works tab icons, prefixed so they can't clash with the desktop's own
for _pref, _file in (("ts_", "traffic-icons.py"), ("pw_", "public-works-icons.py"), ("ct_", "contracts-icons.py"), ("ce_", "census-icons.py"), ("pl_", "police-icons.py"), ("hs_", "housing-icons.py")):
    _s = _ilu.spec_from_file_location(_file[:-3].replace("-", "_"), SRC / _file); _m = _ilu.module_from_spec(_s); _s.loader.exec_module(_m)
    _icons.update({_pref + k: v for k, v in _m.all_icons(32).items()})
d = (SRC / "desktop.html").read_text()
d = d.replace("__TOURS__", json.dumps(TOURS))
d = d.replace("/*__CURSORS__*/", _cur.stylesheet("html"))
d = d.replace("__FRAME_HOSTS__", (SRC / "frame-hosts.json").read_text().strip())  # from check-frames.py
d = d.replace("__ICONS__", json.dumps(_icons)).replace("__ICON_star__", _icons["star"]).replace("__ICON_fred__", _icons["fred"])
(ROOT / "desktop").mkdir(exist_ok=True)
(ROOT / "desktop" / "index.html").write_text(d)

# ---------- Flock page ----------
md = (SRC / "flock.md").read_text()
body = markdown.markdown(md, extensions=["tables", "fenced_code"])
body = re.sub(r"<table>", '<div class="tbl-wrap"><table>', body)
body = re.sub(r"</table>", "</table></div>", body)
body = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', body)
flock_css = '''<style>
.doc{max-width:980px;margin:0 auto;padding-top:28px}
.doc h1{font-size:clamp(32px,5.5vw,46px);line-height:1.05;margin-bottom:14px}
.doc h2{font-size:27px;margin:40px 0 10px}
.doc h3{font-size:19px;margin:26px 0 8px}
.doc p,.doc li{max-width:72ch}
.doc ul,.doc ol{padding-left:22px}
.tbl-wrap{overflow-x:auto;background:var(--surface);border:1px solid var(--line);border-radius:8px;margin:12px 0}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:left;vertical-align:top;padding:9px 12px;border-bottom:1px solid var(--grid)}
thead th{font-size:12.5px;color:var(--ink-2);font-weight:600;border-bottom:1px solid var(--axis)}
tbody tr:last-child td{border-bottom:0}
td:first-child{white-space:nowrap;font-variant-numeric:tabular-nums;font-weight:600}
pre{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:14px 16px;overflow-x:auto;font-size:13px;line-height:1.5;white-space:pre-wrap}
code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
.copy{font:inherit;font-size:13px;margin:-4px 0 8px;padding:5px 12px;border-radius:6px;border:1px solid var(--line);background:var(--surface);color:var(--ink);cursor:pointer}
</style>'''
copy_js = '''<script>
document.querySelectorAll('.doc pre').forEach(function(pre){
  var b=document.createElement('button');b.type='button';b.className='copy';b.textContent='Copy this request';
  b.onclick=function(){var t=pre.innerText;var done=function(){b.textContent='Copied';setTimeout(function(){b.textContent='Copy this request'},1500)};
    if(navigator.clipboard){navigator.clipboard.writeText(t).then(done,function(){})}};
  pre.parentNode.insertBefore(b,pre);
});
</script>'''
body = body.replace("<h2>Records requests</h2>", '<h2 id="records-requests">Records requests</h2>')
FLOCK_TABS = [("flock", "/flock", "Start here"), ("flock-395", "/flock/proposal-395", "Proposal 395"), ("flock-options", "/flock/options", "Options"), ("flock-experts", "/flock/experts", "Experts"), ("flock-involved", "/flock/get-involved", "Get involved"),
              ("flock-prices", "/flock/prices", "Price list"), ("flock-record", "/flock/record", "Full record"), ("cancel", "/flock-cancellations", "Other cities")]
def flock_tabs(current):
    cur = ' aria-current="page"'
    return ('<style>.fl-tabs{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 18px}.fl-tabs a{font-size:14px;font-weight:600;padding:7px 13px;border:1px solid var(--axis);background:var(--surface);color:var(--ink);text-decoration:none}'
            '.fl-tabs a[aria-current="page"]{background:var(--accent);border-color:var(--accent);color:#fff}</style>'
            '<nav class="fl-tabs" aria-label="Flock pages">' + "".join(f'<a href="{h}"{cur if k == current else ""}>{t}</a>' for k, h, t in FLOCK_TABS) + "</nav>")
FLOCK_LINKS = {
    "__C__": "https://www.indy.gov/api/v1/indy_contract_document/928C3093-9448-4F2B-BDB8-932D30F641A9",
    "__P395__": "https://www.indy.gov/api/v1/indy_proposal_document?id=19751&amp;name=PROP26-395&amp;type=1&amp;content_type=application%2Fpdf",
    "__SEARCH__": "https://www.indy.gov/workflow/view-and-search-public-contracts",
    "__IT1__": "https://us-east-1-indy.graphassets.com/ActDBC5rvRWeCZlNNnLrDz/DnDhoGsSRrOmqEw3GpRP",
    "__IT2__": "https://us-east-1-indy.graphassets.com/ActDBC5rvRWeCZlNNnLrDz/YwSO0jFcRBf73RZsFyrv",
    "__MIRROR__": "https://mirrorindy.org/indianapolis-impd-license-plate-readers-gunshot-detection-technology-flock-sensors-contract/",
    "__HEARING__": "https://mirrorindy.org/impd-budget-hearing-dalys-jett-indianapolis-chief-tanya-terry-city-county-council/",
    "__WVXU__": "https://www.wvxu.org/2026-09-24/five-indianapolis-police-officers-charged-for-misusing-flock-cameras",
    "__YPOLICY__": "https://www.yahoo.com/news/us/articles/board-adjusts-impd-flock-policy-085936356.html",
    "__YMEET__": "https://www.yahoo.com/news/politics/articles/indy-councilors-seek-public-input-104640469.html",
    "__YCHIEF__": "https://www.yahoo.com/news/us/articles/impd-chief-says-more-flock-210518769.html",
    "__HART__": "https://www.michaelpaulhart.com/post/the-sunday-post-december-6-2026-301-cameras-and-a-new-ordinance-30-million-walks-away-and-whe",
    "__WTHR__": "https://www.wthr.com/article/news/local/indianapolis-city-county-councilor-proposes-new-restrictions-flock-license-plate-cameras/531-372a8167-a1ef-432e-979e-a04990421e87",
}
fd = json.loads((SRC / "flock-data" / "data.json").read_text())
def hbars(items):
    top = max(v for _, v, _, _ in items)
    return "".join(f'<div class="hb" role="row"><span role="cell">{label}</span><div role="cell" title="{label}: {shown}"><i style="width:{80 * v / top:.1f}%"></i><b>{shown}</b></div></div>' for label, v, shown, _ in items) \
        + '<p class="src">Sources: ' + "; ".join(src for *_, src in items) + ".</p>"
ceilings = [("2021 · Vigilant Solutions", 500, "$500,000", '<a href="https://us-east-1-indy.graphassets.com/ActDBC5rvRWeCZlNNnLrDz/6NQoubBQUm6f8ylz3zGC">2021 board packet</a>'),
            ("2022 · Flock", 1500, "$1,500,000", '<a href="https://us-east-1-indy.graphassets.com/ActDBC5rvRWeCZlNNnLrDz/bDxwClxHRf4ezbF7DGZg">2022 board packet</a>'),
            ("2024 · Flock", 6000, "$6,000,000", '<a href="__IT1__">2024 board packet</a>')]
retention = [("Older IMPD policy, Aug 2023 (per Councilor Brown)", 180, "up to 180", '180 days as reported by <a href="https://www.jesseforindy.com/emailarchives/08302026flock">Councilor Brown</a>'),
             ("City contract, 2025", 30, "30", '<a href="__C__#page=2">contract p. 2</a>'),
             ("Draft police order, Oct 2026", 30, "30", '<a href="__YPOLICY__">draft General Order 9.9</a>'),
             ("Flock's own advice, Aug 2026", 7, "7", "Flock's recommendation in the same report"),
             ("Eyes Off Indiana (advocacy group)", 7, "7", '<a href="https://eyesoffindiana.org/">its platform</a>')]
LOOKUP = ('<form class="fl-search" id="flSearch" autocomplete="off"><label for="flAddr">Your address</label><div><input id="flAddr" list="flSugg" placeholder="200 E Washington St">'
          '<datalist id="flSugg"></datalist><button type="submit">Find my district</button></div></form><p class="found" id="flFound" role="status"></p>'
          '<p class="src">Addresses are looked up with the City of Indianapolis address locator. This site does not store them.</p>')
LOCATE_JS = (SRC / "locate.js").read_text()  # shared address lookup, inlined where /*__LOCATE__*/ appears
lookup_js = LOCATE_JS + (SRC / "flock-lookup.js").read_text().replace("__DATA__", json.dumps(fd, separators=(",", ":")).replace("</", "<\\/"))
leaflet_css = '<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css" integrity="sha512-h9FcoyWjHcOcmEVkxOfTLnmZFWIH0iZhZT1H2TbOq55xssQGEJHEaIm+PgoUaZbRvQTNTluNOEfb1ZRy6D3BOw==" crossorigin="anonymous" referrerpolicy="no-referrer">'
leaflet_js = '<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js" integrity="sha512-puJW3E/qXDqYp9IfhAI54BJEaWIfloJ7JWs7OeD5i6ruC9JZL1gERT1wjtwXFlh7CjE7ZJ+/vcRZRkIYIb6p4g==" crossorigin="anonymous" referrerpolicy="no-referrer"></script>'
fl_css = flock_css + """<style>
.doc .lead{font-size:18px}.doc .src{font-size:13.5px;color:var(--ink-2)}
.doc td:first-child{white-space:normal}
.now,.card,.tiles li,.cal li,.era{background:var(--surface);border:1px solid var(--line)}
.now{border-left:6px solid var(--accent);padding:2px 18px 6px;margin:18px 0}.doc .now h2{margin:12px 0 6px;font-size:21px}
.doc ul.tiles{list-style:none;padding:0;display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:18px 0}
.tiles li{padding:12px 14px;margin:0;font-size:14px}.tiles b{display:block;font-family:var(--ps-title,Georgia,serif);font-size:32px;line-height:1.15}.tiles span{display:block}.tiles a{font-size:12.5px}
.two{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;margin:14px 0}.card{padding:2px 16px 6px}.doc .card h3{margin:12px 0 6px}
.fl-search label{display:block;font-weight:600;font-size:14px;margin-bottom:4px}.fl-search div{display:flex;flex-wrap:wrap;gap:8px}
.fl-search input{flex:1 1 220px;font:inherit;font-size:16px;padding:8px 10px;border:1px solid var(--axis);background:#fff;color:var(--ink)}
.fl-search button{font:inherit;font-weight:600;font-size:14px;padding:8px 14px;border:1px solid var(--accent);background:var(--accent);color:#fff;cursor:pointer}
.found:empty{display:none}.found{background:var(--accent-soft);border:1px solid var(--accent);padding:10px 14px}.found.bad{background:var(--surface);border-color:var(--line)}
.fl-map{height:520px;border:1px solid var(--line);background:var(--surface);z-index:0;margin:10px 0}
table.bars td{padding:3px 12px;vertical-align:middle}table.bars td:first-child{width:42%;font-weight:400}table.bars tr{cursor:pointer}table.bars tr.on,table.bars tr:hover{background:var(--accent-soft)}
table.bars button{font:inherit;font-weight:600;background:none;border:0;padding:0;color:var(--ink);cursor:pointer;text-decoration:underline}
table.bars div,.hb div{display:flex;align-items:center;gap:8px}table.bars i,.hb i{display:block;height:12px;background:var(--accent);border-radius:0 4px 4px 0 !important}
table.bars i{max-width:calc(100% - 34px)}table.bars b,.hb b{font-size:13px;font-variant-numeric:tabular-nums;white-space:nowrap}
.hbars{background:var(--surface);border:1px solid var(--line);padding:10px 14px}.hb{display:grid;grid-template-columns:minmax(150px,34%) 1fr;gap:10px;align-items:center;font-size:14px;padding:5px 0}.doc .hbars p{margin:8px 0 2px;max-width:none}
.era{padding:2px 16px 4px;margin:0 0 0 14px;border-left:6px solid var(--accent)}.era+.era{margin-top:10px}.doc .era h3{margin:12px 0 4px}.era h3 span{font-family:var(--ps-mono,monospace);font-size:14px;margin-right:10px;color:var(--accent)}
.doc ol.steps{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(118px,1fr));gap:6px}
.steps li{margin:0;background:var(--surface);border:1px solid var(--line);border-top:6px solid var(--grid);padding:8px 10px;font-size:13px}.steps li.on{border-top-color:var(--accent);background:var(--accent-soft)}.steps b{display:block;font-size:14.5px}
.doc ul.nots{list-style:none;padding:0;display:flex;flex-wrap:wrap;gap:8px}.nots li{margin:0;background:var(--surface);border:1px dashed var(--axis);padding:8px 12px;font-weight:600;font-size:14px}.nots li::before{content:"✕ ";color:var(--down)}
.doc ul.cal{list-style:none;padding:0}.cal li{display:flex;gap:16px;padding:4px 16px 4px 0;margin:0 0 10px;max-width:none}.cal .date{background:var(--ink);color:#fdf7e2;text-align:center;padding:12px 16px;align-self:flex-start;margin:-4px 0}.cal .date span{display:block;font-size:13px}.cal .date b{font-size:30px;font-family:var(--ps-title,Georgia,serif)}.doc .cal h3{margin:8px 0 2px}.cal p{margin:4px 0}
.doc .note{border-left:3px solid var(--accent);padding:2px 0 2px 12px}
table.price td:first-child{width:100%}table.price td div{font-weight:400;font-size:13.5px;color:var(--ink-2)}.doc table.price .n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
@media (max-width:700px){.doc ul.tiles{grid-template-columns:repeat(2,1fr)}.two{grid-template-columns:1fr}.fl-map{height:380px}.hb{grid-template-columns:1fr;gap:2px}table.bars td:first-child span{display:block;font-size:12.5px}}
</style>"""
prices = json.loads((SRC / "flock-data" / "prices.json").read_text())["groups"]
assert sorted(i[0] for g in prices for i in g["items"]) == list(range(1, 26))  # every line of the contract's list
price = {i[0]: i for g in prices for i in g["items"]}
def price_tables():
    out = []
    for g in prices:
        link = f' <a href="{g["url"]}">{g["link"]} ↗</a>' if g["url"] else ""
        rows_ = "".join(f'<tr><td>{n}<div>{d}{". " if d and d[-1] != "." else " " if d else ""}Line {line}.</div></td><td class="n">${v:,}</td></tr>' for line, n, d, v in g["items"])
        out.append(f'<h3>{g["name"]}</h3><p class="src">{g["note"]}{link}</p><div class="tbl-wrap"><table class="price"><thead><tr><th>Item</th><th class="n">List price</th></tr></thead><tbody>{rows_}</tbody></table></div>')
    return "".join(out)
def compare():
    picks = [(24, "Fixed-wing drone"), (25, "Rotorcraft drone"), (22, "FlockOS Elite software"), (12, "Gunshot detection, 1 sq. mile"), (5, "Long-range plate reader"), (1, "Fixed plate reader")]
    return "".join(f'<div class="hb" role="row"><span role="cell">{label}</span><div role="cell" title="{label}: ${price[i][3]:,}"><i style="width:{max(80 * price[i][3] / 466000, .6):.1f}%"></i><b>${price[i][3]:,}</b></div></div>' for i, label in picks)
contract_quotes = json.loads((SRC / "flock-data" / "contract-quotes.json").read_text(encoding="utf-8"))
def quote_popups(body):
    """Contract page links open a pop-up with that page's wording; Proposal 395 cards bring their own templates."""
    url = FLOCK_LINKS["__C__"]
    body = re.sub(r'<a href="%s#page=(\d+)"' % re.escape(url), lambda m: f'<a href="{url}#page={m[1]}" data-q="c{m[1]}"', body)
    for n in sorted(set(re.findall(r'data-q="c(\d+)"', body)), key=int):
        title, quotes = contract_quotes[n]  # a newly cited page needs its wording added to contract-quotes.json
        body += (f'<template id="q-c{n}"><h3>{title}</h3>' + "".join(f"<blockquote>“{html.escape(t, quote=False)}”</blockquote>" for t in quotes)
                 + f'<p class="src">The contract calls Flock “Contractor.” <a href="{url}#page={n}" target="_blank" rel="noopener">Open page {n} of the contract ↗</a></p></template>')
    return body + (SRC / "flock-quotes.html").read_text() if "data-q=" in body else body
def flock_page(path, key, title, desc, win, body, extra_head="", scripts=""):
    for k, v in {"__LOOKUP__": LOOKUP, "__CEILINGS__": hbars(ceilings), "__RETENTION__": hbars(retention), "__TOTAL__": f"{fd['total']:,}", "__FLOCK__": f"{fd['flock']:,}",
                 "__ASOF__": "December 7, 2026", "__PRICES__": price_tables(), "__COMPARE__": compare(), **FLOCK_LINKS}.items():
        body = body.replace(k, v)
    assert not re.search(r"__[A-Z0-9]+__", body), path
    body = quote_popups(body)
    body = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', body)
    pg = (head(title, desc) + extra_head + fl_css + "</head>\n<body>\n" + bar(key) + notice(path, FLOCK_UPDATED) + '<main class="doc">' + flock_tabs(key) + body + "</main>" + foot(FLOCK_UPDATED) + scripts + "\n</body>\n</html>\n")
    out = ROOT / path.strip("/"); out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(theme(pg, '<main class="doc"', win))
flock_page("/flock", "flock", "Flock Cameras in Indianapolis", "A local guide to Flock license plate readers: mapped cameras by council district, how the city got here, what could change and how to take part.",
           "Flock in Indianapolis", (SRC / "flock-home.html").read_text(), leaflet_css, leaflet_js + "<script>" + lookup_js + "</script>")
flock_page("/flock/proposal-395", "flock-395", "Proposal 395: Indianapolis Plate Reader Ordinance", "What City-County Council Proposal 395 would require for license plate readers, what it leaves out and where it stands.",
           "Proposal 395", (SRC / "flock-395.html").read_text(), scripts="<script>" + lookup_js + "</script>")
flock_page("/flock/options", "flock-options", "Options for Indianapolis License Plate Reader Rules", "Safeguards that could be written into ordinance, police policy or state law, with what exists today and the questions each raises.",
           "Options", (SRC / "flock-options.html").read_text())
flock_page("/flock/experts", "flock-experts", "What Security and Privacy Experts Recommend on License Plate Readers", "Recommendations from the ACLU, EFF and security researchers Benn Jordan and Jon Gaines, with Flock's response.",
           "Experts", (SRC / "flock-experts.html").read_text())
flock_page("/flock/get-involved", "flock-involved", "Get Involved: Flock Cameras in Indianapolis", "Meetings, contacts, state legislators and records requests for residents who want a say on license plate readers.",
           "Get Involved", (SRC / "flock-involved.html").read_text(), scripts="<script>" + lookup_js + "</script>")
flock_page("/flock/prices", "flock-prices", "Flock Price List in the Indianapolis Contract", "The 25 items and prices in the city's Flock contract, from plate readers to gunshot sensors and drones, with links to Flock's product pages.",
           "Price List", (SRC / "flock-prices.html").read_text())
flock_page("/flock/record", "flock-record", "Indianapolis Flock and License Plate Reader Timeline", "Dated record of IMPD's license plate reader contracts from 2020 to 2026, with sources, open questions and template public records requests.",
           "Full Record", body, scripts=copy_js)

# ---------- Road funding (/road-funding) ----------
# Data: _src/road-funding-data/data.json (from its build.py, which ties the formulas and totals to the state records).
RF_UPDATED = "December 7, 2026"
rf = json.loads((SRC / "road-funding-data" / "data.json").read_text())
f, usd = rf["formula"], lambda v: f"${v:,.0f}"
def rows(lines):
    return "".join("<tr>" + f"<td>{l[0]}</td>" + "".join(f'<td class="n">{c}</td>' for c in l[1:]) + "</tr>" for l in lines)
def share(a, pool):
    return f"{100 * a / pool:.2f}%"
indy_mvh, indy_lrs = f["indyMvh"] / f["mvhPool"], f["indyLrs"] / f["lrsPool"]
bg_mvh, bg_lrs = f["bgMvh"] / f["mvhPool"], f["bgLrs"] / f["lrsPool"]
mvh_local, lrs_local = 37 * 0.75 * 0.38, 37 * 0.25 * 0.37   # cents of the 37-cent gallon that reach local governments
gallon = [("State Highway Fund", f"{37 - mvh_local - lrs_local:.1f}¢"), ("All counties, cities and towns", f"{mvh_local + lrs_local:.1f}¢"),
          ("of which Indianapolis and Marion County government", f"{mvh_local * indy_mvh + lrs_local * indy_lrs:.1f}¢"),
          ("of which Beech Grove", f"{mvh_local * bg_mvh + lrs_local * bg_lrs:.2f}¢")]
m = rf["state"]["mvh"]
mvh_rows = [(n, usd(m[k]), f"{100 * m[k] / m['total']:.2f}%") for n, k in (("INDOT", "indot"), ("Counties", "counties"), ("Cities and towns", "cities"), ("Total", "total"))]
factors = [("Marion County: miles of county road / all counties", f"{f['marion']['miles']:,.0f} of {f['marion']['milesState']:,.0f}"),
           ("Marion County: registered vehicles / all counties", f"{f['marion']['vehicles']:,} of {f['marion']['vehiclesState']:,}"),
           ("Marion County: passenger cars / statewide (sets its LRS total)", f"{f['marion']['cars']:,} of {f['marion']['carsState']:,}"),
           ("Indianapolis: population for the MVH city share / all cities and towns", f"{f['indy']['mvhPop']:,} of {f['bg']['cityPopState']:,}"),
           ("Indianapolis: population and road miles in the LRS split", f"{f['indy']['lrsPop']:,}; {f['indy']['miles']:,.0f} miles"),
           ("Marion County unit: population and road miles in the LRS split", f"{f['countyUnit']['pop']:,}; {f['countyUnit']['miles']:,.0f} miles"),
           ("Beech Grove: population and street miles", f"{f['bg']['pop']:,}; {f['bg']['miles']:.1f} miles")]
shares = [("Indianapolis (county and city payments together)", share(f["indyMvh"], f["mvhPool"]), share(f["indyLrs"], f["lrsPool"])),
          ("Beech Grove", share(f["bgMvh"], f["mvhPool"]), share(f["bgLrs"], f["lrsPool"]))]
iy, by = rf["indy"], rf["beech"]
def line(label, data, fn, bold=False):
    cells = [label] + [usd(fn(r)) for r in data]
    return [f"<b>{c}</b>" for c in cells] if bold else cells
indy_rows = [line("Motor Vehicle Highway", iy, lambda r: r["mvhOpen"] + r["mvhRestricted"]),
             line("&nbsp;&nbsp;of which held for construction and preservation", iy, lambda r: r["mvhRestricted"]),
             line("Local Road and Street", iy, lambda r: r["lrs"]),
             line("County wheel tax and surtax", iy, lambda r: r["wheel"]),
             line("Total of these", iy, lambda r: r["mvhOpen"] + r["mvhRestricted"] + r["lrs"] + r["wheel"], True)]
beech_rows = [line('MVH fund: "Motor Vehicle Highway Distribution"', by, lambda r: r["mvhState"]),
              line('MVH fund: "MVH/Wheel Tax"', by, lambda r: r["mvhWheel"]),
              line("MVH restricted subfund", by, lambda r: r["mvhRestricted"]),
              line("MVH, all three", by, lambda r: r["mvhState"] + r["mvhWheel"] + r["mvhRestricted"], True),
              line("Local Road and Street", by, lambda r: r["lrs"]),
              line("Local Road and Bridge Matching Grant fund", by, lambda r: r["grant"])]
lane = rf["lane"]
lane_rows = [(n, f"{lane[k]['miles']:,.0f}", usd(lane[k]["amount"]) if lane[k]["eligible"] else "not eligible")
             for n, k in (("Marion County (consolidated government)", "marion"), ("Lawrence", "lawrence"), ("Beech Grove", "bg"))]
last = iy[-1]
indy_cents = mvh_local * indy_mvh + lrs_local * indy_lrs
fill_cents = [round(v, 4) for v in (37 - mvh_local - lrs_local, mvh_local + lrs_local - indy_cents, indy_cents)]  # state, other local, Indianapolis
match = '<div class="match" role="img" aria-label="Each year the state sends 50 million dollars. The city must match with 50 million in 2027, 70 in 2028, 80 in 2029, 90 in 2030 and 100 from 2031.">' + "".join(
    f'<div class="yr"><div class="bars">' + "".join(f'<div class="bar {c}" style="height:{v * 1.6:.0f}px" title="{who}: ${v} million"><span>${v}</span></div>'
        for c, v, who in (("c-state", 50, "State sends"), ("c-indy", city, "City must match"))) + f"</div><div>{year}</div></div>"
    for year, city in (("2027", 50), ("2028", 70), ("2029", 80), ("2030", 90), ("2031+", 100))) + "</div>"
body = (SRC / "road-funding.html").read_text()
for k, v in {
    "__HB__": "https://iga.in.gov/publications/handbook/Handbook2026_12.1.pdf",
    "__INDY_STATE25__": f"${(last['mvhOpen'] + last['mvhRestricted'] + last['lrs']) / 1e6:.1f} million",
    "__INDY_WHEEL25__": f"${last['wheel'] / 1e6:.1f} million",
    "__CENTS__": json.dumps(fill_cents), "__MATCH__": match,
    "__GALLON__": rows(gallon), "__MVH__": rows(mvh_rows), "__FLOWPAGE__": str(rf["state"]["flowPage"]), "__MVHPAGE__": str(m["page"]),
    "__FACTORS__": rows(factors), "__SHARES__": rows(shares), "__POP_MVH__": f"{f['indy']['mvhPop']:,}",
    "__POP_LRS__": f"{f['indy']['lrsPop']:,}", "__POP_CENSUS__": f"{f['indy']['censusPop']:,}",
    "__YEARS__": "".join(f'<th class="n">{r["year"]}</th>' for r in iy), "__INDY__": rows(indy_rows), "__BEECH__": rows(beech_rows),
    "__LM_TOTAL__": f"${lane['total'] / 1e6:.1f} million", "__LM_UNITS__": str(lane["units"]), "__LANE__": rows(lane_rows),
}.items():
    body = body.replace(k, v)
assert "__" not in body
body = re.sub(r'<a href="(https?://[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', body)
rf_css = flock_css + """<style>
.doc td:first-child{white-space:normal;font-weight:500}
.doc .n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.doc .src{font-size:13.5px;color:var(--ink-2)}
.doc .note{border-left:3px solid var(--accent);padding:2px 0 2px 12px}
.doc .tabs{display:flex;flex-wrap:wrap;gap:4px;margin:28px 0 0;border-bottom:2px solid var(--ink);scroll-margin-top:8px}
.doc .tabs a{padding:8px 12px;border:1px solid var(--ink);border-bottom:0;border-radius:6px 6px 0 0;background:var(--surface);color:var(--ink);text-decoration:none;font-weight:600;font-size:14px}
.doc .tabs a[aria-current]{background:var(--ink);color:#fff}
@media screen{.panel.off{display:none}}
@media print{.doc .tabs{display:none}}
.c-state{background:#257de0}.c-local{background:#f47230}.c-indy{background:#00b894}
.fill{border:1px solid var(--axis);background:var(--surface);border-radius:8px;padding:14px 16px;margin:14px 0}
.fill label{display:block}.fill input{width:100%;margin:8px 0}.fill .big{margin:4px 0 10px;font-size:18px}
.stack{display:flex;gap:2px;height:34px}.stack i{flex-basis:0;min-width:3px;border-radius:3px}
.doc ul.key{list-style:none;padding:0;margin:10px 0;display:flex;flex-wrap:wrap;gap:4px 18px;font-size:14px}
.doc ul.key li{margin:0}.key i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}
#flow{margin:14px 0;min-height:380px}#flow svg{display:block;overflow:visible}
.flab{font-size:12.5px;fill:var(--ink);paint-order:stroke;stroke:#fff;stroke-width:3px;stroke-linejoin:round}.flab .v{font-weight:700;font-size:14px}
.match{display:flex;gap:10px;align-items:flex-end;margin:22px 0 0}
.match .yr{flex:1;text-align:center;font-size:14px}
.match .bars{display:flex;gap:2px;align-items:flex-end;justify-content:center;border-bottom:1px solid var(--axis);margin-bottom:4px}
.match .bar{position:relative;width:min(34px,48%);border-radius:4px 4px 0 0}
.match .bar span{position:absolute;bottom:100%;left:50%;transform:translateX(-50%);font-size:12px;white-space:nowrap}
</style>"""
page = (head("How Road Funding Works in Indiana", "Where Indiana road money comes from, how state law splits it, and what Indianapolis and Beech Grove receive.")
        + rf_css + "</head>\n<body>\n" + bar("road-funding") + notice("/road-funding", RF_UPDATED) + '<main class="doc">' + body + "</main>" + foot(RF_UPDATED) + "\n</body>\n</html>\n")
(ROOT / "road-funding").mkdir(exist_ok=True)
(ROOT / "road-funding" / "index.html").write_text(theme(page, '<main class="doc"', "Road Funding"))
(ROOT / "road-funding" / "data.json").write_text((SRC / "road-funding-data" / "data.json").read_text())

# ---------- Police accountability (/police) ----------
# Data: _src/police-data/data.json (fetch.py downloads the city's IMPD tables, build.py there counts them).
PD_UPDATED = "December 22, 2026"
pd = json.loads((SRC / "police-data" / "data.json").read_text())
_pf, _pk, _ps, _pdis, _pa = (pd[k] for k in ("force", "complaints", "shootings", "discipline", "awards"))
_n = lambda v: f"{v:,}"
ois = json.loads((SRC / "police-data" / "ois.json").read_text())   # ois.py: yearly shooting files and the feed's flag
assert ois["years"] == pd["years"]
_pct = lambda a, b: f"{100 * a / b:.0f}%"
_day = lambda d: f"{('January February March April May June July August September October November December'.split())[int(d[5:7]) - 1]} {int(d[8:])}, {d[:4]}"
def _table(head_cells, body_rows):
    th = "".join(f'<th{" class=n" if i else ""}>{h}</th>' for i, h in enumerate(head_cells))
    return f'<div class="tbl-wrap"><table><thead><tr>{th}</tr></thead><tbody>{rows(body_rows)}</tbody></table></div>'
def _bars(pairs, cls=""):
    top = max(v for _, v in pairs) or 1
    return f'<ul class="hbars {cls}">' + "".join(f'<li><span class="l">{l}</span><span class="t"><i style="width:{100 * v / top:.1f}%"></i></span><b>{v:,}</b></li>' for l, v in pairs) + "</ul>"
def _years(values, through):
    return [(f"{y}" if y < 2026 else f"2026, to {_day(through).split(',')[0]}", v) for y, v in zip(pd["years"], values)]
def _months(m):
    w, h, top = 720, 190, max(v for _, v in m)
    step = (w - 8) / len(m)
    bars_ = "".join(f'<rect x="{4 + i * step:.2f}" y="{h - 22 - v / top * (h - 44):.1f}" width="{step - 1:.2f}" height="{v / top * (h - 44):.1f}"><title>{k}: {v:,} cases</title></rect>' for i, (k, v) in enumerate(m))
    ticks = "".join(f'<text x="{4 + i * step:.1f}" y="{h - 6}">{k[:4]}</text>' for i, (k, _) in enumerate(m) if k.endswith("-01"))
    peak = max(range(len(m)), key=lambda i: m[i][1])
    return (f'<svg class="months" viewBox="0 0 {w} {h}" role="img" aria-label="Use of force cases by month since 2019.">{bars_}{ticks}'
            f'<text x="{4 + peak * step:.1f}" y="14" text-anchor="middle">Highest month: {top:,}</text></svg>')
_rec = _pf["recent"]
_county = dict(pd["county"]["race"])
_rc = dict(_rec["race"])
_race_rows = [(label, _n(_rc.get(a, 0)), _pct(_rc.get(a, 0), _rec["people"]), f"{100 * _county[b]:.0f}%" if b else "—")
              for label, a, b in (("Black", "Black", "Black"), ("White", "White", "White"), ("Hispanic", "Hispanic", "Hispanic or Latino (any race)"),
                                  ("Asian", "Asian", "Asian"), ("Bi-racial / two or more", "Bi-racial", "Two or more races"), ("Other", "Other", "Other"), ("Not recorded", "Not recorded", None))]
_find = _pk["findings"]
_fill = {
    "FORCE_RECENT": _n(_rec["people"]), "INJ": _n(_rec["injured"]), "INJ_PCT": _pct(_rec["injured"], _rec["people"]),
    "BLACK_PCT": _pct(_rc["Black"], _rec["people"]), "BLACK_COUNTY": f"{100 * _county['Black']:.0f}%",
    "SHOOT_FILES": _n(sum(ois["files"])), "SHOOT_TOTAL": _n(_ps["total"]), "COMP_TOTAL": _n(_pk["total"]), "DISC_TOTAL": _n(_pdis["total"]), "DISC_CHARGES": _n(_pdis["charges"]),
    # totals count every record; the yearly series start at pd["years"][0]
    "OIS_THROUGH": _day(ois["latest"]), "OIS_FETCHED": _day(ois["fetched"]), "COMP_OLD": _n(_pk["total"] - sum(_pk["complaints"])), "DISC_OLD": _n(_pdis["total"] - sum(_pdis["cases"])),
    "FORCE_THROUGH": _day(_pf["through"]),"COMP_THROUGH": _day(_pk["through"]), "SHOOT_THROUGH": _day(_ps["through"]),
    "FETCHED": _day(pd["fetched"]), "ACS": pd["county"]["acs"].replace("-", "–"),
    "MONTHS": _months(pd["feed"]["months"]),
    "FORCE_YEARS": _table(("Year", "Use of force cases (newer feed)", "Reports marked sof (newer feed)", "Incidents in the older table"),
                          [(f"{y}" if y < 2026 else "2026, partial", _n(u), _n(s) if s else "—", _n(t)) for y, u, s, t in zip(*(pd["feed"][k] for k in ("years", "uof", "sof", "table")))]),
    "TYPES": _bars(_rec["types"]), "REASONS": _bars(_rec["reasons"]),
    "RACE": _table(("Race or ethnicity", "People", "Share of force records", "Share of county residents"), _race_rows),
    "SHOOT_YEARS": _table(("Year", "City's yearly files", "Newer feed", "Older table"), [(f"{y}" if y < 2026 else "2026, partial", _n(a), "—" if b is None else _n(b), _n(c)) for y, a, b, c in zip(ois["years"], ois["files"], ois["feed"], _ps["incidents"])]),
    "SHOOT_DISP": _table(("Disposition in the city's table", "Incidents"), [(k, _n(v)) for k, v in _ps["dispositions"]]),
    "COMP_YEARS": _bars(_years(_pk["complaints"], _pk["through"]), "yr"),
    "FINDINGS": _table(("Finding", *_find), [(f_, *(f"{_n(_find[p][i][1])} ({_pct(_find[p][i][1], sum(v for _, v in _find[p]))})" for p in _find)) for i, (f_, _) in enumerate(next(iter(_find.values())))]),
    "CLASSES": _table(("Kind of allegation", "Allegations", "Sustained"), [(k, _n(a), f"{_n(b)} ({_pct(b, a)})") for k, a, b in _pk["classes"]]),
    "ACTIONS": _table(("Most serious action in the case", "Cases"), [(k, _n(v)) for k, v in _pdis["actions"]]),
    "DISC_ALLEG": _table(("Charge, as written", "Charges"), [(k, _n(v)) for k, v in _pdis["allegations"]]),
    "DISC_YEARS": _table(("Year in file number", "Discipline cases", "Award entries"), [(f"{y}" if y < 2026 else "2026, partial", _n(a), _n(b) if b else "—") for y, a, b in zip(pd["years"], _pdis["cases"], _pa["byYear"])]),
}
pd_body = re.sub(r"__([A-Z_]+?)__", lambda m: _fill[m.group(1)], (SRC / "police.html").read_text())
pd_css = rf_css + """<style>
.doc ul.hbars{list-style:none;padding:0;margin:14px 0}
.hbars li{display:grid;grid-template-columns:minmax(0,15em) 1fr 4.5em;gap:10px;align-items:center;margin:3px 0;font-size:14px}
.hbars.yr li{grid-template-columns:9.5em 1fr 4.5em}
.hbars .t i{display:block;height:14px;min-width:2px;background:#257de0;border-radius:0 4px 4px 0}
.hbars b{text-align:right;font-variant-numeric:tabular-nums}
.months{display:block;width:100%;height:auto;margin:14px 0}.months rect{fill:#257de0}.months text{font-size:12px;fill:var(--ink)}
@media (max-width:560px){.hbars li,.hbars.yr li{grid-template-columns:1fr 3.5em;gap:2px 8px}.hbars .l{grid-column:1/-1}}
</style>"""
pd_page = (head("Indianapolis Police Accountability Records", "IMPD use of force, police shootings, citizen complaints and discipline, counted from the city's open data tables, with the gaps in the records stated.")
           + pd_css + "</head>\n<body>\n" + bar("police-records") + notice("/police/records", "December 8, 2026") + '<main class="doc">' + pd_body + "</main>" + foot("December 8, 2026") + "\n</body>\n</html>\n")
(ROOT / "police" / "records").mkdir(parents=True, exist_ok=True)
(ROOT / "police" / "records" / "index.html").write_text(theme(pd_page, '<main class="doc"', "Police Accountability"))
(ROOT / "police" / "data.json").write_text((SRC / "police-data" / "data.json").read_text())

# ---------- Police funding (/police/funding) ----------
# Data: _src/police-data/funding.json (funding.py there, from the budget, annual report and contract data).
fd = json.loads((SRC / "police-data" / "funding.json").read_text())
_m = lambda v: f"${v / 1e6:,.1f} million" if v < 1e9 else f"${v / 1e9:,.2f} billion"
_x27 = fd["b2027"] - fd["pension2027"]
_c = fd["contracts"]
FUND_UPDATED = "December 22, 2026"
_ff = {
    "B27": _m(fd["b2027"]), "SHARE": f"{100 * fd['b2027'] / fd['city2027']:.0f}%", "CITY27": _m(fd["city2027"]), "B17": _m(fd["b2017"]), "B27X": _m(_x27),
    "GROWTH": f"{100 * (_x27 / fd['b2017'] - 1):.0f}%",
    "FTE_NOW": _n(fd["fte"]["police"][-1]), "FTE_NOW_Y": str(fd["fte"]["years"][-1]), "FTE_THEN": _n(fd["fte"]["police"][0]), "FTE_THEN_Y": str(fd["fte"]["years"][0]),
    "FUNDED": _n(fd["positions"]["funded"]), "FILLED": _n(fd["positions"]["filled"]),
    "URL27": fd["book2027"]["url"], "PG27": str(fd["book2027"]["page"]), "URL17": fd["book2017"]["url"], "ACFR": fd["fte"]["source"],
    "COMPARE": _table(("Year", "Budget", "Spent", "Spent minus budget", "Old pensions counted?", "Record"),
                      [(f'{c["year"]} ({c["kind"]})', _m(c["budget"]), _m(c["actual"]), ("+" if c["actual"] > c["budget"] else "−") + _m(abs(c["actual"] - c["budget"])),
                        "Unclear" if c["year"] == 2023 else ("Yes" if c["pensions"] else "No"), f'<a href="{c["src"]["url"]}#page={c["src"]["page"]}">{c["src"]["book"][:4]} {c["src"]["book"][5:]} book</a>') for c in fd["compare"]]),
    "SPEND": _table(("Kind of spending", "2026 adopted", "2027"), [(k, _m(a), _m(b)) for k, a, b in fd["spend"]]),
    "FUNDS": _table(("Fund", "2027"), [(k, _m(v)) for k, v in fd["funds"]]),
    "FTE": _bars([(str(y), v) for y, v in zip(fd["fte"]["years"], fd["fte"]["police"])], "yr"),
    "CT_N": _n(_c["n"]), "CT_V": _m(_c["value"]), "CT_GREW": _n(_c["grew"]), "CT_GROWTH": _m(_c["growth"]), "CT_UNK": _n(_c["unk"]), "CT_DATE": _day(_c["fetched"]),
    "VENDORS": _table(("Largest IMPD vendors since 2007", "Contract value"), [(k, _m(v)) for k, v in _c["top"]]),
}
fd_body = re.sub(r"__([A-Z0-9_]+?)__", lambda m: _ff[m.group(1)], (SRC / "police-funding.html").read_text())
fd_page = (head("What Indianapolis Police Cost", "IMPD's budget and actual spending, staffing and largest contracts, from the city's budget books, audited report and contract search.")
           + pd_css + "</head>\n<body>\n" + bar("police-funding") + notice("/police/funding", FUND_UPDATED) + '<main class="doc">' + fd_body + "</main>" + foot(FUND_UPDATED) + "\n</body>\n</html>\n")
(ROOT / "police" / "funding").mkdir(exist_ok=True)
(ROOT / "police" / "funding" / "index.html").write_text(theme(fd_page, '<main class="doc"', "Police Funding"))
(ROOT / "police" / "funding.json").write_text((SRC / "police-data" / "funding.json").read_text())

def _hb(items, top=None, fmt=_n):
    top = top or max(v for _, v in items)
    return '<ul class="mini">' + "".join(f'<li><span>{l}</span><b>{fmt(v)}</b><i style="width:{100 * v / top:.1f}%"></i></li>' for l, v in items) + "</ul>"

# ---------- Police response times (/police/response-times) ----------
# Data: _src/police-data/response.json (fetch_calls.py downloads the calls, response.py counts them).
rt = json.loads((SRC / "police-data" / "response.json").read_text())
_q, _u, _a = rt["quality"], rt["urgent"], rt["all"]
_timed = _q["kept"] - _q["noArrival"] - _q["notPositive"] - _q["overDay"]
assert rt["total"] - sum(v for _, v in rt["left"]) == _q["kept"] == _a["calls"] and _timed == _a["timed"], "response times: counts don't add up"
for k in ("urgent", "all"):
    assert sum(x[k]["calls"] for x in rt["districts"]) + rt["unplaced"][k] == rt[k]["calls"], "response times: districts don't add up"
assert sum(t["calls"] for t in rt["types"]) == _u["calls"] and len(rt["districts"]) == 25
_min = lambda v: f"{v:.1f}"
_MIN_TIMED = 100   # fewer timed calls than this and a district gets no time
_ok = [x for x in rt["districts"] if x["urgent"]["timed"] >= _MIN_TIMED]
assert [x["n"] for x in rt["districts"] if x not in _ok] == [10], "response times: update the District 10 note"
_dname = lambda x: f"{x['n']}" + (f", not counting calls {' and '.join(x['cities'])} police handle" if x["cities"] else "")
_lo, _hi = min(_ok, key=lambda x: x["urgent"]["median"]), max(_ok, key=lambda x: x["urgent"]["median"])
def _drow(x):
    u, a = x["urgent"], x["all"]
    t = lambda s, k: _min(s[k]) if s["timed"] >= _MIN_TIMED else "—"
    return (f'{x["n"]}{" *" if x["cities"] else ""}', t(u, "median"), t(u, "p90"), _n(u["calls"]), _pct(u["calls"] - u["timed"], u["calls"]),
            t(a, "median"), t(a, "p90"), _n(a["calls"]))
_rf = {
    "YEAR": str(rt["year"]), "NEXT": str(rt["year"] + 1), "FETCHED": _day(rt["fetched"]), "TOTAL": _n(rt["total"]),
    "LAYER": "https://gis.indy.gov/server/rest/services/IMPD/IMPD_Public_Data/MapServer/0",
    "U_MED": _min(_u["median"]), "U_P90": _min(_u["p90"]), "A_MED": _min(_a["median"]), "A_P90": _min(_a["p90"]),
    "U_NOARR": _pct(_u["calls"] - _u["timed"], _u["calls"]), "A_NOARR": _pct(_a["calls"] - _a["timed"], _a["calls"]),
    "LO_MED": _min(_lo["urgent"]["median"]), "LO_D": _dname(_lo), "HI_MED": _min(_hi["urgent"]["median"]), "HI_D": _dname(_hi),
    "D10": _n(rt["districts"][9]["urgent"]["calls"]),
    "N_MED": _min(rt["narrow"]["median"]), "N_P90": _min(rt["narrow"]["p90"]),
    "DISTRICTS": _table(("District", "Urgent: half within", "Urgent: slowest 10% over", "Urgent calls", "Urgent with no time",
                         "All calls: half within", "All calls: slowest 10% over", "All calls"),
                        [_drow(x) for x in rt["districts"]] + [("All IMPD", _min(_u["median"]), _min(_u["p90"]), _n(_u["calls"]),
                         _pct(_u["calls"] - _u["timed"], _u["calls"]), _min(_a["median"]), _min(_a["p90"]), _n(_a["calls"]))]),
    "UNPLACED": _n(rt["unplaced"]["all"]), "UNPLACED_PCT": _pct(rt["unplaced"]["all"], _a["calls"]),
    "MISMATCH": _pct(*rt["districtFieldMismatch"]),
    "TYPES": _table(("Kind of urgent call (type codes)", "Calls", "Half within", "Slowest 10% over"),
                    [(f'{t["group"]}<br><small>{html.escape("; ".join(t["codes"]))}</small>', _n(t["calls"]), _min(t["median"]), _min(t["p90"])) for t in rt["types"]]),
    "STAGES": _table(("Part of the wait", "Urgent: half within", "Urgent: slowest 10% over", "All calls: half within", "All calls: slowest 10% over"),
                     [(label, *(_min(rt["stages"][g][k][m]) for g in ("urgent", "all") for m in ("median", "p90")))
                      for label, k in (("Logged to officer sent", "wait"), ("Officer sent to arrival", "travel"))]),
    "LEFT": _table(("Left out", "Entries"), [(k, _n(v)) for k, v in rt["left"]]),
    "OFFICER_ZERO": _pct(*rt["officerZero"]), "KEPT": _n(_q["kept"]), "NOARR_N": _n(_q["noArrival"]),
    "BAD_N": _n(_q["notPositive"] + _q["overDay"]), "TIMED": _n(_timed), "UNDER_MIN": _n(_q["underMinute"]),
}
# the same figures for each full year
_ys = rt["years"]
_first = _ys[0]
assert [y["year"] for y in _ys] == list(range(_first["year"], rt["year"] + 1)) and _ys[-1]["urgent"] == _u
assert len({y["urgent"]["median"] for y in _ys[-3:]}) == 1 and _ys[1]["urgent"]["median"] > _first["urgent"]["median"], "response times: reword the year-by-year summary"
_noarr = lambda s: _pct(s["calls"] - s["timed"], s["calls"])
_ydist = [(n, [y["districts"][str(n)] for y in _ys]) for n in range(1, 26)]
_cmp = [(v[0]["median"], v[-1]["median"]) for _, v in _ydist if v[0]["timed"] >= _MIN_TIMED and v[-1]["timed"] >= _MIN_TIMED]
_rf.update({
    "Y0": str(_first["year"]), "Y1": str(_first["year"] + 1), "FLAT": str(_ys[-3]["year"]),
    "U_MED0": _min(_first["urgent"]["median"]), "U_P900": _min(_first["urgent"]["p90"]),
    "U_MED1": _min(_ys[1]["urgent"]["median"]), "N_MED0": _min(_first["narrow"]["median"]),
    "TRAVEL0": _min(_first["stages"]["travel"]["median"]), "TRAVEL": _min(_ys[-1]["stages"]["travel"]["median"]),
    "SENT0": _min(_first["stages"]["wait"]["median"]), "SENT": _min(_ys[-1]["stages"]["wait"]["median"]),
    "UCALLS0": _n(_first["urgent"]["calls"]), "UCALLS": _n(_u["calls"]),
    "UP": str(sum(b > a for a, b in _cmp)), "OF": str(len(_cmp)),
    "YMED": _hb([[str(y["year"]), y["urgent"]["median"]] for y in _ys], fmt=lambda v: f"{v:.1f} min"),
    "YP90": _hb([[str(y["year"]), y["urgent"]["p90"]] for y in _ys], fmt=lambda v: f"{v:.1f} min"),
    "YTABLE": _table(("Year", "Urgent: half within", "Urgent: slowest 10% over", "Urgent calls", "Urgent with no time", "All calls: half within", "All calls: slowest 10% over", "All calls with no time"),
                     [(str(y["year"]), _min(y["urgent"]["median"]), _min(y["urgent"]["p90"]), _n(y["urgent"]["calls"]), _noarr(y["urgent"]),
                       _min(y["all"]["median"]), _min(y["all"]["p90"]), _noarr(y["all"])) for y in _ys]),
    "YDIST": _table(("District", *(str(y["year"]) for y in _ys)),
                    [(f'{n}{" *" if rt["districts"][n - 1]["cities"] else ""}', *(_min(s["median"]) if s["timed"] >= _MIN_TIMED else "—" for s in v)) for n, v in _ydist]),
})
rt_body = re.sub(r"__([A-Z0-9_]+?)__", lambda m: _rf[m.group(1)], (SRC / "police-response.html").read_text())
wait_css = "<style>.wait th{white-space:normal;vertical-align:bottom}.wait th,.wait td{padding-left:6px;padding-right:6px}</style>"
rt_page = (head("How Long Indianapolis Police Take to Arrive", "Police response times by City-County Council district: median and slowest 10%, from IMPD's calls for service table, with the gaps in the records stated.")
           + pd_css + wait_css + "<style>.pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:0 24px}.doc ul.mini{list-style:none;padding:0;margin:8px 0}.mini li{display:grid;grid-template-columns:1fr auto;gap:1px 8px;font-size:13.5px;margin:7px 0}.mini b{font-variant-numeric:tabular-nums}.mini i{grid-column:1/-1;display:block;height:9px;min-width:2px;background:#257de0;border-radius:0 4px 4px 0}details{margin:10px 0}summary{cursor:pointer;font-weight:700}</style></head>\n<body>\n" + bar("police-response") + notice("/police/response-times", PD_UPDATED) + '<main class="doc">' + rt_body + "</main>" + foot(PD_UPDATED) + "\n</body>\n</html>\n")
(ROOT / "police" / "response-times").mkdir(exist_ok=True)
(ROOT / "police" / "response-times" / "index.html").write_text(theme(rt_page, '<main class="doc"', "Police Response Times"))
(ROOT / "police" / "response-times.json").write_text((SRC / "police-data" / "response.json").read_text())

# ---------- How the districts changed (/census/change) ----------
# Data: _src/change-data/data.json (build.py there compares the 2015-2019 and 2020-2024 Census surveys).
cc = json.loads((SRC / "change-data" / "data.json").read_text())
CHANGE_UPDATED = "December 22, 2026"
_cy = cc["county"]
_rise = lambda k, x: x[k]["now"] / x[k]["then"] - 1
_top_inc = sorted(cc["districts"], key=lambda d: -_rise("income", d))[:3]
_pop_hi = max(cc["districts"], key=lambda d: _rise("pop", d)); _pop_lo = min(cc["districts"], key=lambda d: _rise("pop", d))
assert _rise("income", _cy) > 0 and _rise("rent", _cy) > 0 and _cy["poverty"]["now"] < _cy["poverty"]["then"] and _cy["owners"]["now"] > _cy["owners"]["then"], "change page: the summary's wording assumes these directions"
assert _pop_hi["pop"]["clear"] and _pop_lo["pop"]["clear"] and _rise("pop", _pop_lo) < 0
_ccf = {
    "SHORT": "\n".join([
        f'<li>After inflation, Marion County\'s <b>median household income rose {_rise("income", _cy):.0%}</b>, from ${_cy["income"]["then"]:,.0f} to ${_cy["income"]["now"]:,.0f}.</li>',
        f'<li><b>Median rent rose {_rise("rent", _cy):.0%}</b>, also after inflation, from ${_cy["rent"]["then"]:,} to ${_cy["rent"]["now"]:,} a month.</li>',
        f'<li><b>Poverty fell</b> from {_cy["poverty"]["then"]:.0%} to {_cy["poverty"]["now"]:.0%}, and <b>homeownership rose</b> from {_cy["owners"]["then"]:.0%} to {_cy["owners"]["now"]:.0%}.</li>',
        "<li>Estimated incomes rose fastest in " + ", ".join(f'<b>District {d["n"]}</b> (+{_rise("income", d):.0%})' for d in _top_inc) + ".</li>",
        f'<li>Population grew most in <b>District {_pop_hi["n"]}</b> (+{_rise("pop", _pop_hi):.0%}) and shrank most in <b>District {_pop_lo["n"]}</b> ({_rise("pop", _pop_lo):.0%}).</li>']),
    "OPTIONS": "".join(f'<option value="{i}">{t}</option>' for i, t in enumerate(["Median household income", "Median rent", "Population", "Poverty", "Homeownership", "Rent-burdened renters"])),
    "ACS_OLD": "https://www2.census.gov/programs-surveys/acs/summary_file/2019/prototype/5YRData/",
    "ACS_NEW": "https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/",
    "INFLATION": f'{cc["inflation"]:.3f}', "DATA": json.dumps({"county": cc["county"], "districts": cc["districts"]}, separators=(",", ":")),
}
cc_body = re.sub(r"__([A-Z0-9_]+?)__", lambda m: _ccf[m.group(1)], (SRC / "census-change.html").read_text())
cc_page = (head("How Indianapolis Council Districts Changed", "Income, rent, poverty, homeownership and population in each City-County Council district, 2015-2019 compared with 2020-2024.")
           + pd_css + "</head>\n<body>\n" + bar("ce-change") + notice("/census/change", CHANGE_UPDATED) + '<main class="doc">' + cc_body + "</main>" + foot(CHANGE_UPDATED) + "\n</body>\n</html>\n")
(ROOT / "census" / "change").mkdir(parents=True, exist_ok=True)
(ROOT / "census" / "change" / "index.html").write_text(theme(cc_page, '<main class="doc"', "Neighborhood Change"))
(ROOT / "census" / "change" / "data.json").write_text((SRC / "change-data" / "data.json").read_text())

# ---------- Schools by district (/schools) ----------
# Data: _src/schools-data/data.json (build.py there matches state school files to the city's school map).
sc = json.loads((SRC / "schools-data" / "data.json").read_text())
SCHOOLS_UPDATED = "December 22, 2026"
_sp = lambda a, b: f"{100 * a / b:.0f}%" if b else "—"
_tested = [d for d in sc["districts"] if d["tested"]]
_lo = min(_tested, key=lambda d: d["passed"] / d["tested"]); _hi = max(_tested, key=lambda d: d["passed"] / d["tested"])
_c, _t, _h = sc["county"], sc["traditional"], sc["charter"]
_kind = lambda label, f: (label, f(_c), f(_t), f(_h))
_scf = {
    "FETCHED": _day(sc["fetched"]), "SCHOOLS": str(_c["schools"]), "STUDENTS": f'{_c["students"]:,}',
    "PASSED": _sp(_c["passed"], _c["tested"]), "ABSENT": _sp(_c["absent"], _c["counted"]), "STATE_ABSENT": _sp(sc["stateAbsent"], 1),
    "LOW": _sp(_lo["passed"], _lo["tested"]), "LOW_N": str(_lo["n"]), "HIGH": _sp(_hi["passed"], _hi["tested"]), "HIGH_N": str(_hi["n"]),
    "DOE": "https://www.in.gov/doe/it/data-center-and-reports/",
    "LAYER": "https://gis.indy.gov/server/rest/services/OEI/OEICharterSchool/MapServer/1",
    "DISTRICTS": _table(("District", "Schools", "Students", "Passed", "Absent"),
                        [(d["n"], d["schools"], f'{d["students"]:,}', _sp(d["passed"], d["tested"]), _sp(d["absent"], d["counted"])) for d in sc["districts"]]),
    "KINDS": _table(("", "All", "District", "Charter"), [
        _kind("Schools", lambda g: str(g["schools"])), _kind("Students", lambda g: f'{g["students"]:,}'),
        _kind("Free or cheaper meals", lambda g: _sp(g["meals"], g["students"])),
        _kind("Passed both tests", lambda g: _sp(g["passed"], g["tested"])),
        _kind("Chronically absent", lambda g: _sp(g["absent"], g["counted"]))]),
    "NMAYOR": str(len(sc["mayor"])),
    "MAYOR": _table(("School", "Students", "Passed", "Absent"),
                    [(f'{html.escape(s["name"].strip())} (District {s["district"]})', f'{s["students"]:,}', _sp(s["passed"] or 0, s["tested"]), _sp(s["absent"] or 0, s["counted"])) for s in sc["mayor"]]),
    "UNMATCHED": str(sc["unmatched"]), "ONLINE": str(sc["online"]),
}
sc_body = re.sub(r"__([A-Z0-9_]+?)__", lambda m: _scf[m.group(1)], (SRC / "schools.html").read_text())
sc_page = (head("Indianapolis Schools by Council District", "Enrollment, state test results and chronic absence for public and charter schools in each City-County Council district.")
           + pd_css + wait_css + "</head>\n<body>\n" + bar("schools") + notice("/schools", SCHOOLS_UPDATED) + '<main class="doc">' + sc_body + "</main>" + foot(SCHOOLS_UPDATED) + "\n</body>\n</html>\n")
(ROOT / "schools").mkdir(exist_ok=True)
(ROOT / "schools" / "index.html").write_text(theme(sc_page, '<main class="doc"', "Schools"))
(ROOT / "schools" / "data.json").write_text((SRC / "schools-data" / "data.json").read_text())

# ---------- Jobs by district (/jobs) ----------
# Data: _src/jobs-data/data.json (build.py there places Census LODES job counts in districts and near bus stops).
jb = json.loads((SRC / "jobs-data" / "data.json").read_text())
JOBS_UPDATED = "December 22, 2026"
_jfeed = json.loads((SRC / "transit-data" / "data.json").read_text())  # the bus stops come from the same schedule
_jc = jb["county"]
_jsh = lambda a, b: "under 1%" if 0 < a / b < .005 else f"{100 * a / b:.0f}%"
_jd = sorted(jb["districts"], key=lambda x: -x["jobs"])
_ji = {i["name"]: i for i in jb["industries"]}
_jbf = {
    "FEED_START": _day(f'{_jfeed["feedStart"][:4]}-{_jfeed["feedStart"][4:6]}-{_jfeed["feedStart"][6:]}'),
    "FEED_END": _day(f'{_jfeed["feedEnd"][:4]}-{_jfeed["feedEnd"][4:6]}-{_jfeed["feedEnd"][6:]}'),
    "YEAR": str(jb["year"]), "FETCHED": _day(jb["fetched"]), "ACS": jb["acs"].replace("-", "–"),
    "LODES": "https://lehd.ces.census.gov/data/",
    "JOBS": f'{_jc["jobs"]:,}', "TOP1": str(_jd[0]["n"]), "TOP2": str(_jd[1]["n"]), "TOP_SHARE": _jsh(_jd[0]["jobs"] + _jd[1]["jobs"], _jc["jobs"]),
    "FREQ": _jsh(_jc["frequent"], _jc["jobs"]), "ANY": _jsh(_jc["any"], _jc["jobs"]),
    "MFG": _jsh(_ji["Manufacturing"]["frequent"], _ji["Manufacturing"]["jobs"]),
    "WARE": _jsh(_ji["Transportation and warehouses"]["frequent"], _ji["Transportation and warehouses"]["jobs"]),
    "LOW": _jsh(_jc["lowFrequent"], _jc["jobs"] - _jc["high"]), "HIGH": _jsh(_jc["highFrequent"], _jc["high"]),
    "DISTRICTS": _table(("District", "Jobs", "Per 100", "Frequent bus"),
                        [(x["n"], f'{x["jobs"]:,}', f'{100 * x["jobs"] / x["workers"]:.0f}', _jsh(x["frequent"], x["jobs"])) for x in _jd]),
    "INDUSTRIES": _table(("Kind of work", "Jobs", "Frequent bus"),
                         [(i["name"], f'{i["jobs"]:,}', _jsh(i["frequent"], i["jobs"])) for i in jb["industries"] if i["jobs"] >= 1000]),
}
assert _ji["Manufacturing"]["frequent"] / _ji["Manufacturing"]["jobs"] < _jc["frequent"] / _jc["jobs"], "jobs: the page says factory jobs are harder to reach"
assert _jc["lowFrequent"] / (_jc["jobs"] - _jc["high"]) < _jc["highFrequent"] / _jc["high"], "jobs: the page says lower-paid jobs are less often near a bus"
jb_body = re.sub(r"__([A-Z0-9_]+?)__", lambda m: _jbf[m.group(1)], (SRC / "jobs.html").read_text())
jb_page = (head("Indianapolis Jobs by Council District", "Where Marion County's jobs are, by City-County Council district and industry, and how many are near a frequent bus.")
           + pd_css + wait_css + "</head>\n<body>\n" + bar("jobs") + notice("/jobs", JOBS_UPDATED) + '<main class="doc">' + jb_body + "</main>" + foot(JOBS_UPDATED) + "\n</body>\n</html>\n")
(ROOT / "jobs").mkdir(exist_ok=True)
(ROOT / "jobs" / "index.html").write_text(theme(jb_page, '<main class="doc"', "Jobs"))
(ROOT / "jobs" / "data.json").write_text((SRC / "jobs-data" / "data.json").read_text())

# ---------- Health by district (/health) ----------
# Data: _src/health-data/data.json (build.py there averages CDC PLACES tract estimates into districts).
hl = json.loads((SRC / "health-data" / "data.json").read_text())
HEALTH_UPDATED = "December 22, 2026"
_hm = {m["id"]: m for m in hl["measures"]}
def _hl_range(mid, what):
    m = _hm[mid]; d = m["districts"]
    return (f'<li><b>{what}:</b> from <b>{min(d):.0f}%</b> of adults in District {d.index(min(d)) + 1} to <b>{max(d):.0f}%</b> in District {d.index(max(d)) + 1}. '
            f'Marion County: {m["county"]:.0f}%.</li>')
_hlf = {
    "RELEASE": str(hl["release"]), "FETCHED": _day(hl["fetched"]),
    "SOURCE": "https://data.cdc.gov/500-Cities-Places/PLACES-Local-Data-for-Better-Health-Census-Tract-D/cwsq-ngmh",
    "SHORT": "\n".join([_hl_range("DIABETES", "Diabetes"), _hl_range("FOODINSECU", "Ran short of food"),
                        _hl_range("ACCESS2", "No health insurance (ages 18 to 64)"), _hl_range("DENTAL", "Saw a dentist in the past year")]),
    "OPTIONS": "".join(f'<option value="{i}">{m["label"]}</option>' for i, m in enumerate(hl["measures"])),
    "DATA": json.dumps(hl["measures"], separators=(",", ":")),
}
hl_body = re.sub(r"__([A-Z0-9_]+?)__", lambda m: _hlf[m.group(1)], (SRC / "health.html").read_text())
hl_page = (head("Health in Indianapolis by Council District", "CDC estimates of diabetes, asthma, insurance, food insecurity and more for each City-County Council district.")
           + pd_css + "</head>\n<body>\n" + bar("health") + notice("/health", HEALTH_UPDATED) + '<main class="doc">' + hl_body + "</main>" + foot(HEALTH_UPDATED) + "\n</body>\n</html>\n")
(ROOT / "health").mkdir(exist_ok=True)
(ROOT / "health" / "index.html").write_text(theme(hl_page, '<main class="doc"', "Health"))
(ROOT / "health" / "data.json").write_text((SRC / "health-data" / "data.json").read_text())

# the tab strip used by the multi-page topics
SUBNAV_CSS = ("<style>.subnav{display:flex;flex-wrap:wrap;gap:6px;margin:0}"
              ".subnav a{display:inline-flex;align-items:center;gap:7px;font-size:14px;font-weight:600;padding:6px 12px;border:1px solid var(--axis);border-radius:6px;background:var(--surface);color:var(--ink);text-decoration:none}"
              ".subnav a[aria-current=\"page\"]{background:var(--accent);border-color:var(--accent);color:#fff}"
              ".subnav a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.px{flex:none;image-rendering:pixelated}</style>")
# ---------- Bus service by district (/transit) ----------
# Data: _src/transit-data/data.json (build.py there reads IndyGo's schedule file and 2020 Census blocks).
tr = json.loads((SRC / "transit-data" / "data.json").read_text())
TRANSIT_UPDATED = "December 26, 2026"
_share = lambda a, b: "under 1%" if 0 < a / b < .005 else f"{100 * a / b:.0f}%"
_ymd = lambda d: _day(f"{d[:4]}-{d[4:6]}-{d[6:]}")
_trd = sorted(tr["districts"], key=lambda x: (-x["frequent"] / x["pop"], -x["any"] / x["pop"]))
_trf = {
    "FEED_START": _ymd(tr["feedStart"]), "FEED_END": _ymd(tr["feedEnd"]), "DAY": _ymd(tr["day"]), "FETCHED": _day(tr["fetched"]),
    "ACS": tr["acs"].replace("-", "–"), "GTFS": "https://realtime.indygo.net/InfoPoint/gtfs-zip.ashx",
    "TIGER": "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/tigerWMS_Census2020/MapServer/10",
    "ANY": _share(tr["county"]["any"], tr["county"]["pop"]), "FREQ": _share(tr["county"]["frequent"], tr["county"]["pop"]),
    "NFAST": str(sum(r["minutes"] <= 15 for r in tr["routes"])), "NROUTES": str(len(tr["routes"])),
    "NHOUR": str(sum(r["minutes"] >= 55 for r in tr["routes"])),
    "TOP": str(_trd[0]["n"]), "TOP_SHARE": _share(_trd[0]["frequent"], _trd[0]["pop"]),
    "NONE": str(sum(x["frequent"] / x["pop"] < .01 for x in _trd)),
    "DISTRICTS": _table(("District", "Frequent bus", "Any bus", "Ride to work"),
                        [(x["n"], _share(x["frequent"], x["pop"]), _share(x["any"], x["pop"]), f'{100 * x["commute"]:.1f}%') for x in _trd]),
    "ROUTES": _table(("Route", "A bus about every"), [(f'{r["route"]} {r["name"]}', f'{r["minutes"]} minutes') for r in tr["routes"]]),
}
# Ridership since 2002 (history.py, National Transit Database) and route lines (routes.py, the schedule file).
th = json.loads((SRC / "transit-data" / "history.json").read_text())
trl = json.loads((SRC / "transit-data" / "routes.json").read_text())
_thy = [y for y in th["years"] if y["months"] == 12]
_ty = {y["year"]: y for y in _thy}
_tall = lambda y: sum(y["upt"].values())
_tbus = lambda y, f: y[f]["MB"] + y[f]["RB"]  # bus and rapid transit, without paratransit
_tpk, _tlo, _tl = max(_thy, key=_tall), min(_thy, key=_tall), _thy[-1]
_mil = lambda v: f"{v / 1e6:.1f} million"
_tnow, _tprev = th["years"][-1], th["years"][-2]
_tchg = _tnow["sameMonths"] / _tprev["sameMonths"] - 1
_tmon = "January February March April May June July August September October November December".split()[int(th["through"][5:]) - 1]
def _cols(title, years, series, top, step, fmt, tip):
    """Stacked columns, one per year. Widths are percentages so the text stays readable on a phone."""
    n, H = len(years), 200
    w = 100 / n
    grid = "".join(f'<line x1="0" x2="100%" y1="{H - v / top * H + 16:.1f}" y2="{H - v / top * H + 16:.1f}" class="g"/><text x="0" y="{H - v / top * H + 12:.1f}">{fmt(v)}</text>' for v in range(step, top + 1, step))
    marks = ""
    for i, y in enumerate(years):
        base, rects = H + 16, ""
        for name, color, f in series:
            h = f(y) / top * H
            if h:
                rects += f'<rect x="{i * w + w * .12:.2f}%" y="{base - h:.1f}" width="{w * .76:.2f}%" height="{max(h - 1, .8):.1f}" fill="{color}"/>'
                base -= h
        marks += f'<g class="h" data-tip="{tip(y)}"><rect x="{i * w:.2f}%" y="16" width="{w:.2f}%" height="{H}" fill="transparent"/>{rects}</g>'
    labels = "".join(f'<text x="{(i + .5) * w:.2f}%" y="{H + 33}" text-anchor="middle">{y["year"]}</text>' for i, y in enumerate(years) if (years[-1]["year"] - y["year"]) % 6 == 5 or i == n - 1)
    key = "".join(f'<span><i style="background:{c}"></i>{nm}</span>' for nm, c, _ in series) if len(series) > 1 else ""
    return (f'<figure class="tchart"><figcaption>{title}</figcaption>' + (f'<p class="tkey">{key}</p>' if key else "")
            + f'<svg width="100%" height="{H + 40}" role="img" aria-label="{title}. The table below has the figures."><line x1="0" x2="100%" y1="{H + 16}" y2="{H + 16}" class="b"/>'
            + f'<svg x="11%" width="89%" overflow="visible">{marks}{labels}</svg>{grid}</svg></figure>')
_month = lambda k: f'{"Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[int(k[5:]) - 1]} {k[:4]}'
def _monthly():
    m, H, top = th["months"], 180, 1_200_000
    assert max(v for _, v in m) <= top
    path = "M" + " L".join(f"{i * 1000 / (len(m) - 1):.1f},{H - v / top * H:.1f}" for i, (_, v) in enumerate(m))
    grid = "".join(f'<line x1="0" x2="100%" y1="{H - v / top * H + 16:.1f}" y2="{H - v / top * H + 16:.1f}" class="g"/><text x="0" y="{H - v / top * H + 12:.1f}">{v / 1e6:.1f}M</text>' for v in (400_000, 800_000, 1_200_000))
    labels = "".join(f'<text x="{i * 100 / (len(m) - 1):.2f}%" y="{H + 33}" text-anchor="middle">{k[:4]}</text>' for i, (k, _) in enumerate(m) if k.endswith("-01") and int(k[:4]) % 6 == 2)
    step = 1000 / (len(m) - 1)
    hits = "".join(f'<g class="h" data-tip="{_month(k)}: {v:,} boardings"><rect x="{(i - .5) * step:.2f}" y="0" width="{step:.2f}" height="{H}" fill="transparent"/></g>' for i, (k, v) in enumerate(m))
    return ('<figure class="tchart"><figcaption>Boardings each month</figcaption>'
            f'<svg width="100%" height="{H + 40}" role="img" aria-label="Monthly IndyGo boardings since January 2002, with a sharp drop in spring 2020."><line x1="0" x2="100%" y1="{H + 16}" y2="{H + 16}" class="b"/>'
            f'<svg x="11%" width="89%" overflow="visible"><svg y="16" width="100%" height="{H}" viewBox="0 0 1000 {H}" preserveAspectRatio="none" overflow="visible">'
            f'<path d="{path}" fill="none" stroke="#2a78d6" stroke-width="2" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>{hits}</svg>{labels}</svg>{grid}</svg></figure>')
_tser = [("Bus", "#2a78d6", lambda y: y["upt"]["MB"]), ("Rapid transit", "#eb6834", lambda y: y["upt"]["RB"]), ("Paratransit", "#1baf7a", lambda y: y["upt"]["DR"])]
_trb = lambda y: f'{y["upt"]["RB"]:,} rapid transit, ' if y["upt"]["RB"] else ""
_tride = _cols("Boardings each year, millions", _thy, _tser, 12_000_000, 4_000_000, lambda v: f"{v // 1_000_000}M",
               lambda y: f'{y["year"]}: {_tall(y):,} boardings ({y["upt"]["MB"]:,} bus, {_trb(y)}{y["upt"]["DR"]:,} paratransit)')
_tmiles = _cols("Miles buses ran in service each year, millions", _thy, [("Miles", "#2a78d6", lambda y: _tbus(y, "vrm"))], 10_000_000, 2_500_000,
                lambda v: f"{v / 1e6:g}M", lambda y: f'{y["year"]}: {_tbus(y, "vrm"):,} miles')
_tperh = lambda y: _tbus(y, "upt") / _tbus(y, "vrh")
_tper = _cols("Boardings for each hour a bus was in service", _thy, [("Per hour", "#2a78d6", _tperh)], 30, 10, str,
              lambda y: f'{y["year"]}: {_tperh(y):.1f} boardings per hour')
_tmins = {r["route"]: (r["minutes"], r["name"]) for r in tr["routes"]}
_rb = _tl["upt"]["RB"]
_tm, _tm1 = th["months"][-1], th["months"][-13]
assert _tm1[0][5:] == _tm[0][5:]
_perday = lambda y: _tall(y) / (366 if y["year"] % 4 == 0 else 365)
_stats = [(_mil(_tall(_tl)), f'boardings in {_tl["year"]}'), (f"{round(_perday(_tl), -2):,.0f}", f'a day on average in {_tl["year"]}, weekends included'),
          (f"{_tm[1]:,}", f'boardings in {_tmon} {_tm[0][:4]} ({_tm1[1]:,} a year earlier)'), (f"{100 * _rb / _tall(_tl):.0f}%", f'of {_tl["year"]} boardings were on the Red and Purple lines')]
_tilerow = lambda pairs: '<div class="tiles">' + "".join(f'<div class="tile"><div class="v">{v}</div><div class="l">{k}</div></div>' for v, k in pairs) + "</div>"
_tiles = _tilerow(_stats)
# Boardings by route, typed out of IndyGo's board book (route_ridership.json). The totals must match the federal figures.
trr = json.loads((SRC / "transit-data" / "route_ridership.json").read_text())
_rr, _rt = trr["routes"], trr["total"]
for k in ("feb25", "feb26", "ytd25", "ytd26"):
    assert sum(r[k] for r in _rr.values()) == _rt[k], f"route ridership: {k} does not add up"
_mo = dict(th["months"])
assert _rt["ytd26"] - _rt["feb26"] < _mo["2026-01"] and _rt["feb26"] <= _mo["2026-02"], "route ridership: more than the federal total"
_chg = lambda a, b: f"{'+' if b >= a else '−'}{abs(b / a - 1):.0%}"
_rname = lambda k: "Other" if k == "other" else f'{k} {_tmins[k][1] if k in _tmins else _rr[k]["name"]}'
_rtable = _table(("Route", "Jan–Feb 2026", "Jan–Feb 2025", "Change"),
                 [(_rname(k), _n(r["ytd26"]), _n(r["ytd25"]), _chg(r["ytd25"], r["ytd26"])) for k, r in sorted(_rr.items(), key=lambda x: (x[0] == "other", -x[1]["ytd26"]))]
                 + [("All routes", _n(_rt["ytd26"]), _n(_rt["ytd25"]), _chg(_rt["ytd25"], _rt["ytd26"]))])
_order = sorted(trl, key=lambda r: (not r.isdigit(), int(r)))
_tmap = json.dumps({"routes": [dict(trl[r], id=r, name=_tmins[r][1], every=_tmins[r][0], riders=f'{_rr[r]["ytd26"]:,} ({_chg(_rr[r]["ytd25"], _rr[r]["ytd26"])} on a year earlier)' if r in _rr else None) for r in _order]},
                   separators=(",", ":")).replace("<", "\\u003c")
_trf.update({
    "PEAK_Y": str(_tpk["year"]), "PEAK": _mil(_tall(_tpk)), "LOW_Y": str(_tlo["year"]), "LOW": _mil(_tall(_tlo)),
    "LAST_Y": str(_tl["year"]), "LAST": _mil(_tall(_tl)), "VS_2019": f"{100 * (1 - _tall(_tl) / _tall(_ty[2019])):.0f}%",
    "VS_PEAK": f"{100 * (1 - _tall(_tl) / _tall(_tpk)):.0f}%", "MILES_UP": f'{100 * (_tbus(_tl, "vrm") / _tbus(_ty[2019], "vrm") - 1):.0f}%',
    "NOW_SPAN": f'January–{_tmon} {_tnow["year"]}', "NOW": _mil(_tnow["sameMonths"]), "PREV": _mil(_tprev["sameMonths"]), "PREV_Y": str(_tprev["year"]),
    "NOW_CHG": "about the same as" if abs(_tchg) < .02 else f'{abs(_tchg):.0%} {"more" if _tchg > 0 else "fewer"} than',
    "NTD": "https://data.transportation.gov/d/8bui-9xvu", "NTD_FETCHED": _day(th["fetched"]), "THROUGH": f'{_tmon} {th["through"][:4]}',
    **{k: f'<div class="panel">{v}</div>' for k, v in (("CHART_RIDES", _tride), ("CHART_MONTHS", _monthly()), ("CHART_MILES", _tmiles), ("CHART_PERHOUR", _tper))},
    "YEARTABLE": _table(("Year", "Bus", "Rapid transit", "Paratransit", "All boardings", "Miles run", "Per hour"),
                        [(y["year"], _n(y["upt"]["MB"]), _n(y["upt"]["RB"]) if y["upt"]["RB"] else "—", _n(y["upt"]["DR"]), _n(_tall(y)), _n(_tbus(y, "vrm")), f"{_tperh(y):.1f}") for y in _thy]),
    "MAPDATA": _tmap, "STATS": _tiles, "ROUTERIDERS": _rtable, "BOOK": f'{trr["url"]}#page={trr["page"]}',
})
assert _tbus(_tl, "vrm") > _tbus(_ty[2019], "vrm") and _tall(_tl) < _tall(_ty[2019]), "transit: the page says ridership is down and miles are up"
tr_css = """<style>
.tchart{margin:20px 0}.tchart figcaption{font-weight:700}.tchart svg{display:block;font-size:12px;fill:var(--ink);overflow:visible}
.tchart .g{stroke:var(--ink);stroke-opacity:.14}.tchart .b{stroke:var(--ink);stroke-opacity:.5}
.tchart g.h:hover rect{fill-opacity:.75}.tchart g.h:hover rect[fill=transparent]{fill:var(--ink);fill-opacity:.15}
#trtip{position:fixed;z-index:1000;pointer-events:none;max-width:260px;background:#fff;color:#111;border:1px solid #111;box-shadow:2px 2px 0 rgba(0,0,0,.25);padding:6px 9px;font-size:13px;line-height:1.35}
.tkey{display:flex;flex-wrap:wrap;gap:4px 16px;margin:6px 0;font-size:14px}.tkey i{display:inline-block;width:14px;height:10px;margin-right:6px}
.eyebrow{font-size:13px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--ps-green-ink,#2f6446);margin:28px 0 0}.eyebrow+h1{margin-top:6px}
.doc p.lede{font-size:19px;line-height:1.5}
.tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:18px 0}.tile{background:#fff;border:1px solid var(--ink);padding:16px}
.tile .v{font-size:34px;line-height:1.1}.tile .l{font-size:14px;line-height:1.35;margin-top:4px}
.answers,.nextpages{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:14px 0}
.hbars li.me .l,.hbars li.me b{font-weight:700}.hbars li.me .t i{background:#c2410c}.panel .hbars li{grid-template-columns:9.5em 1fr 3.5em}@media (max-width:560px){.panel .hbars li{grid-template-columns:1fr 3.5em}}
.answers .card,.nextpages .card{padding:14px 16px;border:1px solid var(--ink)}.answers h3,.nextpages h3{margin:0 0 6px;font-size:18px}
.doc .answers p,.nextpages p{margin:0 0 8px;font-size:15px;line-height:1.5}.nextpages a.card{text-decoration:none;color:inherit}.nextpages .px{display:block;margin-bottom:8px}
.panel{background:var(--ps-cream,#fdf7e2);border:1px solid var(--ink);padding:16px;margin:14px 0}.panel .tchart{margin:0}
@media (max-width:760px){.tiles{grid-template-columns:repeat(2,minmax(0,1fr))}.answers,.nextpages{grid-template-columns:1fr}.panel{padding:10px}}
.trwrap{display:grid;grid-template-columns:minmax(0,1fr) 250px;gap:8px;margin:12px 0}
#trmap{height:600px;border:1px solid var(--ink);background:#fff}#trmap .leaflet-tile-pane{filter:grayscale(1);opacity:.45}
#trhud{border:1px solid var(--ink);background:#fff;color:#111;padding:10px;font-size:14px;line-height:1.4;max-height:600px;overflow:auto}
#trhud select{width:100%;font:inherit;margin:2px 0 8px}#trhud label.k{display:flex;align-items:center;gap:6px;margin:3px 0}
#trhud .sw{display:inline-block;width:26px;height:0;border-top:5px solid}#trhud h3{font-size:16px;margin:10px 0 4px}
#trhud dl{display:grid;grid-template-columns:auto 1fr;gap:2px 8px;margin:6px 0}#trhud dt{font-weight:700}#trhud dd{margin:0}#trhud a{color:#0b4fa8}#trdist th button,#trpeers th button{font:inherit;color:inherit;background:none;border:0;padding:0;cursor:pointer;text-align:inherit;text-decoration:underline}
#trhud ul{margin:4px 0;padding-left:18px}#trhud li{margin:0 0 4px}
.trno{display:flex;align-items:center;justify-content:center;border:2px solid;border-radius:9px;background:#fff;font:700 11px/1 sans-serif;color:#111}
@media (max-width:760px){.trwrap{grid-template-columns:1fr}#trhud{max-height:none}#trmap{height:440px}}
</style>"""
_nfast = sum(r["minutes"] <= 15 for r in tr["routes"])
_trf["MAPTILES"] = _tilerow([(str(len(tr["routes"])), "routes"), (str(_nfast), "come every 15 minutes or better on weekdays"),
                             (_trf["NHOUR"], "come about once an hour"), (_n(tr["stops"]), "bus stops")])
_trf["DISTTILES"] = _tilerow([(_trf["ANY"], "of residents live within a quarter mile of a stop"), (_trf["FREQ"], "live within a quarter mile of a stop with a frequent bus"),
                              (_trf["TOP_SHARE"], f'in District {_trf["TOP"]}, the highest for frequent service'), (_trf["NONE"], "of 25 districts have under 1 in 100 near frequent service")])
# Other cities (peers.py): per resident of each agency's own service area, with the urban area figure beside it.
trp = json.loads((SRC / "transit-data" / "peers.json").read_text())
_pr = trp["agencies"]
_indy = next(r for r in _pr if r["city"] == "Indianapolis")
_per = lambda r: r["trips"] / r["service"]
_rank = lambda f: 1 + sum(f(r) > f(_indy) for r in _pr)
_ord = lambda n: f"{n}{'th' if 10 < n % 100 < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"
def _peerbars(title, f, fmt):
    top = max(f(r) for r in _pr)
    return (f'<div class="panel"><b>{title}</b><ul class="hbars">' + "".join(
        f'<li class="{"me" if r is _indy else ""}"><span class="l">{r["city"]}</span><span class="t"><i style="width:{100 * f(r) / top:.1f}%"></i></span><b>{fmt(f(r))}</b></li>'
        for r in sorted(_pr, key=lambda r: -f(r))) + "</ul></div>")
_trf.update({
    "PYEAR": str(trp["year"]), "PSERVICEYEAR": str(trp["serviceYear"]), "PFETCHED": _day(trp["fetched"]), "NPEERS": str(len(_pr)),
    "PEERTILES": _tilerow([(f"{_per(_indy):.1f}", f'boardings per resident of IndyGo\'s service area in {trp["year"]}'),
                           (_ord(_rank(_per)), f"of {len(_pr)} on that measure, from the top"),
                           (f'{_indy["trips"] / _indy["hours"]:.1f}', "boardings for each hour a bus or train was in service"),
                           (f'${_indy["cost"] / _indy["trips"]:.2f}', "operating cost for each boarding")]),
    "PEERCHART1": _peerbars("Boardings per resident of the service area", _per, lambda v: f"{v:.1f}"),
    "PEERCHART2": _peerbars("Hours of service per resident of the service area", lambda r: r["hours"] / r["service"], lambda v: f"{v:.2f}"),
    "PEERTABLE": _table(("City", "Agency", "Boardings", "Service area residents", "Per resident", "Per urban area resident", "Hours per resident", "Per service hour", "Cost per boarding"),
                        [(r["city"], r["agency"], _n(r["trips"]), _n(r["service"]), f"{_per(r):.1f}", f'{r["trips"] / r["urban"]:.1f}', f'{r["hours"] / r["service"]:.2f}',
                          f'{r["trips"] / r["hours"]:.1f}', f'${r["cost"] / r["trips"]:.2f}') for r in sorted(_pr, key=lambda r: -_per(r))]),
    "PURBAN_RANK": _ord(_rank(lambda r: r["trips"] / r["urban"])), "PURBAN": f'{_indy["trips"] / _indy["urban"]:.1f}',
})
# Indianapolis figures from the Mid-America Regional Council's peer report (2024 summary), read from its charts and table by hand.
assert (_tall(_ty[2016]), _tall(_ty[2022])) == (9_494_784, 5_751_302), "the peer report's IndyGo boardings no longer match the federal figures"
def _strip(rank):
    return '<span class="strip" aria-hidden="true">' + "".join('<i class="on"></i>' if i == rank else "<i></i>" for i in range(1, 16)) + "</span>"
_trf["STUDYRANKS"] = '<ul class="ranks">' + "".join(
    f'<li><span class="v">{v}</span><span class="m">{m}</span>{_strip(r)}<span class="r">{_ord(r)} highest of 15</span><span class="nt">{note}</span></li>' for v, m, r, note in (
    ("3.38", "boardings per urban area resident", 13, "Ahead of Memphis and Oklahoma City."),
    ("8.7", "bus boardings per service hour", 15, "Down from 17.7 in 2016. Every other agency but Kansas City's also fell."),
    ("$18.72", "operating cost per boarding", 2, "Behind only Memphis. It was $7.11 in 2016."),
    ("$7.66", "funding per ride", 9, "State and local operating money, divided by rides."),
    ("Low", "state and local operating funding per resident", 13, "The chart does not print the figure. Ahead of Memphis and Oklahoma City."),
    ("$5.8M", "fare revenue used for operations", 12, "Down from $11.1M in 2016."),
    ("2,448", "people per square mile in the service area", 9, "Density alone does not explain ridership: Denver's area was the thinnest and had the most riders."),
)) + "</ul>"
_me = next(x for x in trp["agencies"] if x["city"] == "Indianapolis")
_trf.update(OURRANK=_ord(_rank(_per)), PEERN=str(len(trp["agencies"])), OURCOST=f'${_me["cost"] / _me["trips"]:.2f}', OURURBAN=f'{_me["trips"] / _me["urban"]:.1f}', OURHOUR=f'{_me["trips"] / _me["hours"]:.1f}', PEERYEAR=str(trp["year"]))
_trf["TABS"] = "__TABS__"  # filled per page below
tr_body = re.sub(r"__([A-Z0-9_]+?)__", lambda m: _trf[m.group(1)], (SRC / "transit.html").read_text())
tr_js = """<script>
(function(){
  if (!document.querySelector(".tchart, #trdist, #trpeers")) return;
  var tip = document.createElement("div");
  tip.id = "trtip"; tip.hidden = true; document.body.appendChild(tip);
  function show(e){
    var g = e.target.closest ? e.target.closest("[data-tip]") : null;
    if (!g) { tip.hidden = true; return; }
    tip.textContent = g.getAttribute("data-tip"); tip.hidden = false;
    var x = e.clientX + 14, y = e.clientY - tip.offsetHeight - 10;
    if (x + tip.offsetWidth > innerWidth - 6) x = e.clientX - tip.offsetWidth - 14;
    tip.style.left = Math.max(6, x) + "px"; tip.style.top = (y < 6 ? e.clientY + 18 : y) + "px";
  }
  document.addEventListener("pointermove", show);
  document.addEventListener("focusin", function(e){  // keyboard users
    var g = e.target.closest("[data-tip]");
    if (!g || !e.target.matches(":focus-visible")) return;
    var r = g.getBoundingClientRect();
    show({target: g, clientX: r.left, clientY: r.top});
  });
  document.addEventListener("focusout", function(){ tip.hidden = true; });
  document.addEventListener("pointerdown", show);  // a tap on a phone
  addEventListener("scroll", function(){ tip.hidden = true; }, {passive: true});
})();
(function(){
  if (!document.getElementById("trmap")) return;
  var data = JSON.parse(document.getElementById("trdata").textContent);
  var map = L.map("trmap", {scrollWheelZoom: false, zoomSnap: 0.25});
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'}).addTo(map);
  var kinds = [{max: 15, color: "#d7191c", weight: 5, dash: null}, {max: 30, color: "#1565c0", weight: 3.5, dash: null}, {max: 1e9, color: "#111111", weight: 2.5, dash: "7 6"}];
  var shown = [true, true, true], picked = "";
  var sel = document.getElementById("trsel"), info = document.getElementById("trinfo");
  var group = L.featureGroup().addTo(map);
  var routes = data.routes.map(function(r){
    r.kind = r.every <= 15 ? 0 : r.every <= 30 ? 1 : 2;
    var ll = r.lines.map(function(s){ return s.map(function(p){ return [p[1], p[0]]; }); });
    var k = kinds[r.kind];
    r.casing = L.polyline(ll, {color: "#fff", interactive: false});
    r.line = L.polyline(ll, {color: k.color, dashArray: k.dash});
    var far = null, best = -1;  // label the end farthest from downtown
    ll.forEach(function(s){ s.forEach(function(p){
      var d = Math.pow(p[0] - 39.768, 2) + Math.pow((p[1] + 86.158) * 0.77, 2);
      if (d > best) { best = d; far = p; } }); });
    r.label = L.marker(far, {keyboard: false, icon: L.divIcon({className: "", iconSize: [24, 18], html: '<div class="trno" style="width:24px;height:18px;border-color:' + k.color + '">' + r.id + "</div>"})});
    r.line.bindTooltip("Route " + r.id + " " + r.name, {sticky: true});
    [r.line, r.label].forEach(function(x){ x.on("click", function(){ pick(r.id); }); });
    var o = document.createElement("option");
    o.value = r.id; o.textContent = r.id + " " + r.name; sel.appendChild(o);
    return r;
  });
  function every(m){ return m ? "about every " + m + " min" : "no service"; }
  function draw(){
    group.clearLayers();
    // less frequent first, so frequent routes sit on top; the picked route goes last
    var list = routes.filter(function(r){ return picked ? true : shown[r.kind]; })
      .sort(function(a, b){ return (a.id === picked) - (b.id === picked) || b.every - a.every; });
    list.forEach(function(r){
      var k = kinds[r.kind], on = r.id === picked, dim = picked && !on;
      r.casing.setStyle({weight: k.weight + (on ? 7 : 3), opacity: dim ? 0 : 0.95});
      r.line.setStyle({weight: k.weight + (on ? 2 : 0), opacity: dim ? 0.18 : 1});
      group.addLayer(r.casing); group.addLayer(r.line);
      if (!dim) group.addLayer(r.label);
    });
  }
  function pick(id){
    picked = id; sel.value = id; draw();
    var r = routes.filter(function(x){ return x.id === id; })[0];
    if (!r) { info.innerHTML = "<p>Pick a route, or tap a line or number on the map.</p>"; map.fitBounds(routes.reduce(function(b, x){ return b.extend(x.line.getBounds()); }, L.latLngBounds([]))); return; }
    info.innerHTML = "<h3></h3><dl><dt>Weekday</dt><dd>" + every(r.every) + "</dd><dt>Saturday</dt><dd>" + every(r.sat) + "</dd><dt>Sunday</dt><dd>" + every(r.sun)
      + "</dd><dt>First trip</dt><dd>" + r.first + "</dd><dt>Last trip</dt><dd>" + r.last + "</dd><dt>Trips</dt><dd>" + r.trips + " a weekday, both directions</dd><dt>Stops</dt><dd>" + r.stops + "</dd>" + (r.riders ? "<dt>Boardings</dt><dd>Jan–Feb 2026: " + r.riders + "</dd>" : "") + "</dl>"
      
      + '<p><b>Signs on the bus, and where those trips end:</b></p><ul></ul><p><a target="_blank" rel="noopener">IndyGo route page</a></p><button type="button">Show all routes</button>';
    r.signs.forEach(function(s){
      var li = document.createElement("li"), b = document.createElement("b");
      b.textContent = s[0];
      li.appendChild(b); li.appendChild(document.createTextNode(": ends at " + s[1] + " (" + s[2] + " weekday trips)"));
      info.querySelector("ul").appendChild(li);
    });
    info.querySelector("h3").textContent = "Route " + r.id + ": " + r.name;
    info.querySelector("a").href = r.url;
    info.querySelector("button").onclick = function(){ pick(""); };
    map.fitBounds(r.line.getBounds(), {padding: [30, 30]});
  }
  sel.onchange = function(){ pick(sel.value); };
  Array.prototype.forEach.call(document.querySelectorAll("#trhud input"), function(box, i){
    box.onchange = function(){ shown[i] = box.checked; pick(""); };
  });
  pick("");
})();
(function(){
  function sortable(id, means, textCols){
    var table = document.querySelector("#" + id + " table");
    if (!table) return;
    var body = table.tBodies[0], heads = Array.prototype.slice.call(table.tHead.rows[0].cells);
    function value(row, i){ var t = row.cells[i].textContent; return t.charAt(0) === "u" ? 0.5 : parseFloat(t.replace(/[$,]/g, "")); }  // "under 1%"
    heads.forEach(function(th, i){
      var b = document.createElement("button"), arrow = document.createElement("span");
      th.setAttribute("data-tip", means[i]); b.setAttribute("aria-description", means[i]);
      b.type = "button"; b.textContent = th.textContent; arrow.setAttribute("aria-hidden", "true");
      b.appendChild(arrow); th.textContent = ""; th.appendChild(b);
      b.onclick = function(){
        // names and district numbers start low to high, figures start high to low
        var now = th.getAttribute("aria-sort"), up = now ? now === "descending" : i < textCols;
        var text = id === "trpeers" && i < textCols;
        var rows = Array.prototype.slice.call(body.rows);
        rows.sort(function(x, y){
          var d = text ? x.cells[i].textContent.localeCompare(y.cells[i].textContent) : value(x, i) - value(y, i);
          return (up ? 1 : -1) * d || x.cells[0].textContent.localeCompare(y.cells[0].textContent, undefined, {numeric: true});
        });
        rows.forEach(function(r){ body.appendChild(r); });
        heads.forEach(function(h){ h.removeAttribute("aria-sort"); h.querySelector("span").textContent = ""; });
        th.setAttribute("aria-sort", up ? "ascending" : "descending");
        arrow.textContent = up ? " \\u25b2" : " \\u25bc";
      };
    });
  }
  sortable("trdist", [
    "The City-County Council district number.",
    "Share of the district\\'s residents who live within a quarter mile, in a straight line, of a stop where a bus comes every 15 minutes or better, weekdays 7 a.m. to 7 p.m.",
    "Share of the district\\'s residents who live within a quarter mile, in a straight line, of any bus stop, however seldom the bus comes.",
    "Share of the district\\'s workers who told the Census they usually take public transit to work. A survey estimate with a wide margin of error."], 1);
  sortable("trpeers", [
    "The city the agency is based in.",
    "The main bus agency there.",
    "Boardings on buses and trains in the year. A trip with a transfer counts twice. Paratransit and vanpools are left out.",
    "People living in the area the agency says it serves.",
    "Boardings divided by service area residents.",
    "Boardings divided by everyone in the urban area, including places the agency may not serve.",
    "Hours buses and trains were in service, divided by service area residents.",
    "Boardings for each hour a bus or train was in service.",
    "Operating expenses divided by boardings. Building and buying vehicles are not included."], 2);
})();
</script>"""
# One source, three pages, as on /tif: each <section> carries data-page, and a page keeps only its own.
TR_PAGES = [("ridership", "", "Ridership", "Indianapolis Bus Ridership", "IndyGo boardings since 2002, miles of service, and boardings by route."),
            ("map", "map", "Route map", "Indianapolis Bus Route Map", "IndyGo's current routes: where they go, how often they come, their hours and the signs on the bus."),
            ("districts", "districts", "Council districts", "Indianapolis Bus Service by Council District", "How many residents of each City-County Council district live near an IndyGo bus stop, and how often the bus comes."),
            ("cities", "other-cities", "Other cities", "Indianapolis Bus Service Compared With Other Cities", "IndyGo's ridership, service and cost next to agencies in urban areas of a similar size."),
            ("studies", "studies", "Studies", "Studies of Indianapolis Transit", "What published studies comparing transit between places say about Indianapolis.")]
_tric = {}
for _file, _name, _key in (("public-works-icons.py", "bus", "ridership"), ("traffic-icons.py", "highway", "map"), ("census-icons.py", "people", "districts"), ("desktop-icons.py", "binoculars", "cities"), ("desktop-icons.py", "readme", "studies")):
    _s = _ilu.spec_from_file_location("tr_" + _key, SRC / _file); _mm = _ilu.module_from_spec(_s); _s.loader.exec_module(_mm)
    _tric[_key] = (_mm.all_icons(18)[_name], _mm.all_icons(32)[_name])
_trnext = {"ridership": ("Ridership", "Boardings since 2002, miles of service and boardings by route."),
           "map": ("Route map", "Where each route goes, how often it comes and what the sign on the bus says."),
           "districts": ("Council districts", "Who lives near a stop in each district, in a table you can sort."),
           "cities": ("Other cities", "IndyGo next to bus agencies in places of a similar size."),
           "studies": ("Studies", "What published studies say about Indianapolis transit, with links.")}
for key, sub, tab, title, desc in TR_PAGES:
    tabs = SUBNAV_CSS + '<nav class="subnav" aria-label="Bus service pages">' + "".join(
        f'<a href="/transit{"/" + u if u else ""}"{" aria-current=" + chr(34) + "page" + chr(34) if k == key else ""}>{_tric[k][0]}{t}</a>' for k, u, t, *_ in TR_PAGES) + "</nav>"
    more = '<h2>More on bus service</h2><div class="nextpages">' + "".join(
        f'<a class="card" href="/transit{"/" + u if u else ""}">{_tric[k][1]}<h3>{_trnext[k][0]}</h3><p>{_trnext[k][1]}</p></a>' for k, u, *_ in TR_PAGES if k != key) + "</div>"
    pg = re.sub(r'<section data-page="(?!' + key + r'")[^"]*">.*?</section>\n*', "", tr_body, flags=re.S).replace("__TABS__", tabs) + more
    path = "/transit" + ("/" + sub if sub else "")
    tr_page = (head(title, desc) + pd_css + wait_css + (leaflet_css if key == "map" else "") + tr_css + "</head>\n<body>\n"
               + bar("transit") + notice(path, TRANSIT_UPDATED) + '<main class="doc">' + pg + "</main>" + foot(TRANSIT_UPDATED) + "\n"
               + (leaflet_js if key == "map" else "") + tr_js + "\n</body>\n</html>\n")
    out_dir = ROOT / "transit" / sub if sub else ROOT / "transit"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(theme(tr_page, '<main class="doc"', "Bus Service"))
(ROOT / "transit" / "data.json").write_text(json.dumps(dict(tr, ridership=th, routeRidership=trr, otherCities=trp), indent=1))

# ---------- Traffic tickets and warnings (/police/traffic-tickets) ----------
# Data: _src/police-data/citations.json (fetch_citations.py downloads the rows, citations.py counts them).
tk = json.loads((SRC / "police-data" / "citations.json").read_text())
_i = tk["years"].index(tk["last"])
_tot = tk["byYear"][_i]["all"]
assert sum(x["all"] for x in tk["districts"]) + tk["unplaced"]["all"] == _tot == sum(x["all"] for x in tk["race"]), "tickets: counts don't add up"
assert tk["reasons"][0]["name"] == "Speeding", "tickets: the page says speeding is the most common reason"
_black = next(x for x in tk["race"] if x["name"] == "Black")
_pct = lambda a, b: f"{100 * a / b:.0f}%" if b else "—"
_pop = {"White": "White", "Black": "Black", "Asian": "Asian"}
_through = _day(tk["latest"]).split(",")[0]
_ylab = [str(y) if y <= tk["last"] else f"{y}, to {_through}" for y in tk["years"]]
_tf = {
    "LATEST": _day(tk["latest"]), "FETCHED": _day(tk["fetched"]), "LAST": str(tk["last"]), "LATEST_YEAR": str(tk["years"][-1]),
    "ACS": tk["acs"].replace("-", "–"), "LAYER": "https://gis.indy.gov/server/rest/services/IMPD/IMPD_Public_Data/MapServer/2",
    "ALL_NOW": _n(_tot), "TICKETS_NOW": _n(tk["byYear"][_i]["tickets"]), "WARNINGS_NOW": _n(tk["byYear"][_i]["warnings"]),
    "SPEED_SHARE": _pct(tk["reasons"][0]["counts"][_i], _tot),
    "BLACK_SHARE": _pct(_black["all"], _tot), "BLACK_POP": _pct(tk["countyRace"]["Black"], 1),
    "YEARS": _table(("Year", "Tickets", "Warnings only", "Total"), [(l, _n(y["tickets"]), _n(y["warnings"]), _n(y["all"])) for l, y in zip(_ylab, tk["byYear"])]),
    "REASONS": _table(("Reason", *_ylab), [(r["name"], *map(_n, r["counts"])) for r in tk["reasons"]]),
    "RACE": _table(("Driver's race, as recorded", "Tickets and warnings", "Share", "Share of county residents", "Ended in a warning only"),
                   [(x["name"], _n(x["all"]), _pct(x["all"], _tot), _pct(tk["countyRace"][x["name"]], 1) if x["name"] in _pop else "—",
                     _pct(x["warnings"], x["all"]) if x["all"] >= 100 else "—") for x in tk["race"]]),
    "DISTRICTS": _table(("District", "Tickets", "Warnings only", "Share that were warnings", "Share for speeding"),
                        [(f'{x["n"]}{" *" if x["cities"] else ""}', _n(x["tickets"]), _n(x["warnings"]), _pct(x["warnings"], x["all"]), _pct(x["speeding"], x["all"])) for x in tk["districts"]]),
    "UNPLACED": _n(tk["unplaced"]["all"]),
}
tk_body = re.sub(r"__([A-Z0-9_]+?)__", lambda m: _tf[m.group(1)], (SRC / "police-tickets.html").read_text())
tk_page = (head("Indianapolis Traffic Tickets and Warnings", "What IMPD ticketed and warned drivers for, by year, race and City-County Council district, with the limits of the records stated.")
           + pd_css + wait_css + "</head>\n<body>\n" + bar("police-tickets") + notice("/police/traffic-tickets", "December 10, 2026") + '<main class="doc">' + tk_body + "</main>" + foot("December 10, 2026") + "\n</body>\n</html>\n")
(ROOT / "police" / "traffic-tickets").mkdir(exist_ok=True)
(ROOT / "police" / "traffic-tickets" / "index.html").write_text(theme(tk_page, '<main class="doc"', "Traffic Tickets"))
(ROOT / "police" / "traffic-tickets.json").write_text((SRC / "police-data" / "citations.json").read_text())

# ---------- Crime by district (/police/crime) ----------
# Data: _src/police-data/crime.json (fetch_crime.py downloads the incidents, crime.py counts and checks them).
cr = json.loads((SRC / "police-data" / "crime.json").read_text())
_first, _last = str(cr["years"][0]), str(cr["years"][-1])
for g in ("violent", "property"):
    for i in range(len(cr["years"])):
        assert sum(x[g][i] for x in cr["districts"]) + cr["unplaced"][g][i] == cr["totals"][g][i] == sum(k["counts"][i] for k in cr["kinds"] if k["group"] == g), "crime: counts don't add up"
assert len(cr["districts"]) == 25
def _chg(a, b, words=False):
    p = 100 * (b - a) / a
    if words:
        return f"{'down' if p < 0 else 'up'} {abs(p):.0f}%"
    return "0%" if round(p) == 0 else f"{'+' if p > 0 else '−'}{abs(p):.0f}%"
_rate = lambda x, g: 1000 * x[g][-1] / x["pop"]
_alone = [x for x in cr["districts"] if not x["cities"]]
def _crow(x):
    cells = [f'{x["n"]}{" *" if x["cities"] else ""}']
    for g in ("violent", "property"):
        cells += [_n(x[g][-1]), "—" if x["cities"] else f"{_rate(x, g):.1f}", _chg(x[g][0], x[g][-1]) if x[g][0] >= 30 else "—"]
    return tuple(cells)
_cf = {
    "FIRST": _first, "LAST": _last, "FETCHED": _day(cr["fetched"]), "ACS": cr["acs"].replace("-", "–"),
    "INCIDENTS": "https://gis.indy.gov/server/rest/services/IMPD/IMPD_NIBRS_Public/MapServer/2",
    "POINTS": "https://gis.indy.gov/server/rest/services/IMPD/IMPD_Public_Data/MapServer/1",
    "SUMMARY": "https://gis.indy.gov/server/rest/services/IMPD/IMPD_NIBRS_Public/MapServer/0",
    "RAPE_NOW": _n(cr["rape"][-1]),
    "DISTRICTS": _table(("District", "Violent reports", "Violent per 1,000", "Violent change", "Property reports", "Property per 1,000", "Property change"),
                        [_crow(x) for x in cr["districts"]]),
    "KINDS": _table(("Kind", *map(str, cr["years"]), f"Change from {_first}", f"City's summary, {_last}"),
                    [(f'{k["name"]} · {k["group"]}', *map(_n, k["counts"]), _chg(k["counts"][0], k["counts"][-1]), _n(k["summary"][-1])) for k in cr["kinds"]]
                    + [("Rape · citywide only, not in totals", *map(_n, cr["rape"]), _chg(cr["rape"][0], cr["rape"][-1]), "—")]),
    "UNPLACED_V": _n(cr["unplaced"]["violent"][-1]), "UNPLACED_P": _n(cr["unplaced"]["property"][-1]),
    "IMPD_NOW": _n(cr["impd"][-1]),
    "ROBBERY": _n(next(k for k in cr["kinds"] if k["name"] == "Robbery")["counts"][-1]),
}
for g, p in (("violent", "V"), ("property", "P")):
    lo, hi = min(_alone, key=lambda x: _rate(x, g)), max(_alone, key=lambda x: _rate(x, g))
    _cf.update({f"{p}_NOW": _n(cr["totals"][g][-1]), f"{p}_CHG": _chg(cr["totals"][g][0], cr["totals"][g][-1], True),
                f"{p}_LO": f"{_rate(lo, g):.1f}", f"{p}_LO_D": str(lo["n"]), f"{p}_HI": f"{_rate(hi, g):.1f}", f"{p}_HI_D": str(hi["n"])})
cr_body = re.sub(r"__([A-Z0-9_]+?)__", lambda m: _cf[m.group(1)], (SRC / "police-crime.html").read_text())
cr_page = (head("Reported Crime by Indianapolis Council District", "IMPD violent and property crime reports by City-County Council district, with rates per resident and the gaps in the records stated.")
           + pd_css + wait_css + "</head>\n<body>\n" + bar("police-crime") + notice("/police/crime", "December 8, 2026") + '<main class="doc">' + cr_body + "</main>" + foot("December 8, 2026") + "\n</body>\n</html>\n")
(ROOT / "police" / "crime").mkdir(exist_ok=True)
(ROOT / "police" / "crime" / "index.html").write_text(theme(cr_page, '<main class="doc"', "Crime by District"))
(ROOT / "police" / "crime.json").write_text((SRC / "police-data" / "crime.json").read_text())

# ---------- Cases cleared (/police/clearance) ----------
# Data: _src/police-data/clearance.json (clearance.py there, from the same download as the crime page).
cl = json.loads((SRC / "police-data" / "clearance.json").read_text())
_done = lambda t: _pct(t["arrest"] + t["exceptional"], t["reports"])
_bykind = {k["name"]: k["years"] for k in cl["kinds"]}
for k, c in zip(cl["kinds"], cr["kinds"]):
    assert [t["reports"] for t in k["years"]] == c["counts"], "clearance: counts differ from the crime page"
for t in [t for k in cl["kinds"] for t in k["years"]]:
    assert t["arrest"] + t["exceptional"] + t["warrant"] + t["open"] == t["reports"], "clearance: outcomes don't add up"
def _lrow(x, c):
    cells = [f'{x["n"]}{" *" if c["cities"] else ""}']
    for g in ("violent", "property"):
        cells += [_n(x[g]["reports"]), _done(x[g]) if x[g]["reports"] >= 30 else "—"]
    return tuple(cells)
_lf = {
    "FIRST": _first, "LAST": _last, "FETCHED": _day(cl["fetched"]), "INCIDENTS": _cf["INCIDENTS"], "POINTS": _cf["POINTS"],
    "V_PCT": _done(cl["groups"]["violent"][-1]), "P_PCT": _done(cl["groups"]["property"][-1]),
    "P_OPEN": _pct(cl["groups"]["property"][-1]["open"], cl["groups"]["property"][-1]["reports"]),
    "HOM": _done(_bykind["Homicide"][-1]), "ASSAULT": _done(_bykind["Aggravated assault"][-1]), "ROB": _done(_bykind["Robbery"][-1]),
    "BURG": _done(_bykind["Burglary"][-1]), "MVT": _done(_bykind["Motor vehicle theft"][-1]), "HOM_FIRST": _done(_bykind["Homicide"][0]),
    "KINDS": _table(("Kind", "Reports", "Arrest", "Exceptional means", "Cleared, share", "Warrant filed", "Still open"),
                    [(k["name"], _n(t["reports"]), _n(t["arrest"]), _n(t["exceptional"]), _done(t), _n(t["warrant"]), _n(t["open"]))
                     for k in cl["kinds"] + [{"name": "Rape (not in totals)", "years": cl["rape"]}] for t in [k["years"][-1]]]),
    "YEARS": _table(("Kind", *map(str, cl["years"])), [(k["name"], *map(_done, k["years"])) for k in cl["kinds"] + [{"name": "Rape (not in totals)", "years": cl["rape"]}]]),
    "DISTRICTS": _table(("District", "Violent reports", "Violent cleared", "Property reports", "Property cleared"),
                        [_lrow(x, c) for x, c in zip(cl["districts"], cr["districts"])]),
    "SHOP": _done(cl["shoplifting"]), "ROB_OPEN": _n(_bykind["Robbery"][-1]["open"]),
}
cl_body = re.sub(r"__([A-Z0-9_]+?)__", lambda m: _lf[m.group(1)], (SRC / "police-clearance.html").read_text())
cl_page = (head("How Many Indianapolis Crime Cases Are Cleared", "Share of IMPD violent and property crime reports marked cleared, by kind, year and council district, with the limits of the records stated.")
           + pd_css + wait_css + "</head>\n<body>\n" + bar("police-clearance") + notice("/police/clearance", "December 8, 2026") + '<main class="doc">' + cl_body + "</main>" + foot("December 8, 2026") + "\n</body>\n</html>\n")
(ROOT / "police" / "clearance").mkdir(exist_ok=True)
(ROOT / "police" / "clearance" / "index.html").write_text(theme(cl_page, '<main class="doc"', "Cases Cleared"))
(ROOT / "police" / "clearance.json").write_text((SRC / "police-data" / "clearance.json").read_text())

# ---------- Use of force by district (/police/force-by-district) ----------
# Data: _src/police-data/force.json (fetch_force.py downloads and places the reports, force.py counts them).
fo = json.loads((SRC / "police-data" / "force.json").read_text())
assert sum(x["cases"] for x in fo["districts"]) + fo["unplaced"]["cases"] == fo["total"]["cases"] == sum(fo["total"]["years"]), "force: counts don't add up"
_per_res = lambda x: 1000 * x["cases"] / len(fo["years"]) / x["pop"]
_per_call = lambda x: 1000 * x["years"][-1] / x["calls"]
def _frow(x):
    return (f'{x["n"]}{" *" if x["cities"] else ""}', *map(_n, x["years"]), "—" if x["cities"] else f"{_per_res(x):.1f}",
            f"{_per_call(x):.1f}" if x["years"][-1] >= 30 else "—", _pct(x["injured"], x["cases"]) if x["cases"] >= 30 else "—")
_res = [x for x in fo["districts"] if not x["cities"] and x["cases"] >= 30]
_cal = [x for x in fo["districts"] if not x["cities"] and x["years"][-1] >= 30]
_top = max(_res, key=_per_res)
_of = {
    "FIRST": str(fo["years"][0]), "LAST": str(fo["years"][-1]), "FETCHED": _day(fo["fetched"]), "ACS": fo["acs"].replace("-", "–"),
    "FEED": "https://gis.indy.gov/server/rest/services/IMPD/IMPD_UseOfForce_Public/MapServer/0",
    "CASES": _n(fo["total"]["cases"]), "INJ": _pct(fo["total"]["injured"], fo["total"]["cases"]), "LAST_CASES": _n(fo["total"]["years"][-1]),
    "DISTRICTS": _table(("District", *(f"{y} cases" for y in fo["years"]), "Yearly average per 1,000 residents", f"{fo['years'][-1]} per 1,000 resident calls", "Cases with an injury"),
                        [_frow(x) for x in fo["districts"]]),
    "UNPLACED": _n(fo["unplaced"]["cases"]), "UNPLACED_PCT": _pct(fo["unplaced"]["cases"], fo["total"]["cases"]),
    "FD_ONLY": _n(fo["otherCodes"]["fd"]), "K9_ONLY": _n(fo["otherCodes"]["k9"]), "TOP_D": str(_top["n"]), "TOP_SHARE": f"{100 * _top['topThree']:.0f}%",
}
for p, rows_, rate in (("R", _res, _per_res), ("C", _cal, _per_call)):
    lo, hi = min(rows_, key=rate), max(rows_, key=rate)
    _of.update({f"{p}_LO": f"{rate(lo):.1f}", f"{p}_LO_D": str(lo["n"]), f"{p}_HI": f"{rate(hi):.1f}", f"{p}_HI_D": str(hi["n"])})
fo_body = re.sub(r"__([A-Z0-9_]+?)__", lambda m: _of[m.group(1)], (SRC / "police-force.html").read_text())
fo_page = (head("Police Use of Force by Indianapolis Council District", "IMPD use of force cases by City-County Council district, per resident and per call, with the limits of the records stated.")
           + pd_css + wait_css + "</head>\n<body>\n" + bar("police-force") + notice("/police/force-by-district", PD_UPDATED) + '<main class="doc">' + fo_body + "</main>" + foot(PD_UPDATED) + "\n</body>\n</html>\n")
(ROOT / "police" / "force-by-district").mkdir(exist_ok=True)
(ROOT / "police" / "force-by-district" / "index.html").write_text(theme(fo_page, '<main class="doc"', "Force by District"))
(ROOT / "police" / "force-by-district.json").write_text((SRC / "police-data" / "force.json").read_text())

# ---------- Police overview (/police) ----------
# Boxes with one headline and one small chart each, reusing what the police pages computed above.
_pics = _ilu.spec_from_file_location("police_icons", SRC / "police-icons.py"); _pol = _ilu.module_from_spec(_pics); _pics.loader.exec_module(_pol)
def _cols(items, label, every=1, tip="", fmt=str, mark=(), missing="too few calls"):
    """Column chart in plain HTML. items: (name, value or None). Values are printed over the columns named in mark."""
    top = max(v for _, v in items if v is not None)
    cols = "".join(
        f'<div class="col" data-d="{k}" title="{tip}{k}: {fmt(v) if v is not None else missing}">'
        f'<span>{fmt(v) if v is not None and k in mark else ""}</span><i style="height:{100 * (v or 0) / top:.1f}%"></i>'
        f'<em>{k if i % every == 0 else ""}</em></div>' for i, (k, v) in enumerate(items))
    return f'<div class="cols" role="img" aria-label="{html.escape(label)}">{cols}</div>'
_urg = [(str(x["n"]), x["urgent"]["median"] if x["urgent"]["timed"] >= _MIN_TIMED else None) for x in rt["districts"]]
_seen = [v for _, v in _urg if v is not None]
_years3 = lambda g: [(str(y), v) for y, v in zip(cr["years"], cr["totals"][g])]
_ov_data = {"year": _cf["LAST"], "all": {"urgent": _rf["U_MED"] + " min", "clv": _lf["V_PCT"]}, "d": {}}
for _x, _c, _l, _f in zip(rt["districts"], cr["districts"], cl["districts"], fo["districts"]):
    assert _x["n"] == _c["n"] == _l["n"] == _f["n"], "police overview: district order differs"
    _ov_data["d"][str(_x["n"])] = {
        "cities": " and ".join(_c["cities"]), "urgent": _min(_x["urgent"]["median"]) if _x["urgent"]["timed"] >= _MIN_TIMED else "",
        "violent": _n(_c["violent"][-1]), "property": _n(_c["property"][-1]),
        "vrate": "" if _c["cities"] else f'{1000 * _c["violent"][-1] / _c["pop"]:.1f}', "prate": "" if _c["cities"] else f'{1000 * _c["property"][-1] / _c["pop"]:.1f}',
        "clv": _done(_l["violent"]) if _l["violent"]["reports"] >= 30 else "too few", "force": _n(_f["years"][-1])}
_v0, _v1 = cr["totals"]["violent"][0], cr["totals"]["violent"][-1]
_kindshare = [(k["name"], round(100 * (k["years"][-1]["arrest"] + k["years"][-1]["exceptional"]) / k["years"][-1]["reports"])) for k in cl["kinds"]]
_ov = {
    "OPTIONS": "".join(f'<option value="{n}">District {n}</option>' for n in range(1, 26)),
    "B27": _ff["B27"], "SHARE": _ff["SHARE"], "FIRST": _cf["FIRST"], "LAST": _cf["LAST"], "V_CHG_NUM": _chg(_v0, _v1),
    "RT_YEAR": _rf["YEAR"], "U_MED": _rf["U_MED"], "U_P90": _rf["U_P90"], "U_NOARR": _rf["U_NOARR"], "PEOPLE": _fill["FORCE_RECENT"],
    "SHOOT": _fill["SHOOT_FILES"], "COMP": _fill["COMP_TOTAL"], "DISC": _fill["DISC_TOTAL"],
    "NOBAR": ", ".join(k for k, v in _urg if v is None),
    "CHART_response": _cols(_urg, f"Median minutes to arrive on urgent calls by council district, from {min(_seen)} to {max(_seen)}.", tip="District ", fmt=_min,
                            mark={k for k, v in _urg if v in (min(_seen), max(_seen))}),
    "CHART_violent": _cols(_years3("violent"), "Violent crime reports by year.", fmt=_n, mark={str(y) for y in cr["years"]}),
    "CHART_property": _cols(_years3("property"), "Property crime reports by year.", fmt=_n, mark={str(y) for y in cr["years"]}),
    "CHART_cleared": _hb(sorted(_kindshare, key=lambda x: -x[1]), top=100, fmt=lambda v: f"{v}%"),
    "CHART_force": _hb(_rec["types"][:4]),
    "CHART_staff": _cols([(str(y), v) for y, v in zip(fd["fte"]["years"], fd["fte"]["police"])], "Full-time-equivalent police employees by year.", every=3, fmt=_n,
                         mark={str(fd["fte"]["years"][0]), str(fd["fte"]["years"][-1])}),
    "CHART_discipline": _hb(_pdis["actions"]),
    "DATA": json.dumps(_ov_data),
    **{f"I_{k}": v for k, v in _pol.all_icons(28).items()},
}
assert _of["FIRST"] == _cf["FIRST"] and _of["LAST"] == _cf["LAST"] == _lf["LAST"], "police overview: pages cover different years"
ov_body = re.sub(r"__([A-Za-z0-9_]+?)__", lambda m: _ov[m.group(1)], (SRC / "police-overview.html").read_text())
ov_css = """<style>
main.doc{max-width:1000px}
.doc .lede{font-size:18px}
.doc .pick{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;margin:18px 0 10px}.pick label{font-weight:700}
.pick select{font:inherit;padding:6px 10px;border:1px solid var(--ink);border-radius:6px;background:var(--surface);color:var(--ink)}
.mine,.card{border:1px solid var(--ink);border-radius:8px;background:var(--surface);box-shadow:2px 2px 0 rgba(23,36,79,.45);padding:14px 16px}
.doc .mh{font-family:var(--display);font-size:22px;margin:0 0 6px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr));gap:16px;margin:20px 0}
.card{display:flex;flex-direction:column;min-width:0}.card.wide{grid-column:1/-1}
.card .ch{display:flex;gap:10px;align-items:center}.ch .px{flex:none}.doc .card h2{font-size:20px;margin:0;border:0;padding:0}
.doc .big{font-family:var(--display);font-size:38px;line-height:1.1;margin:12px 0 4px}.big span{display:block;font-family:var(--body);font-size:14px}
.doc .card p{margin-block:6px;max-width:none}.card .sub{font-size:15px}.doc .card .ct{font-size:13px;font-weight:700;margin-top:12px}
.doc .limit{font-size:12.5px;color:var(--ink-2)}.doc .card .limit{border-top:1px dotted var(--ink);padding-top:8px;margin-top:auto}
.doc .card .go{display:flex;flex-wrap:wrap;gap:6px 16px;font-weight:700;font-size:14px}
.cols{display:flex;align-items:flex-end;gap:1px;height:120px;margin:22px 0 22px;border-bottom:1px solid var(--ink)}
.col{position:relative;flex:1;height:100%;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;min-width:0}
.col i{display:block;width:100%;max-width:44px;background:#257de0;border-radius:4px 4px 0 0}.col.on i{background:#17244f}
.col span{font-size:11px;white-space:nowrap;font-variant-numeric:tabular-nums}.col em{position:absolute;top:100%;font-style:normal;font-size:10.5px;white-space:nowrap}
.col.on em{font-weight:800}
@media(max-width:600px){.card.wide .col em{writing-mode:vertical-rl;transform:rotate(180deg);margin-top:3px}}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.doc ul.mini{list-style:none;padding:0;margin:8px 0}.mini li{display:grid;grid-template-columns:1fr auto;gap:1px 8px;font-size:13.5px;margin:7px 0}
.mini b{font-variant-numeric:tabular-nums}.mini i{grid-column:1/-1;display:block;height:9px;min-width:2px;background:#257de0;border-radius:0 4px 4px 0}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:12px}
.doc .tiles p{margin:4px 0;font-size:13px}.tiles b{display:block;font-family:var(--display);font-size:28px;line-height:1.15}
</style>"""
ov_page = (head("Indianapolis Police From the City's Records", "Charts on IMPD response times, crime reports, cases cleared, use of force, budget and discipline, with a lookup by council district.")
           + pd_css + ov_css + "</head>\n<body>\n" + bar("police") + notice("/police", "December 8, 2026") + '<main class="doc">' + ov_body + "</main>" + foot("December 8, 2026") + "\n</body>\n</html>\n")
(ROOT / "police" / "index.html").write_text(theme(ov_page, '<main class="doc"', "Police Overview"))

# ---------- Cities with their own police (/police/other-cities) ----------
ct = json.loads((SRC / "police-data" / "cities.json").read_text())
_CITIES = ["Beech Grove", "Lawrence", "Speedway"]
_ALL = _CITIES + ["IMPD"]
_ag, _yrs = ct["agencies"], ct["years"]
_per = lambda k, kind: f'{1000 * _ag[k]["offenses"][kind]["reports"][-1] / _ag[k]["population"][-1]:.1f}'
_share = lambda k, kind, i=-1: _pct(_ag[k]["offenses"][kind]["cleared"][i], _ag[k]["offenses"][kind]["reports"][i])
_mil = lambda v: f"${v / 1e6:.1f} million"
def _tbl(head_row, rows):
    return ('<div style="overflow-x:auto"><table><thead><tr>' + "".join(f'<th{" class=num" if i else ""}>{h}</th>' for i, h in enumerate(head_row)) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f'<td{" class=num" if i else ""}>{c}</td>' for i, c in enumerate(r)) + "</tr>" for r in rows) + "</tbody></table></div>")
def _crime_table(kind):
    return _tbl(["Police"] + [str(y) for y in _yrs] + [f"Per 1,000, {_yrs[-1]}"], [[k] + [_n(v) for v in _ag[k]["offenses"][kind]["reports"]] + [_per(k, kind)] for k in _ALL])
_kinds = [("Homicide", "HOM"), ("Rape", "RPE"), ("Robbery", "ROB"), ("Aggravated assault", "ASS"), ("Burglary", "BUR"), ("Theft", "LAR"), ("Vehicle theft", "MVT")]
_staff_rows = []
for _k in _CITIES:
    _off, _civ, _pop = _ag[_k]["staff"]["Officers"][-1], _ag[_k]["staff"]["Civilians"][-1], _ag[_k]["population"][-1]
    _sp, _pay = ct["spend"][_k][-1], ct["spend"][_k + " salaries and benefits"][-1]
    _staff_rows.append([_k, _n(_pop), "not reported" if _off is None else _n(_off), "not reported" if _civ is None else _n(_civ),
                        _mil(_sp), f"${_sp / _pop:,.0f}", _pct(_pay, _sp)])
_where = {c: [str(x["n"]) for x in rt["districts"] if c in x["cities"]] for c in _CITIES + ["Southport"]}
_ctf = {
    "FIRST": str(_yrs[0]), "LAST": str(_yrs[-1]), "FETCHED": _day(ct["fetched"]["fbi"]),
    **{f"R_{a}": _per(k, "V") for a, k in zip(["BG", "LA", "SP", "IMPD"], _ALL)},
    **{f"C_{a}": _share(k, "V") for a, k in zip(["BG", "LA", "SP", "IMPD"], _ALL)},
    **{f"S_{a}": _mil(ct["spend"][k][-1]) for a, k in zip(["BG", "LA", "SP"], _CITIES)},
    "WHERE": "".join(f'<li><b>{c}</b>: part of district{"s" if len(d) > 1 else ""} {", ".join(d)}</li>' for c, d in _where.items()),
    "T_violent": _crime_table("V"), "T_property": _crime_table("P"),
    "T_kinds": _tbl(["Kind"] + _ALL, [[label] + [_n(_ag[k]["offenses"][o]["reports"][-1]) for k in _ALL] for label, o in _kinds]),
    "T_cleared": "".join(f"<h3>{title}</h3>" + _tbl(["Police"] + [str(y) for y in _yrs],
        [[k] + [f'{_share(k, kind, i)} <small>({_n(_ag[k]["offenses"][kind]["cleared"][i])} of {_n(_ag[k]["offenses"][kind]["reports"][i])})</small>' for i in range(len(_yrs))] for k in _ALL])
        for title, kind in (("Violent", "V"), ("Property", "P"))),
    "T_staff": _tbl(["City", "Residents", f"Officers, {_yrs[-1]}", "Civilian staff", f"Police spending, {_yrs[-1]}", "Per resident", "Share for pay and benefits"], _staff_rows),
    "BG_BUDGET": ' Beech Grove\'s police budget is also on <a href="/beech-grove-budget">the Beech Grove budget page</a>.',
    "CHECK": ", ".join(f'<a href="https://cde.ucr.cjis.gov/LATEST/summarized/agency/{_ag[k]["ori"]}/V?from=01-{_yrs[-1]}&amp;to=12-{_yrs[-1]}">{k}</a>' for k in _ALL),
}
law = json.loads((SRC / "police-data" / "lawrence-review.json").read_text())
assert law["years"] == _yrs, "Lawrence review covers different years"
assert all(own > fbi for _, o, v in law["crime"] for own, fbi in zip(v, _ag["Lawrence"]["offenses"][o]["reports"])), "Lawrence review is no longer higher than FBI everywhere: reword the page"
_ctf["T_lawrence"] = _tbl(["Crime"] + [f"{y}: Lawrence / FBI" for y in _yrs],
    [[label] + [f'{_n(own)} / {_n(fbi)}' for own, fbi in zip(v, _ag["Lawrence"]["offenses"][o]["reports"])] for label, o, v in law["crime"]])
_ctf["T_calls"] = _tbl(["Calls received"] + [str(y) for y in _yrs],
    [["911"] + [_n(v) for v in law["calls911"]], ["Non-emergency"] + [_n(v) for v in law["callsNonEmergency"]]])
_l25 = law["year2025"]
_ctf.update({"LAW_URL": law["url"], "LAW_DISPATCHED": _n(_l25["dispatched"]), "LAW_REPORTS": _n(_l25["reports"]), "LAW_STOPS": _n(_l25["trafficStops"]),
             "LAW_SOLVED": f'{_l25["homicidesSolved"][0]} of {_l25["homicidesSolved"][1]}'})
# the same cards and charts as the overview
def _hbr(rows, fmt):
    top = max(v for _, v in rows)
    return '<ul class="mini">' + "".join(f'<li{" class=ref" if k == "IMPD" else ""}><span>{k}</span><b>{fmt(v)}</b><i style="width:{100 * v / top:.1f}%"></i></li>' for k, v in rows) + "</ul>"
_years_cols = lambda values, label: _cols([(str(y), v) for y, v in zip(_yrs, values)], label, fmt=_n, mark={str(y) for y in _yrs})
_icons28 = _pol.all_icons(28)
def _town(k):
    d, a = _where[k], _ag[k]
    v, off = a["offenses"]["V"], a["staff"]["Officers"][-1]
    return (f'<section class="card"><div class="ch">{_icons28["cities"]}<h3>{k}</h3></div>'
            f'<p class="where">{_n(a["population"][-1])} residents · council district{"s" if len(d) > 1 else ""} {", ".join(d)}</p><div class="tiles two">'
            f'<p><b>{_per(k, "V")}</b>violent reports per 1,000 (IMPD {_per("IMPD", "V")})</p>'
            f'<p><b>{_share(k, "V")}</b>of violent cleared ({_n(v["cleared"][-1])} of {_n(v["reports"][-1])})</p>'
            f'<p><b>${ct["spend"][k][-1] / 1e6:.1f}M</b>police spending</p>'
            + (f'<p><b>{_n(off)}</b>officers</p>' if off is not None else '<p><b class="none">—</b>officers not reported to the FBI</p>')
            + f'</div><p class="ct">Violent crime reports</p>{_years_cols(v["reports"], f"{k} violent crime reports by year.")}<p class="go"><a href="/police/{k.lower().replace(" ", "-")}">{k} in full →</a></p></section>')
_rate = lambda kind: _hbr([(k, float(_per(k, kind))) for k in _ALL], lambda x: f"{x:.1f}")
_clr = lambda kind: _hbr([(k, round(100 * _ag[k]["offenses"][kind]["cleared"][-1] / _ag[k]["offenses"][kind]["reports"][-1])) for k in _ALL], lambda x: f"{x}%")
_ctf.update({
    "TOWNS": "".join(_town(k) for k in _CITIES), "SOUTHPORT": ", ".join(_where["Southport"]),
    "B_vrate": _rate("V"), "B_prate": _rate("P"), "B_vclr": _clr("V"), "B_pclr": _clr("P"),
    "B_spend": _hbr([(k, round(ct["spend"][k][-1] / _ag[k]["population"][-1])) for k in _CITIES], lambda x: f"${x:,}"),
    "VERSUS": "".join(f'<div><p class="ct">{label.split(" (")[0]}</p>' + _hbr([("Lawrence", v[-1]), ("FBI", _ag["Lawrence"]["offenses"][o]["reports"][-1])], _n) + "</div>" for label, o, v in law["crime"]),
    "C_911": _years_cols(law["calls911"], "Lawrence 911 calls by year."), "C_nonem": _years_cols(law["callsNonEmergency"], "Lawrence non-emergency calls by year."),
    **{f"I_{k}": v for k, v in _icons28.items()},
})
ct_css = """<style>
.towns{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,270px),1fr));gap:16px;margin:20px 0}
.doc .card h3{font-size:20px;margin:0}.doc .card .where{font-size:12.5px;color:var(--ink-2);margin:6px 0}
.tiles.two{grid-template-columns:1fr 1fr}.tiles b.none{color:var(--ink-2)}
.towns .cols{height:84px;margin-bottom:20px}
.mini li.ref i{background:#9aa3b8}.versus .mini li:last-child i{background:#9aa3b8}
.versus{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:4px 20px}
.doc details{border:1px solid var(--ink);border-radius:8px;background:var(--surface);padding:8px 14px;margin:8px 0}.doc summary{cursor:pointer;font-weight:700}
</style>"""
ct_body = re.sub(r"__([A-Za-z0-9_]+?)__", lambda m: _ctf[m.group(1)], (SRC / "police-cities.html").read_text())
ct_page = (head("Police in Beech Grove, Lawrence and Speedway", "Reported crime, cases cleared, officers and police spending in the Marion County cities with their own police.")
           + pd_css + wait_css + ov_css + ct_css + "</head>\n<body>\n" + bar("police-cities") + notice("/police/other-cities", PD_UPDATED) + '<main class="doc">' + ct_body + "</main>" + foot(PD_UPDATED) + "\n</body>\n</html>\n")
(ROOT / "police" / "other-cities").mkdir(exist_ok=True)
(ROOT / "police" / "other-cities" / "index.html").write_text(theme(ct_page, '<main class="doc"', "Other Police Departments"))
(ROOT / "police" / "other-cities.json").write_text(json.dumps({**ct, "lawrenceReview": law}, indent=1))

# ---------- Sheriff (/police/sheriff) ----------
sh = json.loads((SRC / "police-data" / "sheriff.json").read_text())
_book27 = f'{sh["sources"]["book2027"]["url"]}'
_big = [r for r in sh["funds2027"][:3]]
_shf = {
    "Y0": str(sh["years"][0]), "Y1": str(sh["years"][-1]), "SPENT": _mil(sh["actual"][-1]), "ADOPTED": _mil(sh["adopted2025"]),
    "REVISED": _mil(sh["revised2025"]), "B27": _mil(sh["budget2027"]), "BOOK27": _book27,
    "C_spent": _cols([(str(y), v) for y, v in zip(sh["years"], sh["actual"])], "Sheriff spending by year.", fmt=lambda v: f"${v / 1e6:.0f}M", mark={str(y) for y in sh["years"]}),
    "B_funds": _hb(_big + [["Everything else", sh["budget2027"] - sum(v for _, v in _big)]], fmt=lambda v: f"${v / 1e6:.1f}M"),
    "B_spend": _hb(sh["spend2027"], fmt=lambda v: f"${v / 1e6:.1f}M"),
    "MED": _mil(dict(sh["funds2027"])["Sheriff's Med Care for Inmates"]),
    "MIRROR": "https://mirrorindy.org/indianapolis-marion-county-jail-reached-capacity-no-longer-hold-for-ice-beyond-48-hours/",
    "WFYI": "https://www.wfyi.org/statewide/2026-09-22/2026-voter-guide-marion-county-sheriff",
    **{f"I_{k}": v for k, v in _icons28.items()},
}
sh_body = re.sub(r"__([A-Za-z0-9_]+?)__", lambda m: _shf[m.group(1)], (SRC / "police-sheriff.html").read_text())
sh_page = (head("The Marion County Sheriff: Jail, Courts and Budget", "What the Marion County Sheriff's Office does, what it spends and what is known about the county jail.")
           + pd_css + wait_css + ov_css + ct_css + "<style>.big5 p{border:1px solid var(--ink);border-radius:8px;background:var(--surface);padding:10px 12px}.cards .cols em{font-size:10px}@media(max-width:600px){.cards .col:not(:first-child):not(:last-child) span{visibility:hidden}}</style></head>\n<body>\n"
           + bar("police-sheriff") + notice("/police/sheriff", "December 7, 2026") + '<main class="doc">' + sh_body + "</main>" + foot("December 7, 2026") + "\n</body>\n</html>\n")
(ROOT / "police" / "sheriff").mkdir(exist_ok=True)
(ROOT / "police" / "sheriff" / "index.html").write_text(theme(sh_page, '<main class="doc"', "Sheriff"))
(ROOT / "police" / "sheriff.json").write_text((SRC / "police-data" / "sheriff.json").read_text())

# ---------- Ask for police records (/police/records-request) ----------
_rt = json.loads((SRC / "police-data" / "response.json").read_text())
_ask = {"IC": "https://iga.in.gov/laws/2026/ic/titles/5#5-14-3", "YEAR": str(_rt["year"]),
        "NOARR": _n(_rt["quality"]["noArrival"]), "KEPT": _n(_rt["quality"]["kept"]),
        **{f"I_{k}": v for k, v in _icons28.items()}}
ask_body = re.sub(r"__([A-Za-z0-9_]+?)__", lambda m: _ask[m.group(1)], (SRC / "police-request.html").read_text())
ask_css = ("<style>.doc .cards h2{font-size:17px}.letter pre{white-space:pre-wrap;border:1px solid var(--ink);border-radius:8px;background:var(--surface);padding:14px;font-size:13px;line-height:1.5}"
           ".letter button{font:inherit;font-weight:600;padding:6px 14px;border:1px solid var(--ink);border-radius:6px;background:var(--surface);color:var(--ink);cursor:pointer}"
           "details span{display:block;font-size:13px;color:var(--muted)}details li{margin-bottom:8px}table th[scope=row]{text-align:left;vertical-align:top;width:11em}table td{white-space:normal;text-align:left}@media(max-width:600px){table th[scope=row],table th[scope=row]+td{display:block;width:auto;border:0;padding-left:0;padding-right:0}table tr{display:block;border-bottom:1px solid var(--axis);padding-bottom:6px}}</style>")
ask_page = (head("How to Ask for Police Records in Indianapolis", "Where to send an Indiana public records request to police and the sheriff, what to expect, and what to ask for.")
            + pd_css + wait_css + ov_css + ct_css + ask_css + "</head>\n<body>\n"
            + bar("police-ask") + notice("/police/records-request", "December 7, 2026") + '<main class="doc">' + ask_body + "</main>" + foot("December 7, 2026") + "\n</body>\n</html>\n")
(ROOT / "police" / "records-request").mkdir(exist_ok=True)
(ROOT / "police" / "records-request" / "index.html").write_text(theme(ask_page, '<main class="doc"', "Ask for records"))

# ---------- Police data inconsistencies (/police/data-inconsistencies) ----------
# Counts reused from the other police pages' data. News figures are typed here from the two WFYI stories the page cites.
_yi = pd["years"].index
_dyr = [(str(y) if y < 2026 else "2026, partial", i) for i, y in enumerate(pd["years"])]
_news = {2018: 4, 2022: 10, 2023: 18, 2024: 17, 2025: 8}
_months_t = dict(_pf["months"])
_disc = _pdis["cases"][:_yi(2025) + 1]
assert all(_pk["noFinding"][_yi(y)][0] == _pk["noFinding"][_yi(y)][1] for y in (2025, 2026)), "concerns page: a recent complaint now has a finding"
assert all(ois["files"][_yi(y)] == v for y, v in _news.items()), "concerns page: the yearly files no longer match the news figures"
_q = rt["quality"]
_con = {
    "FETCHED": _day(pd["fetched"]), "C2018": _n(_pk["complaints"][_yi(2018)]), "C2019": _n(_pk["complaints"][_yi(2019)]), "C2020": _n(_pk["complaints"][_yi(2020)]),
    "COMPLAINTS": _table(("Year of event", "Formal", "Informal", "All complaints"), [(l, _n(_pk["bySource"]["Formal"][i]), _n(_pk["bySource"]["Informal"][i]), _n(_pk["complaints"][i])) for l, i in _dyr]),
    "NOFINDING": _table(("Year of event", "Allegations", "With no finding"), [(l, _n(_pk["noFinding"][i][1]), f'{_n(_pk["noFinding"][i][0])} ({_pct(*_pk["noFinding"][i])})') for l, i in _dyr]),
    "SHOOTINGS": _table(("Year", "City's yearly files", "Newer feed", "Older table"), [(l, _n(ois["files"][i]), "—" if ois["feed"][i] is None else _n(ois["feed"][i]), _n(_ps["incidents"][i])) for l, i in _dyr]),
    "OTHER15": str(ois["otherYear"]["2015"]),
    "BLANK": _n(dict(_ps["dispositions"])["Blank"]), "SHOOT_TOTAL": _n(_ps["total"]),
    "FORCE": _table(("Year", "Older table", "Newer feed"), [(f"{y}" if y < 2026 else "2026, partial", _n(t), _n(u)) for y, u, t in zip(*(pd["feed"][k] for k in ("years", "uof", "table")))]),
    "DEC22": _n(_months_t["2022-12"]), "JAN23": _n(_months_t["2023-01"]), "FORCE_ROWS": _n(pd["rows"]["force"]),
    "NOARR": _n(_q["noArrival"]), "KEPT": _n(_q["kept"]), "YEAR": str(rt["year"]), "NOARR_PCT": _pct(_q["noArrival"], _q["kept"]),
    "ZERO": _n(rt["officerZero"][0]), "OFFICER": _n(rt["officerZero"][1]), "MISMATCH": _pct(*rt["districtFieldMismatch"]),
    "HOM": _lf["HOM_FIRST"], "RAPE": _n(cr["rape"][-1]),
    "DISC": _n(_pdis["total"]), "DISC_LO": _n(min(_disc)), "DISC_HI": _n(max(_disc)),
}
assert _lf["FIRST"] == "2023" and cr["summaryRepeats"] == [2023, 2024, 2025], "concerns page: homicide or repeated-month line is out of date"
con_body = re.sub(r"__([A-Z0-9_]+?)__", lambda m: _con[m.group(1)], (SRC / "police-concerns.html").read_text())
con_page = (head("Inconsistencies in Indianapolis Police Data", "Anomalies, gaps and mismatches in the city's police records, to check before drawing conclusions.")
            + pd_css + "</head>\n<body>\n" + bar("police-concerns") + notice("/police/data-inconsistencies", "December 8, 2026") + '<main class="doc">' + con_body + "</main>" + foot("December 8, 2026") + "\n</body>\n</html>\n")
(ROOT / "police" / "data-inconsistencies").mkdir(exist_ok=True)
(ROOT / "police" / "data-inconsistencies" / "index.html").write_text(theme(con_page, '<main class="doc"', "Data inconsistencies"))

# ---------- Budget pages: one sub-menu across /budget, /budget/vs-actual, /budget/annual-report, /budget/contribute ----------
BUDGET_PAGES = [("budget", "/budget", "Budget explorer", "money"), ("budget-vs", "/budget/vs-actual", "Budget vs. actual", "ledger"),
                ("budget-audit", "/budget/annual-report", "Audited finances", "badge"), ("budget-contribute", "/budget/contribute", "Help improve this", "contribute")]
_bicons = _di.all_icons(18)
def budget_subnav(current):
    cur = ' aria-current="page"'
    links = "".join(f'<a href="{h}"{cur if k == current else ""}>{_bicons[i]}{t}</a>' for k, h, t, i in BUDGET_PAGES)
    return f'{SUBNAV_CSS}<nav class="subnav" aria-label="Budget explorer pages">{links}</nav>'

# the police pages' tabs, with their own pixel icons
POLICE_PAGES = [("overview", "/police", "Overview"), ("records", "/police/records", "Records"), ("funding", "/police/funding", "Funding"),
                ("response", "/police/response-times", "Response times"), ("crime", "/police/crime", "Crime"),
                ("tickets", "/police/traffic-tickets", "Traffic tickets"),
                ("cleared", "/police/clearance", "Cases cleared"), ("force", "/police/force-by-district", "Force by district"), ("cities", "/police/other-cities", "Other cities"), ("sheriff", "/police/sheriff", "Sheriff"),
                ("concerns", "/police/data-inconsistencies", "Data inconsistencies"),
                ("ask", "/police/records-request", "Ask for records")]
def police_subnav(current):
    cur, ics = ' aria-current="page"', _pol.all_icons(18)
    links = "".join(f'<a href="{h}"{cur if k == current else ""}>{ics[k]}{t}</a>' for k, h, t in POLICE_PAGES)
    return f'{SUBNAV_CSS}<nav class="subnav" style="margin-bottom:18px" aria-label="Police pages">{links}</nav>'
for _key, _href, _ in POLICE_PAGES:
    _p = ROOT / _href.strip("/") / "index.html"
    _t = _p.read_text()
    assert f"<!--PNAV:{_key}-->" in _t, f"{_href}: no tab marker"
    _p.write_text(_t.replace(f"<!--PNAV:{_key}-->", police_subnav(_key)))

# ---------- One page per city with its own police (/police/beech-grove, /lawrence, /speedway) ----------
hist = json.loads((SRC / "police-data" / "city-history.json").read_text())
CITY_UPDATED = "December 7, 2026"
_slug = lambda k: k.lower().replace(" ", "-")
def city_links(current=None):
    cur = ' aria-current="page"'
    items = [("All three compared", "/police/other-cities", None)] + [(k, f"/police/{_slug(k)}", k) for k in _CITIES]
    return ('<nav class="subnav towns-nav" aria-label="City police pages">'
            + "".join(f'<a href="{h}"{cur if k == current else ""}>{t}</a>' for t, h, k in items) + "</nav>")
_city_css = "<style>.subnav.towns-nav{margin:-8px 0 18px}.big5 p{border:1px solid var(--ink);border-radius:8px;background:var(--surface);padding:10px 12px}.cards .cols em{font-size:10px}@media(max-width:600px){.cards .col:not(:first-child):not(:last-child) span{visibility:hidden}}</style>"
def _series(c, values, label, fmt=_n, missing="not reported"):
    names = [str(y) for y in c["years"]]
    return _cols(list(zip(names, values)), label, fmt=fmt, mark=set(names), missing=missing)
for _k in _CITIES:
    _c, _off = hist["cities"][_k], hist["cities"][_k]["offenses"]
    _last, _pop = hist["end"], _c["population"][-1]
    assert _c["years"][-1] == _yrs[-1] and _off["V"]["reports"][-1] == _ag[_k]["offenses"]["V"]["reports"][-1], "city history and comparison differ"
    _d = _where[_k]
    _o = _c["officers"][-1]
    _tiles = (f'<p><b>{_per(_k, "V")}</b>violent reports per 1,000 residents, {_last} (IMPD {_per("IMPD", "V")})</p>'
              f'<p><b>{_per(_k, "P")}</b>property reports per 1,000 (IMPD {_per("IMPD", "P")})</p>'
              f'<p><b>{_share(_k, "V")}</b>of violent offenses cleared ({_n(_off["V"]["cleared"][-1])} of {_n(_off["V"]["reports"][-1])})</p>'
              f'<p><b>${_c["spend"][-1] / 1e6:.1f}M</b>police spending, ${_c["spend"][-1] / _pop:,.0f} a resident</p>'
              + (f'<p><b>{_n(_o)}</b>sworn officers</p>' if _o is not None else '<p><b>—</b>officers not reported to the FBI</p>'))
    _kind = lambda group: _hb(sorted([(label, _off[o]["reports"][-1]) for label, o in group], key=lambda r: -r[1]))
    _prop = [("Burglary", "BUR"), ("Theft", "LAR"), ("Vehicle theft", "MVT")]
    _arson = _off["P"]["reports"][-1] - sum(_off[o]["reports"][-1] for _, o in _prop)
    assert _arson >= 0
    _pct_series = lambda kind: _series(_c, [round(100 * a / b) for a, b in zip(_off[kind]["cleared"], _off[kind]["reports"])], f"{_k} share of {kind} offenses cleared by year.", fmt=lambda v: f"{v}%")
    _extra, _missing, _caution = "", [], ""
    _officer_chart = (_series(_c, _c["officers"], f"{_k} sworn officers by year.") + '<p class="limit">A gap means the department reported no count to the FBI that year.</p>'
                      if any(v is not None for v in _c["officers"]) else '<p>Beech Grove reported no officer counts to the FBI for these years.</p>')
    if _k == "Beech Grove":
        _missing.append("<li>The years before " + str(_c["years"][0]) + " are left out because 2018 and 2019 appear to be only partly reported.</li>")
        _missing.append('<li>No statistics were found on <a href="https://www.beechgrove.com/beech-grove-police-department">the department\'s own page</a>.</li>')
        _extra = '<h2 id="budget">The budget</h2><p>The police budget, line by line, is on <a href="/beech-grove-budget">the Beech Grove budget page</a>.</p>'
    if _k == "Speedway":
        _caution = " Speedway joined the FBI's current reporting system in June 2019. Earlier years were counted under the older one, so do not read a change across 2019 as a change in crime."
        _missing.append("<li>The town's website could not be read for this page, so the department may publish figures that are not here.</li>")
    if _k == "Lawrence":
        _extra = ('<h2 id="own">What Lawrence publishes itself</h2><p>The department\'s <a href="' + law["url"] + '">review of ' + str(_last) + '</a> gives higher crime counts than the FBI holds, '
                  'in every year and crime compared, for reasons neither explains.</p><div class="cards">'
                  f'<section class="card wide"><div class="ch">{_icons28["records"]}<h3>Lawrence\'s count and the FBI\'s, {_last}</h3></div><div class="versus">{_ctf["VERSUS"]}</div></section>'
                  f'<section class="card"><div class="ch">{_icons28["response"]}<h3>911 calls</h3></div>{_ctf["C_911"]}</section>'
                  f'<section class="card"><div class="ch">{_icons28["response"]}<h3>Non-emergency calls</h3></div>{_ctf["C_nonem"]}</section></div>'
                  '<p class="src">Source: Lawrence Police Department, Review of ' + str(_last) + ', pages 3 to 5. <a href="/police/other-cities#lawrence">More from the review</a>.</p>')
    _fill_city = {
        "CITY": _k, "SLUG": _slug(_k), "RESIDENTS": _n(_pop), "PLURAL": "s" if len(_d) > 1 else "", "DISTRICTS": ", ".join(_d),
        "FIRST": str(_c["years"][0]), "LAST": str(_last), "TILES": _tiles, "ORI": _c["ori"], "CAUTION": _caution,
        "SMALL": "Counts this small can swing a lot by chance from one year to the next." if _k != "Lawrence" else "In a city this size, a few cases can move a year noticeably.",
        "C_V": _series(_c, _off["V"]["reports"], f"{_k} violent offenses by year."), "C_P": _series(_c, _off["P"]["reports"], f"{_k} property offenses by year."),
        "B_V": _kind([("Homicide", "HOM"), ("Rape", "RPE"), ("Robbery", "ROB"), ("Aggravated assault", "ASS")]),
        "B_P": _hb(sorted([(label, _off[o]["reports"][-1]) for label, o in _prop] + [("Arson", _arson)], key=lambda r: -r[1])),
        "CL_V": _pct_series("V"), "CL_P": _pct_series("P"),
        "C_spend": _series(_c, _c["spend"], f"{_k} police spending by year.", fmt=lambda v: f"${v / 1e6:.1f}M"),
        "C_officers": _officer_chart, "EXTRA": _extra, "MISSING": "\n".join(_missing),
        "DLINKS": ", ".join(f'<a href="/police/?district={n}">district {n}</a>' for n in _d),
        **{f"I_{k}": v for k, v in _icons28.items()},
    }
    _body = police_subnav("cities") + city_links(_k) + re.sub(r"__([A-Za-z0-9_]+?)__", lambda m: _fill_city[m.group(1)], (SRC / "police-city.html").read_text())
    _page = (head(f"{_k} Police: Crime, Cases Cleared and Spending", f"{_k}, Indiana police: reported crime, cases cleared, officers and spending over time.")
             + pd_css + wait_css + ov_css + ct_css + _city_css + "</head>\n<body>\n" + bar(f"police-{_slug(_k)}") + notice(f"/police/{_slug(_k)}", CITY_UPDATED)
             + '<main class="doc">' + _body + "</main>" + foot(CITY_UPDATED) + "\n</body>\n</html>\n")
    (ROOT / "police" / _slug(_k)).mkdir(exist_ok=True)
    (ROOT / "police" / _slug(_k) / "index.html").write_text(theme(_page, '<main class="doc"', f"{_k} Police"))
    (ROOT / "police" / f"{_slug(_k)}.json").write_text(json.dumps({"city": _k, "fetched": hist["fetched"], **_c}, indent=1))
# the same city links on the comparison page
_p = ROOT / "police" / "other-cities" / "index.html"
_t = _p.read_text()
assert _t.count("<h1>Police in Beech Grove") == 1
_p.write_text(_t.replace("<h1>Police in Beech Grove", _city_css + city_links() + "<h1>Police in Beech Grove"))

def budget_subpage(src, path, key, title, desc, updated, subs, data=None):
    """Build one of the budget sub-pages from _src, in the Beech Grove page's shape, with the shared sub-menu."""
    pg = (SRC / src).read_text()
    pg = pg.replace("/*BUDGET_CSS*/", (SRC / "budget.html").read_text().split("<style>", 1)[1].split("</style>", 1)[0])
    for k, v in subs.items():
        pg = pg.replace(k, v)
    pg = re.sub(r"<title>.*?</title>", "", pg, count=1)
    pg = re.sub(r'<link rel="preconnect"[^>]*>\s*<link rel="stylesheet" href="https://fonts.googleapis.com[^>]*>', "", pg, count=1)
    pg = pg.replace("padding-inline:16px;padding-block:28px 56px", "padding-inline:16px;padding-block:0 56px")
    pg = "<style>" + pg.split("<style>", 1)[1]
    pg = pg.replace("<header>", '<div class="wrap" style="padding-top:20px">\n' + budget_subnav(key) + "\n<header>", 1)
    if '<div class="tip" id="tip" hidden></div>' in pg:
        pg = pg.replace('<div class="tip" id="tip" hidden></div>', foot(updated) + '\n</div>\n<div class="tip" id="tip" hidden></div>', 1)
    else:
        pg = pg.rstrip() + "\n" + foot(updated) + "\n</div>\n"
    html_out = (head(title, desc) + "<style>" + pg.split("<style>", 1)[1].split("</style>", 1)[0] + "</style>\n</head>\n<body>\n"
                + bar(key) + notice(path, updated) + pg.split("</style>", 1)[1] + "\n</body>\n</html>\n")
    out = ROOT / path.strip("/")
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(theme(html_out, '<div class="wrap"', "City Budget"))
    if data is not None:
        (out / "data.json").write_text(data)

# every "ask for it" link must land on an item of the request page
_asks = set(re.findall(r'id="(ask-[a-z]+)"', (ROOT / "police" / "records-request" / "index.html").read_text()))
for _p in (ROOT / "police").rglob("index.html"):
    _bad = set(re.findall(r'/police/records-request#(ask-[a-z]+)', _p.read_text())) - _asks
    assert not _bad, f"{_p}: no such request item {_bad}"

# ---------- Budget page ----------
b = (SRC / "budget.html").read_text()
title_m = re.search(r"<title>.*?</title>", b)
b = b.replace(title_m.group(0), "")
b = re.sub(r'<link rel="preconnect"[^>]*>\s*<link rel="stylesheet" href="https://fonts.googleapis.com[^>]*>', "", b, count=1)
b = b.replace("padding-inline:16px;padding-block:28px 56px", "padding-inline:16px;padding-block:0 56px")
# Footer first: it goes before the page's own script, and the site bar added next has scripts of its own
b = re.sub(r"(<script>)", foot(BUDGET_UPDATED) + r"\n\1", b, count=1)
b = b.replace('<div class="wrap">', bar("budget") + notice("/budget", BUDGET_UPDATED) + '<div class="wrap" style="padding-top:20px">' + budget_subnav("budget"), 1)
budget = (head("Indianapolis Budget Explorer", "Nine years of Indianapolis and Marion County spending and a clickable breakdown of all 35 departments in the 2027 adopted budget.")
          + b.split("<style>", 1)[0] + "<style>" + b.split("<style>", 1)[1].split("</style>", 1)[0] + "</style>\n</head>\n<body>\n"
          + b.split("</style>", 1)[1] + "\n</body>\n</html>\n")
(ROOT / "budget" / "index.html").write_text(theme(budget, '<div class="wrap"', "City Budget"))

# ---------- Beech Grove budget page ----------
# Data: _src/beech-grove-data/data.json (from make_data.py, parsed from the city's own Form 1/Form 2 PDFs),
# embedded inline. The shared stylesheet is lifted from the Indianapolis budget page so the two stay in step.
BG_UPDATED = "December 7, 2026"
bg = (SRC / "beech-grove.html").read_text()
bg = bg.replace("/*BUDGET_CSS*/", (SRC / "budget.html").read_text().split("<style>", 1)[1].split("</style>", 1)[0])
bg = bg.replace("__BG_DATA__", (SRC / "beech-grove-data" / "data.json").read_text()).replace("__BG_HIST__", (SRC / "beech-grove-data" / "history.json").read_text())
# police results for the same year, from the data behind /police/other-cities
_bgv, _bgp = _ag["Beech Grove"]["offenses"]["V"], _ag["Beech Grove"]["offenses"]["P"]
_bg_police = (f'<p>Spending booked to the police department: <b>{_mil(ct["spend"]["Beech Grove"][-1])}</b>. This is money spent, as filed with the state, not the adopted budget above, and some police costs may be booked elsewhere.</p>'
              + _tbl(["Offenses"] + [str(y) for y in _yrs],
                     [["Violent reported"] + [_n(v) for v in _bgv["reports"]], ["Violent cleared"] + [_n(v) for v in _bgv["cleared"]],
                      ["Property reported"] + [_n(v) for v in _bgp["reports"]], ["Property cleared"] + [_n(v) for v in _bgp["cleared"]]])
              + '<p class="note">Counts are small, so year to year changes can be chance. Cleared means closed by arrest or exceptional means in that year, not a conviction. These figures do not show what any budget line achieved. '
              + 'Sources: <a href="https://cde.ucr.cjis.gov/">FBI Crime Data Explorer</a> and <a href="https://gateway.ifionline.org/public/download.aspx">Indiana Gateway</a>. '
              + '<a href="/police/beech-grove">Longer history</a> · <a href="/police/other-cities">Compare with Lawrence, Speedway and IMPD</a>.</p>')
bg = bg.replace("__BGP_YEAR__", f"{_yrs[0]} to {_yrs[-1]}").replace("__BGP__", '<style>@media(max-width:600px){#police-report th,#police-report td{padding-inline:5px;font-size:13px}}</style>' + _bg_police)
bg = re.sub(r"<title>.*?</title>", "", bg, count=1)
bg = re.sub(r'<link rel="preconnect"[^>]*>\s*<link rel="stylesheet" href="https://fonts.googleapis.com[^>]*>', "", bg, count=1)
bg = bg.replace("padding-inline:16px;padding-block:28px 56px", "padding-inline:16px;padding-block:0 56px")
bg = "<style>" + bg.split("<style>", 1)[1]
bg = bg.replace("<header>", '<div class="wrap" style="padding-top:28px">\n<header>', 1)
bg = bg.replace('<div class="tip" id="tip" hidden></div>', foot(BG_UPDATED) + '\n</div>\n<div class="tip" id="tip" hidden></div>', 1)
bg_page = (head("Beech Grove Budget Explorer", "Beech Grove, Indiana's civil city budget, 2020 to 2027: spending by function, revenue by source, and every department and fund line by line.")
           + bg.split("<style>", 1)[0] + "<style>" + bg.split("<style>", 1)[1].split("</style>", 1)[0] + "</style>\n</head>\n<body>\n"
           + bar("bg") + notice("/beech-grove-budget", BG_UPDATED) + bg.split("</style>", 1)[1] + "\n</body>\n</html>\n")
(ROOT / "beech-grove-budget").mkdir(exist_ok=True)
(ROOT / "beech-grove-budget" / "index.html").write_text(theme(bg_page, '<div class="wrap"', "Beech Grove Budget"))

# ---------- Budget sub-pages ----------
# /budget/annual-report: the city's 2025 audited annual financial report. Data: _src/city-finance-data/data.json, from
# parse_acfr.py, which checks every table against its printed totals. /budget/vs-actual: proposed vs. adopted vs. actual
# spending. Data: _src/budget-vs-actual-data/data.json, from parse_books.py (the city's budget books, checked the same way).
CF_UPDATED = "December 1, 2026"
CF_ACFR = "https://us-east-1-indy.graphassets.com/ActDBC5rvRWeCZlNNnLrDz/cmqz9gufm2d0s07lil6trn2it"
CF_PAFR = "https://us-east-1-indy.graphassets.com/ActDBC5rvRWeCZlNNnLrDz/cmrcb1n710hz507ljjqcvakxe"
cf_json = (SRC / "city-finance-data" / "data.json").read_text()
budget_subpage("city-finances.html", "/budget/annual-report", "budget-audit", "Indianapolis City Finances, 2016 to 2025",
               "Ten years of the City of Indianapolis's audited finances: revenue, spending, savings, debt, pensions, the property tax base and city staff, from the city's 2025 annual financial report.",
               CF_UPDATED, {"__CF_DATA__": cf_json, "__ACFR__": CF_ACFR, "__PAFR__": CF_PAFR}, cf_json)
bva_json = (SRC / "budget-vs-actual-data" / "data.json").read_text()
budget_subpage("budget-vs-actual.html", "/budget/vs-actual", "budget-vs", "Indianapolis Budget vs. Actual Spending, 2017 to 2027",
               "What the mayor proposed, what the City-County Council adopted and what Indianapolis and Marion County actually spent, year by year and department by department.",
               CF_UPDATED, {"__BVA_DATA__": bva_json}, bva_json)
budget_subpage("budget-contribute.html", "/budget/contribute", "budget-contribute", "Help Improve the Budget Explorer",
               "Open tasks for anyone who wants to improve the Indianapolis budget pages: missing budget books, tables that disagree, and questions to research.",
               CF_UPDATED, {"__CORRECTION__": correction_url("/budget")})

# ---------- Marion County TIF page (/tif) ----------
# Data: _src/tif-data/data.json (from make_data.py, which checks the city's 2024 report against the state's Gateway figures),
# embedded inline. Styles are lifted from the Indianapolis budget page, as on the Beech Grove page.
TIF_UPDATED = "December 22, 2026"
tf = (SRC / "tif.html").read_text()
tf = tf.replace("/*BUDGET_CSS*/", (SRC / "budget.html").read_text().split("<style>", 1)[1].split("</style>", 1)[0])
tf = tf.replace("__TIF_DATA__", (SRC / "tif-data" / "data.json").read_text())
tf = re.sub(r"<title>.*?</title>", "", tf, count=1)
tf = re.sub(r'<link rel="preconnect"[^>]*>\s*<link rel="stylesheet" href="https://fonts.googleapis.com[^>]*>', "", tf, count=1)
tf = tf.replace("padding-inline:16px;padding-block:28px 56px", "padding-inline:16px;padding-block:0 56px")
pre, rest = tf.split("<style>", 1)
tf = "".join(re.findall(r'<link rel="stylesheet" href="https://cdnjs\.cloudflare\.com/[^>]*>\n?', pre)) + "<style>" + rest  # keep Leaflet's stylesheet
tf = tf.replace('<nav class="subnav"', '<div class="wrap" style="padding-top:20px">\n<nav class="subnav"', 1)
tf = tf.replace('<div class="tip" id="tip" hidden></div>', foot(TIF_UPDATED) + '\n</div>\n<div class="tip" id="tip" hidden></div>', 1)
# One source, four pages: each <header>/<section> carries data-page, and a page keeps only its own. The script
# runs in full on every page and skips elements that aren't there (see el() in tif.html).
TIF_PAGES = [("overview", "", "Marion County TIF Explorer", "Every tax increment financing district in Marion County, Indiana: which kinds work, which return less, and which are doing best, with a map and a scorecard."),
             ("money", "money", "TIF Money In and Out", "What Marion County's TIF districts capture, collect and spend, 2016 to 2025, district by district."),
             ("debt", "debt", "TIF Borrowing and Debt", "What Indianapolis has borrowed against its TIF districts since 1992, what it still owes, and whether each district can repay."),
             ("research", "research", "TIF Research and Limits", "What independent research on tax increment financing has found, what these records can't show, and a glossary."),
             ("findings", "findings", "TIF Findings (Draft)", "Draft: what became of every TIF bond the Indianapolis City-County Council approved from 2021 to 2025, and the city's own estimate of what schools and other governments give up."),
             ("contribute", "contribute", "Help Improve the TIF Explorer", "Open tasks for anyone who wants to improve the Marion County TIF Explorer: records to find, districts to map, questions to analyze, and how the data and code work.")]
for key, sub, title, desc in TIF_PAGES:
    pg = re.sub(r'<(section|header)\b[^>]*\bdata-page="(?!' + key + r'")[^"]*"[^>]*>.*?</\1>\n*', "", tf, flags=re.S)
    pg = pg.replace(f'data-p="{key}"', f'data-p="{key}" aria-current="page"', 1)
    path = "/tif" + ("/" + sub if sub else "")
    tif_page = (head(title, desc)
                + pg.split("<style>", 1)[0] + "<style>" + pg.split("<style>", 1)[1].split("</style>", 1)[0] + "</style>\n</head>\n<body>\n"
                + bar("tif" if key == "overview" else "tif-" + key) + notice(path, TIF_UPDATED) + pg.split("</style>", 1)[1] + "\n</body>\n</html>\n")
    out_dir = ROOT / "tif" / sub if sub else ROOT / "tif"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(theme(tif_page, '<div class="wrap"', "TIF Districts"))
# The CSVs (and boundary GeoJSON) the page is built from, so readers can download and check them (linked from the page's sources)
(ROOT / "tif" / "data").mkdir(exist_ok=True)
for f in sorted([*(SRC / "tif-data").glob("*.csv"), SRC / "tif-data" / "tif_boundaries.geojson"]):
    (ROOT / "tif" / "data" / f.name).write_bytes(f.read_bytes())

# ---------- Traffic safety pages (/traffic-safety) ----------
# Data: _src/traffic-data/ (built by _src/traffic-data/build.py, which checks its totals against the city's crash server):
# data.json has citywide and district totals, every fatal crash and the High Injury Network; d/<n>.json has every crash
# in one council district since 2023, loaded on the map page. Styles are the election map's, plus the page's own.
import shutil
TS_UPDATED = "December 22, 2026"
(ROOT / "traffic-safety" / "d").mkdir(parents=True, exist_ok=True)
for f in ("data.json", "walk.json", "decisions.json", "studies.json", "plan.json", "propel.json"):
    shutil.copyfile(SRC / "traffic-data" / f, ROOT / "traffic-safety" / f)
for f in (SRC / "traffic-data" / "d").glob("*.json"):
    shutil.copyfile(f, ROOT / "traffic-safety" / "d" / f.name)
_tspec = _ilu.spec_from_file_location("traffic_icons", SRC / "traffic-icons.py"); _ti = _ilu.module_from_spec(_tspec); _tspec.loader.exec_module(_ti)
_tsicons = _ti.all_icons(18)
tsrc = re.sub(r"<!--I:(\w+)-->", lambda m: _tsicons[m.group(1)], (SRC / "traffic.html").read_text())
tsrc = tsrc.replace("/*__LOCATE__*/", LOCATE_JS)
tsrc = tsrc.replace("/*DT_CSS*/", (SRC / "turnout-city.html").read_text().split("<style>", 1)[1].split("</style>", 1)[0])
# One source, ten pages, as on /tif: each <header>/<section> carries data-page, and a page keeps only its own.
TS_PAGES = [("overview", "", "ts", "Are Indianapolis Streets Getting Safer?", "Traffic deaths in Indianapolis every year since 2016, who was killed, and every City-County Council district, measured against the Council's goal of zero by 2035."),
            ("map", "map", "ts-map", "Indianapolis Crash Map", "Every traffic death IMPD has recorded since 2016, every crash since 2023 by council district, and what has happened within a quarter mile of any address."),
            ("streets", "streets", "ts-streets", "The Most Dangerous Streets in Indianapolis", "The 166 Marion County stretches on the regional planning agency's 2026 High Injury Network, ranked by crashes that killed or seriously injured someone from 2020 to 2025."),
            ("walk", "walking-biking", "ts-walk", "Walking and Biking in Indianapolis", "When and where people walking and biking have been killed on Indianapolis streets since 2016, and what was nearby: the most dangerous streets, bus stops, sidewalks and bike lanes."),
            ("decisions", "decisions", "ts-decisions", "Street Safety: Decisions and Money", "City-County Council votes on street safety, 131 neighborhood speed-limit cuts, federally funded safety projects, and the Department of Public Works budget."),
            ("plan", "plan", "ts-plan", "Indianapolis Vision Zero Action Plan: Where Each Step Stands", "All 83 action items in Indianapolis's Vision Zero Action Plan, adopted in December 2025, with the status the city reported for each in its 2025 annual report, and what the report says happened."),
            ("studies", "intersection-studies", "ts-studies", "2026 Intersection Safety Studies, Indianapolis Region", "The regional planning agency's 25 road safety audits from 2026, 13 of them in Marion County: what went wrong at each intersection, what the engineers recommended, and what it would cost."),
            ("propel", "interstates", "ts-propel", "Plans for the Interstates Through Indianapolis", "Five plans and projects for I-65, I-70 and I-465 in Marion County, including INDOT's ProPEL Indy study, the I-65 Safety and Efficiency widening and the Southeast Gateway cap proposal: what each seeks to do, who is behind it, what it costs, where it stands and which council districts it touches."),
            ("about", "about", "ts-about", "Indianapolis Crash Data: What It Shows and What It Doesn't", "Every measure in the city's crash records by year since 2016, where the records break, and questions for the city."),
            ("contribute", "contribute", "ts-contribute", "Help Improve the Traffic Safety Pages", "Open tasks for anyone who wants to improve the Indianapolis traffic safety pages: records to find, analysis to do, and how the data and code work.")]
for key, sub, navkey, title, desc in TS_PAGES:
    pg = re.sub(r'<(section|header)\b[^>]*\bdata-page="(?!' + key + r'")[^"]*"[^>]*>.*?</\1>\n*', "", tsrc, flags=re.S)
    pg = pg.replace(f'data-p="{key}"', f'data-p="{key}" aria-current="page"', 1)
    path = "/traffic-safety" + ("/" + sub if sub else "")
    ts_page = (head(title, desc) + pg.split("<main", 1)[0] + "</head>\n<body>\n" + bar(navkey) + notice(path, TS_UPDATED)
               + "<main" + pg.split("<main", 1)[1].replace("</main>", foot(TS_UPDATED) + "\n</main>", 1) + "\n</body>\n</html>\n")
    out_dir = ROOT / "traffic-safety" / sub if sub else ROOT / "traffic-safety"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(theme(ts_page, '<main class="dt', "Traffic Safety").replace('<main class="dt data-ps-title="Traffic Safety"', '<main data-ps-title="Traffic Safety" class="dt', 1))

# ---------- Public works pages (/public-works) ----------
# Data: _src/public-works-data/ (built by _src/public-works-data/build.py). Road projects load live through
# api/road-projects.js; projects.json is the fallback copy. Same one-source, many-pages pattern as /traffic-safety.
PW_UPDATED = "December 22, 2026"
PW_REPAIRS_UPDATED = "December 10, 2026"
def _potholes_html():
    """The pothole-record section of /public-works/repairs, from public-works-data/potholes.json (potholes.py)."""
    p = json.loads((SRC / "public-works-data" / "potholes.json").read_text())
    through = _day(p["latest"])
    body = "".join(f'<tr><td class="l">{y["year"]}{", to " + through.split(",")[0] if y["year"] == int(p["latest"][:4]) else ""}</td><td>{y["n"]:,}</td><td>{y["resolved"]:,}</td>'
                   f'<td>{y["median"]}</td><td>{y["p90"]}</td><td>{100 * y["within7"] / y["resolved"]:.0f}%</td></tr>' for y in p["years"])
    layer = "https://gis.indy.gov/server/rest/services/PotholeViewer/PotholeViewer_version2/MapServer/1"
    return f'''<section data-page="repairs">
  <h2>A second record: potholes since 2025</h2>
  <p>The city also keeps a separate pothole table with the time of each call and the time it was marked done, for 2025 as well as this year.</p>
  <div class="tbl-wrap"><table><thead><tr><th class="l">Year called in</th><th>Pothole records</th><th>Marked done</th><th>Median days</th><th>1 in 10 took at least</th><th>Done within a week</th></tr></thead><tbody>{body}</tbody></table></div>
  <p class="note">These don't match the request figures above exactly: this table has its own records and counts, and the city doesn't say how the two relate. Don't add them together. "Days" runs from the first call to the time marked done, for records marked done, so the newest year will rise as slower ones close. Records: <a href="{layer}" target="_blank" rel="noopener">City of Indianapolis pothole records</a>, downloaded {_day(p["fetched"])}.</p>
</section>'''
(ROOT / "public-works" / "p").mkdir(parents=True, exist_ok=True)
for f in ("data.json", "projects.json"):
    shutil.copyfile(SRC / "public-works-data" / f, ROOT / "public-works" / f)
for f in (SRC / "public-works-data" / "p").glob("*.json"):
    shutil.copyfile(f, ROOT / "public-works" / "p" / f.name)
_pspec = _ilu.spec_from_file_location("public_works_icons", SRC / "public-works-icons.py"); _pi = _ilu.module_from_spec(_pspec); _pspec.loader.exec_module(_pi)
_pwicons = _pi.all_icons(18)
psrc = re.sub(r"<!--I:(\w+)-->", lambda m: _pwicons[m.group(1)], (SRC / "public-works.html").read_text())
psrc = psrc.replace("/*__LOCATE__*/", LOCATE_JS)
psrc = psrc.replace("<!--POTHOLES-->", _potholes_html())
psrc = psrc.replace("/*DT_CSS*/", (SRC / "turnout-city.html").read_text().split("<style>", 1)[1].split("</style>", 1)[0])
PW_PAGES = [("overview", "", "pw", "Is Indianapolis Keeping Up With Its Streets?", "How much of Indianapolis's pavement gets repaved each year, how fast street repair requests are closed, and benchmarks from the city's own pavement study and other Indiana cities."),
            ("street", "my-street", "pw-street", "My Street: Paving, Potholes and Road Work", "Type an Indianapolis address to see when nearby streets were last repaved, repair requests reported nearby and whether they were closed, and road projects coming up."),
            ("repairs", "repairs", "pw-repairs", "Potholes and Street Repairs by Council District", "Every street and alley repair request to the Mayor's Action Center since August 2022, by council district: how many, how fast they were closed, and how many are still open."),
            ("paving", "paving", "pw-paving", "Street Paving by Council District", "When each Indianapolis council district's streets were last repaved, from DPW's pavement map, with every street on a map."),
            ("roads", "road-projects", "pw-roads", "Indianapolis Road Projects, Updated Hourly", "Every project in the city's road closure system, loaded fresh within the hour, with each city project's status in DPW's capital project tracker."),
            ("about", "about", "pw-about", "Indianapolis Street Data: What It Shows and What It Doesn't", "Where the paving, repair request and road project numbers come from, and what the city's records can and can't tell you."),
            ("contribute", "contribute", "pw-contribute", "Help Improve the Public Works Pages", "Open tasks for anyone who wants to improve the Indianapolis public works pages: records to find, analysis to do, and how the data and code work.")]
for key, sub, navkey, title, desc in PW_PAGES:
    pg = re.sub(r'<(section|header)\b[^>]*\bdata-page="(?!' + key + r'")[^"]*"[^>]*>.*?</\1>\n*', "", psrc, flags=re.S)
    pg = pg.replace(f'data-p="{key}"', f'data-p="{key}" aria-current="page"', 1)
    path = "/public-works" + ("/" + sub if sub else "")
    _upd = PW_REPAIRS_UPDATED if key == "repairs" else PW_UPDATED
    pw_page = (head(title, desc) + pg.split("<main", 1)[0] + "</head>\n<body>\n" + bar(navkey) + notice(path, _upd)
               + "<main" + pg.split("<main", 1)[1].replace("</main>", foot(_upd) + "\n</main>", 1) + "\n</body>\n</html>\n")
    out_dir = ROOT / "public-works" / sub if sub else ROOT / "public-works"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(theme(pw_page, '<main class="dt', "Public Works").replace('<main class="dt data-ps-title="Public Works"', '<main data-ps-title="Public Works" class="dt', 1))

# ---------- City contracts pages (/contracts) ----------
# Data: _src/contracts-data/ (built by _src/contracts-data/build.py from the city's public contract search).
CT_UPDATED = "December 22, 2026"
(ROOT / "contracts").mkdir(parents=True, exist_ok=True)
for f in ("data.json", "contracts.json"):
    shutil.copyfile(SRC / "contracts-data" / f, ROOT / "contracts" / f)
_cspec = _ilu.spec_from_file_location("contracts_icons", SRC / "contracts-icons.py"); _ci = _ilu.module_from_spec(_cspec); _cspec.loader.exec_module(_ci)
_cticons = _ci.all_icons(18)
csrc = re.sub(r"<!--I:(\w+)-->", lambda m: _cticons[m.group(1)], (SRC / "contracts.html").read_text())
csrc = csrc.replace("/*DT_CSS*/", (SRC / "turnout-city.html").read_text().split("<style>", 1)[1].split("</style>", 1)[0])
CT_PAGES = [("overview", "", "ct", "Who Gets Indianapolis City Contracts?", "Every contract and amendment Indianapolis and Marion County have posted since 2007, grouped by vendor and department, with links to the city's copy of each document."),
            ("vendors", "vendors", "ct-vendors", "Look Up an Indianapolis City Contractor", "Search any company or organization to see every contract it has with Indianapolis and Marion County since 2007, with each signed contract and amendment."),
            ("depts", "departments", "ct-depts", "Indianapolis City Contracts by Department", "Which vendors each Indianapolis and Marion County department contracts with most, what kinds of contracts it signs, and how that has changed since 2007."),
            ("amend", "amendments", "ct-amend", "Indianapolis City Contracts That Grew After Signing", "Contracts whose amounts went up through amendments: what each was first signed for, what it allows now, and the documents that show each step."),
            ("politics", "money-in-politics", "ct-politics", "Money in Indianapolis Politics: Where the Records Are", "Where to find campaign contributions to the officials who approve city contracts, and how this site will match donors to contractors once the data can be downloaded."),
            ("about", "about", "ct-about", "Indianapolis Contract Data: What It Shows and What It Doesn't", "Where the contract records come from, how contracts and amendments are counted, and what the records can and can't tell you."),
            ("contribute", "contribute", "ct-contribute", "Help Improve the City Contracts Pages", "Open tasks for anyone who wants to improve the Indianapolis city contracts pages: records to find, analysis to do, and how the data and code work.")]
for key, sub, navkey, title, desc in CT_PAGES:
    pg = re.sub(r'<(section|header)\b[^>]*\bdata-page="(?!' + key + r'")[^"]*"[^>]*>.*?</\1>\n*', "", csrc, flags=re.S)
    pg = pg.replace(f'data-p="{key}"', f'data-p="{key}" aria-current="page"', 1)
    path = "/contracts" + ("/" + sub if sub else "")
    ct_page = (head(title, desc) + pg.split("<main", 1)[0] + "</head>\n<body>\n" + bar(navkey) + notice(path, CT_UPDATED)
               + "<main" + pg.split("<main", 1)[1].replace("</main>", foot(CT_UPDATED) + "\n</main>", 1) + "\n</body>\n</html>\n")
    out_dir = ROOT / "contracts" / sub if sub else ROOT / "contracts"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(theme(ct_page, '<main class="dt', "City Contracts").replace('<main class="dt data-ps-title="City Contracts"', '<main data-ps-title="City Contracts" class="dt', 1))

# ---------- Census neighborhood profile pages (/census) ----------
# Data: _src/census-data/data.json (built by _src/census-data/build.py from ACS 5-year tract estimates).
CE_UPDATED = "December 22, 2026"
(ROOT / "census").mkdir(parents=True, exist_ok=True)
for f in ("data.json", "tracts.json"):
    shutil.copyfile(SRC / "census-data" / f, ROOT / "census" / f)
_cespec = _ilu.spec_from_file_location("census_icons", SRC / "census-icons.py"); _cei = _ilu.module_from_spec(_cespec); _cespec.loader.exec_module(_cei)
_ceicons = _cei.all_icons(18)
cesrc = re.sub(r"<!--I:(\w+)-->", lambda m: _ceicons[m.group(1)], (SRC / "census.html").read_text())
cesrc = cesrc.replace("/*__LOCATE__*/", LOCATE_JS)
cesrc = cesrc.replace("/*DT_CSS*/", (SRC / "turnout-city.html").read_text().split("<style>", 1)[1].split("</style>", 1)[0])
CE_PAGES = [("overview", "", "ce", "Who Lives in Each Indianapolis Council District?", "Census estimates for each Indianapolis City-County Council district next to Marion County: population, income, poverty, owners and renters, rent burden, ages, commuting, internet access, race and ethnicity, with margins of error."),
            ("tracts", "tracts", "ce-tracts", "Marion County Census Tract Map", "Census survey estimates for each of Marion County's 253 census tracts on a map: income, poverty, renters, ages, race and ethnicity, commuting and internet access, with margins of error."),
            ("about", "about", "ce-about", "Census Neighborhood Data: What It Shows and What It Doesn't", "Where the Indianapolis council district and census tract profiles come from, how tracts are split between districts, how margins of error are worked out, and what the figures can't tell you."),
            ("contribute", "contribute", "ce-contribute", "Help Improve the Census Neighborhood Pages", "Open tasks for anyone who wants to improve the Indianapolis council district and census tract profiles: data to add, analysis to do, and how the data and code work.")]
for key, sub, navkey, title, desc in CE_PAGES:
    pg = re.sub(r'<(section|header)\b[^>]*\bdata-page="(?!' + key + r'")[^"]*"[^>]*>.*?</\1>\n*', "", cesrc, flags=re.S)
    pg = pg.replace(f'data-p="{key}"', f'data-p="{key}" aria-current="page"', 1)
    path = "/census" + ("/" + sub if sub else "")
    ce_page = (head(title, desc) + pg.split("<main", 1)[0] + "</head>\n<body>\n" + bar(navkey) + notice(path, CE_UPDATED)
               + "<main" + pg.split("<main", 1)[1].replace("</main>", foot(CE_UPDATED) + "\n</main>", 1) + "\n</body>\n</html>\n")
    out_dir = ROOT / "census" / sub if sub else ROOT / "census"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(theme(ce_page, '<main class="dt', "Neighborhoods").replace('<main class="dt data-ps-title="Neighborhoods"', '<main data-ps-title="Neighborhoods" class="dt', 1))

# ---------- Housing: vacant and blighted homes (/housing) ----------
# Data: _src/housing-data/data.json (build.py there) prices.json (prices.py), owners.json (owners.py) and need.json (need.py).
HS_UPDATED = "December 5, 2026"
HS_NEED_UPDATED = "December 9, 2026"
HS_VACANT_UPDATED = "December 10, 2026"
def _taxsale_html():
    """The "Tax sales" section of /housing, from housing-data/taxsale.json (taxsale.py)."""
    t = json.loads((SRC / "housing-data" / "taxsale.json").read_text())
    label = lambda y: f"{y.split()[0]} taxes, due {y.split()[-1]}"
    for b in t["byYear"]:
        assert sum(b["counts"]) == b["listed"], "tax sale: outcomes don't add up"
    years = _table(("Tax year", "Parcels listed", *t["outcomes"]),
                   [(label(b["taxYear"]), _n(b["listed"]), *map(_n, b["counts"])) for b in t["byYear"]])
    top = sorted(t["districts"], key=lambda x: -x["listed"])
    dist = _table(("District", "Parcels listed"), [(str(x["n"]), _n(x["listed"])) for x in top])
    first, last = t["recent"][0].split()[0], t["recent"][-1].split()[0]
    layer = "https://gis.indy.gov/server/rest/services/TaxSaleViewer/TaxSaleParcels_BuildingBlocks/MapServer/0"
    return f'''<section id="taxsales">
  <h2>Tax sales</h2>
  <p>When property taxes go unpaid, a parcel can be listed for the county's tax sale. These are the parcels listed for each tax year and the status the city's records give each one today. A listed parcel is not necessarily vacant, or a home, and most are not sold.</p>
  {years}
  <p>Newer years have had less time to be settled. The records for 2019 taxes mostly say "Not Sold" and those for 2021 taxes mostly say "Unknown", so their outcomes can't be compared with other years. The city does not publish what each status means.</p>
  <h3>By council district, {first} to {last} taxes</h3>
  <p>The number of listings over those three tax years. A parcel listed in two years counts twice.</p>
  <div class="fold" data-unit="districts" data-rows="10"><div class="fold-body">{dist}</div><button type="button" class="fold-more" aria-expanded="false"></button></div>
  <p>{_n(t["unplaced"])} listings had no location inside a district. Records: <a href="{layer}" target="_blank" rel="noopener">City of Indianapolis tax sale parcels</a>, downloaded {_day(t["fetched"])}.</p>
</section>'''
(ROOT / "housing").mkdir(exist_ok=True)
shutil.copyfile(SRC / "housing-data" / "data.json", ROOT / "housing" / "data.json")
for f in ("prices.json", "owners.json", "need.json", "taxsale.json"):
    shutil.copyfile(SRC / "housing-data" / f, ROOT / "housing" / f)
_hsspec = _ilu.spec_from_file_location("housing_icons", SRC / "housing-icons.py"); _hsi = _ilu.module_from_spec(_hsspec); _hsspec.loader.exec_module(_hsi)
_hsicons = _hsi.all_icons(18)
HS_PAGES = [("housing.html", "", "housing", "Vacant and Blighted Homes in Marion County", "Where Indianapolis's vacant and abandoned houses, boarding orders, unsafe buildings and repair violations are, by census tract and council district."),
            ("housing-prices.html", "prices", "housing-prices", "Home Prices and Incomes in Marion County", "Home values and rents set against household incomes for every Marion County census tract and Indianapolis council district, with margins of error."),
            ("housing-owners.html", "owners", "housing-owners", "Out-of-State Home Owners in Marion County", "The share of homes whose owner gets mail outside Indiana, by census tract and Indianapolis council district, from city property records."),
            ("housing-need.html", "rent", "housing-rent", "Rent and Evictions in Marion County", "Eviction filings by council district, affordable rentals for low-income households and subsidized housing."),
            ("housing-need.html", "homelessness", "housing-need", "Homelessness in Marion County", "The yearly homeless count, shelter beds, homeless students and the city's federal housing grants."),
            ("housing-need.html", "camping", "housing-camping", "Is It Illegal to Sleep Outside in Indianapolis?", "What Indiana's 2026 street camping law says, the city's camp rules, and the programs and shelter meant to help.")]
# One source, three pages: each <header>/<section> in housing-need.html carries data-page, and a page keeps only its own.
HS_NEED_KEYS = {"rent": "rent", "homelessness": "homeless", "camping": "camping"}
for src, sub, navkey, title, desc in HS_PAGES:
    hs = re.sub(r"<!--I:(\w+)-->", lambda m: _hsicons[m.group(1)], (SRC / src).read_text())
    hs = hs.replace("/*CE_CSS*/", (SRC / "census.html").read_text().split("<style>", 1)[1].split("</style>", 1)[0])
    hs = hs.replace("/*DT_CSS*/", (SRC / "turnout-city.html").read_text().split("<style>", 1)[1].split("</style>", 1)[0])
    hs = hs.replace("/*HS_COMMON*/", (SRC / "housing-common.js").read_text())
    path = "/housing" + ("/" + sub if sub else "")
    updated = HS_UPDATED
    if src == "housing.html":
        updated = HS_VACANT_UPDATED
        hs = hs.replace("<!--TAXSALE-->", _taxsale_html())
    if src == "housing-need.html":
        updated = HS_NEED_UPDATED
        hs = re.sub(r'<(section|header)\b[^>]*\bdata-page="(?!' + HS_NEED_KEYS[sub] + r'")[^"]*"[^>]*>.*?</\1>\n*', "", hs, flags=re.S)
        hs = hs.replace('<a href="' + path + '">', '<a href="' + path + '" aria-current="page">', 1)
        if sub == "camping":  # text only: no data or map to load
            hs = re.sub(r"<script\b.*?</script>\n?", "", hs, flags=re.S)
            hs = re.sub(r'<link rel="stylesheet" href="[^"]*leaflet[^>]*>\n', "", hs)
    hs = (head(title, desc) + hs.split("<main", 1)[0] + "</head>\n<body>\n" + bar(navkey) + notice(path, updated)
          + "<main" + hs.split("<main", 1)[1].replace("</main>", foot(updated) + "\n</main>", 1) + "\n</body>\n</html>\n")
    out_dir = ROOT / "housing" / sub if sub else ROOT / "housing"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(theme(hs, '<main class="dt', "Housing").replace('<main class="dt data-ps-title="Housing"', '<main data-ps-title="Housing" class="dt', 1))

# ---------- Flock cancellations page ----------
# Self-contained page with its own styles, script and footer. Served as-is apart from the
# shared site bar and notice, which replaces the page's own AI warning so it doesn't show two.
c = (SRC / "flock-cancellations.html").read_text()
c = c.replace("<style>", FONTS + '\n<link rel="stylesheet" href="/assets/site.css">\n<style>', 1)
c = c.replace("padding-block:28px 64px", "padding-block:0 64px", 1)
# Match the page's 1040px column.
c = c.replace("</style>\n</head>", '.site-bar{max-width:1040px}\n.ai-notice{max-width:1040px}\n</style>\n</head>', 1)
c = re.sub(r'\s*<div class="ai-warn" role="note">.*?</div>', "", c, count=1)
c = c.replace('<div class="wrap">', bar("cancel") + notice("/flock-cancellations", CANCEL_UPDATED) + '\n<div class="wrap" style="padding-top:28px">' + flock_tabs("cancel"), 1)
(ROOT / "flock-cancellations").mkdir(exist_ok=True)
(ROOT / "flock-cancellations" / "index.html").write_text(theme(c, '<div class="wrap"', "How Cities Dropped Flock"))

# ---------- Council votes page ----------
# Data: _src/council-data/votes.json (from tools/parse_votes.py), compacted into council-votes/data.json,
# which the page's script loads. One string per vote holds every member's vote (Y/N/A/V/S, "." = not
# serving), in members.json order.
CD = SRC / "council-data"
sys.path.insert(0, str(CD))
from topics import topics_for, NAMES as TOPIC_NAMES
cv = json.loads((CD / "votes.json").read_text())
members = json.loads((CD / "members.json").read_text())["members"]
key_idx = {k: i for i, m in enumerate(members) for k in m["keys"]}
CODE = {"Yes": "Y", "No": "N", "Absent": "A", "Not voting": "V", "Abstain": "S"}
ACTIONS = ["Final passage", "Amendment", "Procedural motion", "Postpone or table", "Return to committee", "Withdraw", "Election", "Strike", "Divided question"]
SRC_IDX = {"minutes": 0, "roll-call sheet (OCR)": 1, "minutes (sheet unreadable)": 2}
rows, used = [], set()
for v in cv["votes"]:
    if not v["proposals"]: continue  # e.g. electing a Council president: no proposal to file it under
    codes = ["."] * len(members)
    for k, how in v["votes"].items():
        if k in key_idx: codes[key_idx[k]] = CODE[how]
    flags = (1 if v.get("consent") else 0) | (2 if v.get("group") else 0) | (4 if v["status"] == "needs review" else 0) | (8 if v["status"] == "sources differ" else 0)
    if v.get("cityTally"):  # the record's names contradict the city's official count: don't show them as fact
        codes = ["?" if c != "." else "." for c in codes]
    rows.append([v["date"], v["proposals"][0], ACTIONS.index(v["action"]), {"Passed": "P", "Failed": "F"}.get(v["outcome"], "U"),
                 "".join(codes), flags, SRC_IDX[v["source"]], v["page"], v.get("note"), v.get("cityTally")])
    used.add(v["proposals"][0])
# Councilor profiles. Vote counts come from the same votes.json records as the list above, grouped by the
# topic of each vote's first proposal (a vote is counted under each topic its proposal has, so topic rows
# can add up to more than the total). Records the city's tally contradicts, or that are marked "needs
# review", are left out. Sourced items come from council-data/profiles.json; build refuses any item that
# tools/verify_profile_items.py has not checked against its page.
PROF = json.loads((CD / "profiles.json").read_text())
COL = {"Yes": 0, "No": 1, "Absent": 2, "Not voting": 3, "Abstain": 3}  # Didn't vote and abstained share a column
cnt = [{"all": [0, 0, 0, 0], "t": {}} for _ in members]
for v in cv["votes"]:
    if not v["proposals"] or v.get("cityTally") or v["status"] == "needs review": continue
    k = v["proposals"][0]; pr = cv["proposals"][k]
    tis = [TOPIC_NAMES.index(t) for t in topics_for(k, pr["title"], pr["type"])]
    for name, how in v["votes"].items():
        if name not in key_idx: continue
        i, col = key_idx[name], COL[how]
        cnt[i]["all"][col] += 1
        for ti in tis: cnt[i]["t"].setdefault(ti, [0, 0, 0, 0])[col] += 1
sourced = [[] for _ in members]
for it in PROF["items"]:
    if not it.get("verified"):
        raise SystemExit(f"profiles.json: item for {it['member']} is not verified; run tools/verify_profile_items.py")
    sourced[key_idx[it["member"]]].append([it["kind"], it["text"], it.get("quote"), it["source"], it["url"], it["verified"]])
profiles = [{"all": c["all"], "t": [[ti] + c["t"][ti] for ti in sorted(c["t"])], "items": s} if sum(c["all"]) or s else None
            for c, s in zip(cnt, sourced)]
# News links (news/news-links.json, checked by hand) and Indianapolis Documenters meeting notes (news/documenters.json)
news = json.loads((CD / "news" / "news-links.json").read_text())
PAYWALLED = tuple(news.get("paywalled", []))
def news_row(a):
    return [a["outlet"], a["title"], a["url"], a.get("date", ""), 1 if any(d in a["url"] for d in PAYWALLED) else 0]
documenters = {}
for n in json.loads((CD / "news" / "documenters.json").read_text()):
    label = "Documenters live reporting" if "live" in (n.get("role") or "").lower() else "Documenters meeting notes"
    documenters.setdefault(n["date"], []).append([label, n["url"]])
props = {}
for k in sorted(used):  # sorted so rebuilds give byte-identical files
    pr = cv["proposals"][k]
    title = re.sub(r"\s+", " ", pr["title"] or "")[:420]
    if title.count('"') % 2: title += '"'  # a description cut at 'Day."' loses its closing quote
    props[k] = [title, pr["type"], [TOPIC_NAMES.index(t) for t in topics_for(k, pr["title"], pr["type"])], pr["sponsors"],
                pr.get("committee"), pr.get("initiator"), pr.get("documentUrl"), 1 if pr.get("titleSource") else 0,
                1 if (CD / "proposals" / f"{k}.txt").exists() else 0,
                [news_row(a) for a in news["proposals"].get(k, [])], 1 if k in news["searched"] else 0]
meetings = {m["date"]: {"m": (m["minutes"] or {}).get("url"), "r": (m["rollCall"] or {}).get("url"), "d": documenters.get(m["date"], [])}
            for m in json.loads((CD / "sources.json").read_text())["meetings"]}
(ROOT / "council-votes").mkdir(exist_ok=True)
# Each proposal's full text (_src/council-data/proposals/, from tools/fetch_proposal_texts.py) is published as
# its own file so the page loads it only when someone opens it.
TEXT_DIR = ROOT / "council-votes" / "text"
TEXT_DIR.mkdir(exist_ok=True)
for k in used:
    f = CD / "proposals" / f"{k}.txt"
    if f.exists():
        t = re.sub(r"^=== \S+ proposal document, page (\d+) of (\d+)( \([^)]*\))? ===$", r"[Page \1 of \2]", f.read_text(), flags=re.M)
        # rejoin lines the scan wrapped mid-sentence; short lines (headings, table rows) stay as they are
        t = re.sub(r"(?m)^(.{55,}[^.:;\n])\n(?=[a-z(\"“$\d])", r"\1 ", t)
        (TEXT_DIR / f"{k}.txt").write_text(re.sub(r"\n{3,}", "\n\n", t).strip() + "\n")
(ROOT / "council-votes" / "data.json").write_text(json.dumps(
    {"members": [{k: m[k] for k in ("name", "district", "former", "note") if k in m} for m in members],
     "topics": TOPIC_NAMES, "props": props, "meetings": meetings, "votes": rows, "profiles": profiles}, separators=(",", ":")))
# Full-text search index: word -> proposals whose full text contains it. Common words and bare numbers are
# left out and a plural "s" is dropped (the page's script normalizes search words the same way). Postings are
# delta-encoded in base 36 to keep the file small; the page loads it only when someone searches.
STOP = set("the and for that with this from which such shall have been are was were will its their his her they them than then there these those upon into any all not but may other each said per also under same hereby being".split())
def norm_word(w):
    w = w.strip("'-")
    return w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith("ss") else w
def b36(n):
    d = "0123456789abcdefghijklmnopqrstuvwxyz"; out = ""
    while True:
        n, r = divmod(n, 36); out = d[r] + out
        if not n: return out
keys = sorted(k for k in used if (CD / "proposals" / f"{k}.txt").exists())
index = {}
for i, k in enumerate(keys):
    words = {norm_word(w) for w in re.findall(r"[a-z][a-z'-]{2,}", (CD / "proposals" / f"{k}.txt").read_text().lower())}
    for w in words:
        if len(w) >= 3 and w not in STOP: index.setdefault(w, []).append(i)
index = dict(sorted(index.items()))
enc = {w: ",".join(b36(x - (ids[j - 1] if j else 0)) for j, x in enumerate(ids)) for w, ids in index.items()}
(ROOT / "council-votes" / "search-index.json").write_text(json.dumps({"keys": keys, "w": enc}, separators=(",", ":")))

cc, tc = cv["crossCheck"], cv["tallyCheck"]
vp = (SRC / "council-votes.html").read_text()
vp = vp.replace("{{CROSSCHECK}}", f"where both the minutes and a readable roll-call sheet cover the same vote, they list every councilor's vote identically {cc['agree']:,} times out of {cc['compared']:,} ({round(100 * cc['agree'] / cc['compared'])}%). Most differences are the minutes still listing a councilor who had left, or naming someone \"not voting\" whom the sheet shows abstaining. Where they differ, this page follows the sheet, which the voting system prints.")
vp = vp.replace("{{TALLYCHECK}}", f"the city's own proposal database records the final yes-no count for most proposals. It matches the count on this page for {tc['agree']:,} of {tc['compared']:,} final votes ({round(100 * tc['agree'] / tc['compared'])}%). The {tc['compared'] - tc['agree']} that don't match are marked \"Needs review\", with the city's figure shown.")
vp = vp.replace("{{STATS}}", f"In all: {len(rows):,} recorded votes on {len(props):,} proposals across {len({r[0] for r in rows})} meetings, {sum(1 for r in rows if r[5] & 3):,} of them routine group votes. {sum(1 for r in rows if r[5] & 4)} are marked as needing review.")
votes_page = (head("How Your Councilor Voted", "Search every recorded Indianapolis City-County Council roll-call vote since 2021 by councilor, topic and year, with a link to the official record for each vote.")
              + "</head>\n<body>\n" + bar("votes") + notice("/council-votes", VOTES_UPDATED) + vp + foot(VOTES_UPDATED) + "\n</body>\n</html>\n")
(ROOT / "council-votes" / "index.html").write_text(theme(votes_page, '<main class="cv"', "Council Votes"))

# ---------- Councilor quiz ----------
# Data: _src/council-data/quiz.json, written by scripts/build_council_quiz.py in the mffred-district19 repo
# (every vote in it is checked against the official minutes' named yes/no lists at build time). Copied
# as-is to council-quiz/data.json for the page's script to load.
(ROOT / "council-quiz").mkdir(exist_ok=True)
(ROOT / "council-quiz" / "data.json").write_text((CD / "quiz.json").read_text())
qp = (SRC / "council-quiz.html").read_text()
quiz_page = (head("Which Councilor Votes Like You?", "A short quiz built from real Indianapolis City-County Council votes: see which councilors voted the way you would have, and where your own councilor falls.")
             + "</head>\n<body>\n" + bar("quiz") + notice("/council-quiz", VOTES_UPDATED) + qp + foot(VOTES_UPDATED) + "\n</body>\n</html>\n")
(ROOT / "council-quiz" / "index.html").write_text(theme(quiz_page, '<main class="cq"', "Councilor Quiz"))


# ---------- What the Council acts on (/council-votes/focus) ----------
# Data: _src/council-data/focus.py sorts every proposal in city-proposals/ into one kind. Source _src/council-focus.html.
import focus
FOCUS_UPDATED = "December 10, 2026"
_fp = focus.load()
_label = dict(focus.KINDS)
_when = lambda d: "{:%B} {}, {}".format(datetime.date.fromisoformat(d), int(d[8:]), d[:4])
_dec = [p for p in _fp if p["decided"]]
_split = sum(p["noes"] > 0 for p in _dec)
_count = {k: sum(p["kind"] == k for p in _fp) for k, _ in focus.KINDS}
assert sum(_count.values()) == len(_fp), "focus: kinds don't add up"
# Five colour groups: the four recurring kinds, then everything else together. Colours pass the CVD check.
_groups = [(_label[k], c, (k,)) for k, c in zip(focus.RECURRING, ("#257de0", "#1baf7a", "#eda100", "#e34948"))]
_groups.append(("Money, city code and everything else", "#4a3aa7", tuple(k for k, _ in focus.KINDS if k not in focus.RECURRING)))
_gn = [sum(_count[k] for k in ks) for _, _, ks in _groups]
def _to100(counts):
    """Whole percentages that total 100 (largest remainders)."""
    exact = [100 * n / sum(counts) for n in counts]
    whole = [int(x) for x in exact]
    for i in sorted(range(len(counts)), key=lambda i: whole[i] - exact[i])[:100 - sum(whole)]: whole[i] += 1
    return whole
_sq = _to100(_gn)
def _bars(rows, top):
    """rows: (label, printed value, bar length)."""
    return '<ul class="cf-bars">' + "".join(f'<li><span>{l}</span><b>{v}</b><i style="width:{100 * n / top:.1f}%"></i></li>' for l, v, n in rows) + "</ul>"
_by_kind = sorted(_count.items(), key=lambda x: -x[1])
_rate = []
for k, _ in focus.KINDS:
    d = [p for p in _dec if p["kind"] == k]
    _rate.append((k, sum(p["noes"] > 0 for p in d), len(d)))
_rate.sort(key=lambda x: -x[1] / x[2])
_pct = lambda a, b: "under 1%" if 0 < 100 * a / b < 1 else f"{100 * a / b:.0f}%"
_cm = {}
for p in _fp:
    _cm[p["committee"]] = _cm.get(p["committee"], 0) + 1
_big = sorted(((c, n) for c, n in _cm.items() if c and c.endswith("Committee") and n >= 40), key=lambda x: -x[1])
_small = len(_fp) - sum(n for _, n in _big) - _cm["Committee of the Whole"]
_cmrows = [(c.removesuffix(" Committee"), _n(n), n) for c, n in _big] + [("Smaller committees or none listed", _n(_small), _small)]
_yrs = sorted({p["year"] for p in _fp})
_yg = {y: [sum(p["year"] == y and p["kind"] in ks for p in _fp) for _, _, ks in _groups] for y in _yrs}
_ymax = max(sum(v) for v in _yg.values())
def _segments(y):
    return "".join(f'<i style="flex-grow:{v};background:{c}" title="{y}, {l}: {v} of {sum(_yg[y])} ({s}%)">'
                   f'<b class="cf-share">{f"{s}%" if s >= 5 else ""}</b><b class="cf-count">{v if s >= 5 else ""}</b></i>'
                   for (l, c, _), v, s in zip(_groups, _yg[y], _to100(_yg[y])))
_ycols = "".join(f'<div class="cf-col"><span>{sum(_yg[y])}</span><div style="--h:{100 * sum(_yg[y]) / _ymax:.1f}%">{_segments(y)}</div><em>{y}</em></div>' for y in _yrs)
def _cell(y, k):
    n, total = sum(p["year"] == y and p["kind"] == k for p in _fp), sum(_yg[y])
    return f'<td class="n"><span class="cf-share">{_pct(n, total)}</span><span class="cf-count">{n}</span></td>'
_ytable = ("<table><thead><tr><th>Kind</th>" + "".join(f'<th class="n">{y}</th>' for y in _yrs) + "</tr></thead><tbody>"
           + "".join(f"<tr><td>{l}</td>" + "".join(_cell(y, k) for y in _yrs) + "</tr>" for k, l in focus.KINDS)
           + "</tbody></table>")
def _short(t, most=105):
    t = re.sub(r"\bb y\b", "by", t)
    t = re.sub(r"^rezoning ordinance for ([A-Za-z ]+?) Township, District (\d+), (.+?) \(.*", r"Rezoning at \3, District \2", t)
    t = t[0].upper() + t[1:]
    return t if len(t) <= most else t[:most].rsplit(" ", 1)[0] + "…"
_top = sorted((p for p in _fp if p["yes"] is not None), key=lambda p: (-p["noes"], p["introduced"]))
_top = [p for p in _top if p["noes"] >= _top[7]["noes"]]  # the top eight, plus any tied with the eighth
# Examples under each kind: the three newest with a roll-call vote on /council-votes, skipping ones that open the
# same way (five budgets in a row) and titles the record garbles (an amount like $19,000,0009).
_voted = json.loads((ROOT / "council-votes" / "data.json").read_text())["props"]
def _examples(kind):
    out, seen = [], set()
    for p in sorted(_fp, key=lambda p: (p["introduced"], p["no"]), reverse=True):
        opening = p["text"][:30].lower()
        if p["kind"] != kind or p["key"] not in _voted or p["text"].endswith("...") or opening in seen or re.search(r"\$[\d,]*,\d{4}", p["text"]):
            continue
        seen.add(opening)
        out.append(f'<li><a href="/council-votes?q={p["no"]}%20{p["year"]}&routine=1">{html.escape(_short(p["text"], 130))}</a> <span>{p["year"]}</span></li>')
        if len(out) == 3: break
    assert out, f"focus: no example for {kind}"
    return "".join(out)
_kinds_chart = '<div class="cf-kinds">' + "".join(
    f'<details id="kind-{k}"><summary><span>{_label[k]}</span><b>{_n(n)} · {_pct(n, len(_fp))}</b><i style="width:{100 * n / _by_kind[0][1]:.1f}%"></i></summary>'
    f'<p>{html.escape(focus.DEFINITIONS[k])}</p><ul>{_examples(k)}</ul></details>' for k, n in _by_kind) + "</div>"
_link = lambda k: f'<a href="#kind-{k}">{_label[k]}</a>'
_cf_icons = {**_di.all_icons(28), **{k: v for k, v in _ci.all_icons(28).items() if k in ("contract", "civic")}}
_cf = {
    "TOTAL": _n(len(_fp)), "RECUR_PCT": _pct(sum(_count[k] for k in focus.RECURRING), len(_fp)), "SPLIT_PCT": _pct(_split, len(_dec)),
    "SPLIT": _n(_split), "DECIDED": _n(len(_dec)), "UNDECIDED": _n(len(_fp) - len(_dec)), "COW": _n(_cm["Committee of the Whole"]),
    "LAST_INTRO": _when(max(p["introduced"] for p in _fp)), "LAST_YEAR": str(_yrs[-1]), "COPIED": "November 23, 2026",
    "WAFFLE": '<div class="cf-waffle" role="img" aria-label="' + "; ".join(f"{n} {l.lower()}" for (l, _, _), n in zip(_groups, _sq)) + '">'
              + "".join(f'<i style="background:{c}" title="{l}"></i>' * n for (l, c, _), n in zip(_groups, _sq)) + "</div>",
    "KEY": "".join(f'<li><i style="background:{c}"></i><b>{n}</b><span>{_link(ks[0]) if len(ks) == 1 else l}</span></li>' for (l, c, ks), n in zip(_groups, _sq)),
    "KEY_PLAIN": "".join(f'<li><i style="background:{c}"></i><span>{l}</span></li>' for l, c, _ in _groups),
    "CHART_kinds": _kinds_chart,
    "CHART_split": _bars([(_link(k), f"{_pct(a, b)} <small>({a} of {b})</small>", a / b) for k, a, b in _rate], max(a / b for _, a, b in _rate)),
    "CHART_committees": _bars(_cmrows, max(n for _, _, n in _cmrows)),
    "CHART_years": f'<div class="cf-years" role="img" aria-label="Share of each year\'s proposals by kind. The numbers are in the table below.">{_ycols}</div>',
    "TABLE_years": _ytable,
    "TOP": "".join(f'<li><a href="/council-votes?q={p["no"]}%20{p["year"]}">{html.escape(_short(p["text"]))}</a>'
                   f'<span>{p["year"]} · {p["yes"]} Yes, {p["noes"]} No · {p["outcome"].lower()}</span></li>' for p in _top),
    **{f"I_{k}": v for k, v in _cf_icons.items()},
}
_zn = json.loads((SRC / "council-data" / "zoning.json").read_text())   # zoning.py: rezoning and variance decisions
def _zn_html(head_cells, body):   # not _table(): the name it uses, rows, is reused further up
    th = "".join(f'<th{" class=n" if i else ""}>{h}</th>' for i, h in enumerate(head_cells))
    tr = "".join("<tr>" + "".join(f'<td{" class=n" if i else ""}>{c}</td>' for i, c in enumerate(r)) + "</tr>" for r in body)
    return f'<div class="tablewrap"><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'
def _zn_table(kind):
    k = _zn["kinds"][kind]
    assert sum(map(sum, k["byYear"])) == k["cases"] == sum(x[kind] for x in _zn["districts"]) + k["unplaced"], "zoning: counts don't add up"
    keep = [i for i in range(len(_zn["outcomes"])) if any(r[i] for r in k["byYear"])]
    return _zn_html(("Year", *[_zn["outcomes"][i] for i in keep], "Total"),
                  [(str(y), *[_n(r[i]) for i in keep], _n(sum(r))) for y, r in zip(_zn["years"], k["byYear"])])
_cf.update({
    "ZN_rezoning": _zn_table("rezoning"), "ZN_variance": _zn_table("variance"),
    "ZN_districts": '<details><summary>Show all 25 districts</summary>' + _zn_html(("District", "Rezoning cases", "Variance cases"),
                    [(str(x["n"]), _n(x["rezoning"]), _n(x["variance"])) for x in _zn["districts"]]) + "</details>",
    "ZN_LATEST": _day(_zn["latest"]), "ZN_FETCHED": _day(_zn["fetched"]), "ZN_THIS": str(_zn["years"][-1]),
})
cf_body = re.sub(r"__([A-Za-z0-9_]+?)__", lambda m: _cf[m.group(1)], (SRC / "council-focus.html").read_text())
cf_css = """<style>
main.doc{max-width:1000px}
.doc .cf-eyebrow{font-size:12px;font-weight:600;letter-spacing:.09em;text-transform:uppercase;color:var(--ink-2);margin:0 0 4px}
.doc .cf-lede{font-size:18px}
.cf-tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:16px;margin:18px 0}
.cf-tiles,.cf-cards{min-width:0}
.doc .cf-tiles p,.cf-card{margin:0;border:1px solid var(--ink);border-radius:8px;background:var(--surface);box-shadow:2px 2px 0 rgba(23,36,79,.45);padding:14px 16px}
.doc .cf-tiles p{font-size:14px}.cf-tiles b{display:block;font-family:var(--display);font-size:38px;line-height:1.15}
.cf-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr));gap:16px;margin:16px 0 24px}
.cf-card{display:flex;flex-direction:column;min-width:0}.cf-wide{grid-column:1/-1}
.cf-ch{display:flex;gap:10px;align-items:center}.cf-ch .px{flex:none}.doc .cf-card h2{font-size:20px;margin:0;border:0;padding:0}
.doc .cf-ct{font-size:13px;font-weight:700;margin:12px 0 0}
.doc .cf-limit{font-size:12.5px;color:var(--ink-2);border-top:1px dotted var(--ink);padding-top:8px;margin:auto 0 0;max-width:none}
.cf-card>:nth-last-child(2):not(.cf-limit){margin-bottom:12px}
.doc .cf-go{font-weight:700;font-size:14px;margin:8px 0 0}
.cf-hundred{display:flex;flex-wrap:wrap;gap:18px 32px;align-items:center;margin:14px 0}
.cf-waffle{display:grid;grid-template-columns:repeat(10,1fr);gap:3px;width:min(100%,300px)}.cf-waffle i{aspect-ratio:1;border-radius:3px}
.doc ul.cf-key{list-style:none;padding:0;margin:0;flex:1 1 260px}.cf-key li{display:flex;align-items:center;gap:10px;margin:8px 0}
.cf-key i{flex:none;width:14px;height:14px;border-radius:3px}.cf-key b{font-family:var(--display);font-size:24px;min-width:1.6em;text-align:right}
.doc ul.cf-key.cf-row{display:flex;flex-wrap:wrap;gap:4px 16px;flex:none;font-size:13px;margin:4px 0 8px}.cf-row li{gap:6px;margin:0}
.doc ul.cf-bars{list-style:none;padding:0;margin:8px 0 12px}
.cf-bars li{display:grid;grid-template-columns:1fr auto;gap:1px 8px;font-size:13.5px;margin:8px 0}
.cf-bars b{font-variant-numeric:tabular-nums;text-align:right}.cf-bars small{font-weight:400;color:var(--ink-2)}
.cf-bars i{grid-column:1/-1;display:block;height:10px;min-width:2px;background:#257de0;border-radius:0 4px 4px 0}
.cf-years{display:flex;gap:min(3vw,28px);height:300px;margin:20px 0 28px;border-bottom:1px solid var(--ink)}
.cf-col{position:relative;flex:1;height:100%;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;min-width:0}
.cf-col div{display:flex;flex-direction:column-reverse;gap:2px;width:100%;max-width:64px;height:100%}.cf-counts .cf-col div{height:var(--h)}
.cf-col div i{display:flex;align-items:center;justify-content:center;flex-basis:0;min-height:2px;overflow:hidden;font-style:normal}
.cf-col div b{font-size:11px;font-weight:700;color:#fff;font-variant-numeric:tabular-nums}.cf-col div i:nth-child(2) b,.cf-col div i:nth-child(3) b{color:#17244f}
.cf-count,.cf-counts .cf-share{display:none}.cf-counts .cf-count{display:inline}
.cf-seg{display:flex;align-self:flex-start;margin:8px 0 0;border:1px solid var(--ink);border-radius:6px;overflow:hidden}
.cf-seg button{font:inherit;font-size:13px;font-weight:600;border:0;padding:5px 12px;background:var(--surface);color:var(--ink);cursor:pointer}
.cf-seg button[aria-pressed="true"]{background:var(--ink);color:#fff}
.cf-col div i:last-child{border-radius:4px 4px 0 0}
.cf-col span{font-size:12px;font-variant-numeric:tabular-nums}.cf-col em{position:absolute;top:100%;font-style:normal;font-size:12px}
.cf-card details{font-size:14px;margin:0 0 10px}.cf-card summary{cursor:pointer;font-weight:600}.doc .tablewrap{overflow-x:auto}
.cf-card.cf-self{align-self:start}.cf-key a,.cf-bars a{color:inherit;text-decoration-style:dotted}
.cf-kinds{margin:8px 0 12px}.cf-kinds details{margin:0;border-bottom:1px dotted var(--ink);scroll-margin-top:12px}
.cf-kinds summary{display:grid;grid-template-columns:auto 1fr auto;gap:2px 8px;align-items:baseline;font-size:13.5px;padding:7px 0;cursor:pointer;list-style:none}
.cf-kinds summary::-webkit-details-marker{display:none}.cf-kinds summary::before{content:"+";grid-area:1/1;font-weight:700;width:10px}
.cf-kinds details[open] summary::before{content:"–"}.cf-kinds summary span{grid-area:1/2}.cf-kinds summary b{grid-area:1/3;font-variant-numeric:tabular-nums}
.cf-kinds summary i{grid-area:2/1/3/4;display:block;height:10px;min-width:2px;background:#257de0;border-radius:0 4px 4px 0}
.cf-kinds summary:hover span{text-decoration:underline}
.doc .cf-kinds p{font-size:13.5px;margin:2px 0 6px}.doc .cf-kinds ul{font-size:13px;margin:0 0 10px;padding-left:18px}.cf-kinds li{margin:5px 0}.cf-kinds li span{color:var(--ink-2)}
.doc ol.cf-top{padding-left:20px;margin:8px 0 12px;font-size:13.5px}.cf-top li{margin:8px 0}.cf-top span{display:block;color:var(--ink-2);font-size:12.5px}
</style>"""
cf_page = (head("What the City-County Council Acts On", "Every Indianapolis City-County Council proposal since 2020, by kind, year and committee, and which kinds draw No votes.")
           + rf_css + cf_css + "</head>\n<body>\n" + bar("focus") + notice("/council-votes/focus", FOCUS_UPDATED) + '<main class="doc">' + cf_body + "</main>" + foot(FOCUS_UPDATED) + "\n</body>\n</html>\n")
(ROOT / "council-votes" / "focus").mkdir(exist_ok=True)
(ROOT / "council-votes" / "focus" / "index.html").write_text(theme(cf_page, '<main class="doc"', "What the Council Acts On"))
(ROOT / "council-votes" / "focus.json").write_text(json.dumps(
    [{"proposal": p["no"], "year": p["year"], "type": p["type"], "kind": _label[p["kind"]], "committee": p["committee"],
      "decided": p["decided"], "noVotes": p["noes"], "summary": p["text"]} for p in _fp], separators=(",", ":")))

# ---------- Countywide turnout map (/turnout) ----------
# Data: _src/turnout-data/city/ (built by _src/turnout-data/build_city.py): data.json has district outlines and every
# precinct's numbers; d/<n>.json has one district's precinct shapes and roads, loaded when someone clicks into it.
CITYMAP_UPDATED = "December 22, 2026"
import shutil
(ROOT / "turnout" / "d").mkdir(parents=True, exist_ok=True)
shutil.copyfile(SRC / "turnout-data" / "city" / "data.json", ROOT / "turnout" / "data.json")
for f in (SRC / "turnout-data" / "city" / "d").glob("*.json"):
    shutil.copyfile(f, ROOT / "turnout" / "d" / f.name)
cp = (SRC / "turnout-city.html").read_text().replace("/*__LOCATE__*/", LOCATE_JS)
def _history_chart(elections):
    """Turnout by year, one line for primaries and one for generals. x is in percent so text stays readable on phones."""
    y0, y1 = min(e["year"] for e in elections), max(e["year"] for e in elections)
    x = lambda yr: f"{12 + 84 * (yr - y0) / (y1 - y0):.2f}%"
    y = lambda pct: f"{200 - 3 * pct:.1f}"  # 0% at 200px, 60% at 20px
    out = [f'<line x1="9%" x2="99%" y1="{y(t)}" y2="{y(t)}" stroke="#000" stroke-opacity=".12"/>'
           f'<text x="7%" y="{y(t)}" dy="4" text-anchor="end">{t}%</text>' for t in (0, 20, 40, 60)]
    for yr in sorted({e["year"] for e in elections}):
        out.append(f'<text x="{x(yr)}" y="220" text-anchor="middle">\u2019{yr % 100:02d}</text>')
        if yr % 4 == 0:
            out.append(f'<text x="{x(yr)}" y="238" text-anchor="middle" style="font-size:15px">\u2605</text>')
    for kind, color in (("general", "#d9541e"), ("primary", "#2a78d6")):
        pts = sorted((e["year"], 100 * e["ballots"] / e["registered"]) for e in elections if e["type"] == kind)
        assert max(p for _, p in pts) <= 60, "turnout is above the chart's 60% axis"
        out += [f'<line x1="{x(a)}" y1="{y(p)}" x2="{x(b)}" y2="{y(q)}" stroke="{color}" stroke-width="2"/>' for (a, p), (b, q) in zip(pts, pts[1:])]
        for yr, pct in pts:
            tip = f"<title>{yr} {kind}: {pct:.1f}% turnout{', presidential year' if yr % 4 == 0 else ''}</title>"
            mark = (f'<circle cx="{x(yr)}" cy="{y(pct)}" r="4.5"' if kind == "primary"
                    else f'<rect x="{x(yr)}" y="{y(pct)}" width="9" height="9" transform="translate(-4.5 -4.5)"')
            out.append(f'{mark} fill="{color}" stroke="#fff" stroke-width="1.5">{tip}</{"circle" if kind == "primary" else "rect"}>')
    key = lambda color, shape, label: f'<span style="white-space:nowrap"><span aria-hidden="true" style="color:{color};margin-right:6px">{shape}</span>{label}</span>'
    return (f'<p style="display:flex;flex-wrap:wrap;gap:4px 18px">{key("#d9541e", "■", "General (November)")}{key("#2a78d6", "●", "Primary (spring)")}'
            f'<span style="white-space:nowrap">\u2605 Presidential election year</span></p>'
            f'<svg width="100%" height="246" role="img" aria-label="Line chart of Marion County turnout in primary and general elections, {y0} to {y1}. The table below has every figure." style="display:block;font-size:12px;fill:currentColor;overflow:visible">{"".join(out)}</svg>')

def _history_html():
    """The "Earlier elections" table on /turnout, from turnout-data/history.json (history.py)."""
    h = json.loads((SRC / "turnout-data" / "history.json").read_text())
    body = "".join(f'<tr><td>{e["year"]} {e["type"]}{"*" if "source" in e else ""}</td><td class="n">{100 * e["ballots"] / e["registered"]:.1f}%</td>'
                   f'<td class="n">{e["ballots"]:,}</td><td class="n">{e["registered"]:,}</td></tr>' for e in reversed(h["elections"]))
    layer = "https://gis.indy.gov/server/rest/services/MapIndy/VotingPrecinctsElectionResults/MapServer/0"
    state = {e["year"]: e["source"] for e in h["elections"] if "source" in e}
    return f'''<section>
  <h2>Earlier elections, 2008 to 2022</h2>
  <p>Countywide turnout before the elections on the map above. Compare like with like: presidential years draw far more voters than city or midterm years, and primaries fewer still.</p>
  {_history_chart(h["elections"])}
  <div class="tbl-wrap"><table><thead><tr><th>Election</th><th class="n">Turnout</th><th class="n">Ballots</th><th class="n">Registered</th></tr></thead><tbody>{body}</tbody></table></div>
  <p>* The November 2020 and November 2022 general elections are not in the city's data. Those two rows are from the Indiana Secretary of State's turnout reports for <a href="{state[2020]}" target="_blank" rel="noopener">2020</a> and <a href="{state[2022]}" target="_blank" rel="noopener">2022</a> (see the Marion County row). Special elections are left out. Registration counts rise and fall as voter rolls are cleaned up, which changes turnout shares. The other elections are added up from precinct rows in the <a href="{layer}" target="_blank" rel="noopener">City of Indianapolis election results layer</a>, downloaded {_day(h["fetched"])}; its May 2023 primary total matches the Election Board file used above.</p>
</section>'''
cp = cp.replace("<!--HISTORY-->", _history_html())
city_page = (head("How Indianapolis Votes", "Turnout, party margins and the 2023 mayor's race for all 621 Marion County precincts across six elections, 2023 to 2026, by City-County Council district.")
             + "</head>\n<body>\n" + bar("citymap") + notice("/turnout", CITYMAP_UPDATED) + cp + foot(CITYMAP_UPDATED) + "\n</body>\n</html>\n")
(ROOT / "turnout" / "index.html").write_text(theme(city_page, '<main class="dt"', "Election Map"))


# ---------- Find your council district ----------
# No data of its own beyond council-data/contacts.json: the rest is read from the other dashboards' data files.
FD_UPDATED = "December 22, 2026"
def _fd():
    load = lambda p: json.loads((ROOT / p).read_text())
    by_n = lambda d: {int(x["n"]): x for x in d["districts"]}
    con = json.loads((SRC / "council-data" / "contacts.json").read_text())
    mem = json.loads((SRC / "council-data" / "members.json").read_text())["members"]
    outlines, census = by_n(load("turnout/data.json")), load("census/data.json")
    crime, resp = load("police/crime.json"), load("police/response-times.json")
    crash, flock = load("traffic-safety/data.json"), json.loads((SRC / "flock-data" / "data.json").read_text())
    ce, cr, rt, ts, fl = by_n(census), by_n(crime), by_n(resp), by_n(crash), by_n(flock)
    deaths_years = [str(y) for y in crime["years"]]
    out = []
    for c in con["councilors"]:
        n = c["district"]
        # Link a voting record only if the person on the city's list is the one in this site's vote data
        rec = next((m["name"] for m in mem if m.get("district") == n and not m.get("former") and m["name"].split()[-1] == c["name"].split()[-1]), None)
        cities = cr[n].get("cities")
        out.append({**{k: v for k, v in c.items() if k != "district"}, "n": n, "polys": outlines[n]["polys"],
                    "votes": re.sub(r"[^a-z0-9]+", "-", rec.lower()).strip("-") if rec else None,
                    "cities": ", ".join(cities) if isinstance(cities, list) else cities,
                    "figures": {"pop": ce[n]["pop"][0], "popMoe": ce[n]["pop"][1], "income": ce[n]["medInc"],
                                "violent": cr[n]["violent"][-1], "response": rt[n]["urgent"]["median"],
                                "deaths": sum(ts[n]["years"][y]["deaths"] for y in deaths_years), "cameras": fl[n]["flock"]}})
    asof = datetime.date.fromisoformat(flock["asOf"])
    data = {"checked": con["checked"], "districts": out,
            "office": {"phone": "317.327.4242", "email": "City-County.Council@indy.gov", "address": "City-County Council, 200 E. Washington St., Suite T-441, Indianapolis, IN 46204", "roster": con["roster"]},
            "years": {"acs": census["acs"], "crime": crime["years"][-1], "response": resp["year"], "deaths": f"{deaths_years[0]} to {deaths_years[-1]}", "cameras": f"{asof:%B} {asof.day}, {asof.year}"},
            "src": {"census": "https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/",
                    "crime": "https://gis.indy.gov/server/rest/services/IMPD/IMPD_Public_Data/MapServer/1",
                    "response": "https://gis.indy.gov/server/rest/services/IMPD/IMPD_Public_Data/MapServer/0",
                    "crashes": "https://gis.indy.gov/server/rest/services/DPW/DPW_VisionZero/MapServer/0",
                    "cameras": "https://www.openstreetmap.org/copyright"}}
    (ROOT / "find-my-district").mkdir(exist_ok=True)
    (ROOT / "find-my-district" / "data.json").write_text(json.dumps(data, separators=(",", ":")))
    src = (SRC / "find-district.html").read_text().replace("/*DT_CSS*/", (SRC / "turnout-city.html").read_text().split("<style>", 1)[1].split("</style>", 1)[0])
    top, rest = src.split("<main", 1)
    page = (head("Find Your Indianapolis City-County Council District", "Look up a Marion County address to find your City-County Council district, your councilor and how to contact them.")
            + top + "</head>\n<body>\n" + bar("finder") + notice("/find-my-district", FD_UPDATED)
            + "<main" + rest.replace("</main>", foot(FD_UPDATED) + "\n</main>", 1) + "\n</body>\n</html>\n")
    (ROOT / "find-my-district" / "index.html").write_text(theme(page, '<main class="dt"', "Find My District"))
_fd()

# ---------- Home ----------
home_css = '''<style>
.home{max-width:980px;margin:0 auto;padding-top:36px;display:flex;flex-direction:column;gap:36px}
.home h1{font-size:clamp(38px,7vw,60px);line-height:1}
.lede{font-size:17px;color:var(--ink-2);max-width:64ch;margin:14px 0 0}
.docs{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px}
.card{display:flex;flex-direction:column;gap:10px;background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:20px;text-decoration:none;color:var(--ink)}
.card:hover{border-color:var(--accent)}
.card h2{font-size:24px;line-height:1.15}
.card p{margin:0;color:var(--ink-2);font-size:14.5px}
.meta{display:flex;flex-wrap:wrap;gap:8px;font-size:12px}
.pill{border:1px solid var(--warn-line);color:var(--warn-ink);background:var(--warn-bg);border-radius:999px;padding:2px 9px;font-weight:600}
.pill.q{border-color:var(--line);color:var(--ink-2);background:transparent;font-weight:500}
.card .go{margin-top:auto;color:var(--accent);font-weight:600;font-size:14px}
.how{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:20px}
.how h3{font-size:18px;margin-bottom:4px}
.how p{margin:0;font-size:14px;color:var(--ink-2)}
.who{max-width:72ch}.who p{margin:0 0 12px;color:var(--ink-2)}.who a{color:var(--accent);font-weight:600}
.eyebrow{font-size:12px;font-weight:600;letter-spacing:.09em;text-transform:uppercase;color:var(--muted)}
.groups{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px;align-items:start}
.grp{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:16px 18px}
.grp-h{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.grp-h h2{font-size:24px;line-height:1.1;margin:0}
.grp-h h2 a{color:var(--ink);text-decoration:none}
.grp-h h2 a:hover{color:var(--accent)}
.grp-h .upd{flex-basis:100%;margin:-4px 0 0 40px;font-size:12px;color:var(--muted)}
.grp-s{margin:8px 0 10px;font-size:14.5px;color:var(--ink-2)}
.grp ul{list-style:none;margin:0;padding:0;border-top:1px solid var(--line)}
.grp li{border-bottom:1px solid var(--line)}
.grp li a{display:block;padding:8px 0 0;font-weight:600;font-size:15px;color:var(--accent);text-decoration:none}
.grp li a::after{content:" →"}
.grp li a:hover{text-decoration:underline}
.grp li span{display:block;padding:0 0 8px;font-size:13.5px;color:var(--ink-2)}
.grp li:first-child a{font-size:16.5px}
.intro{display:flex;gap:24px;align-items:flex-start}
.intro .logo{flex:none;width:120px;height:120px;border:2px solid var(--ink);box-shadow:3px 3px 0 var(--ink);background:#fff}
.cta{display:flex;flex-wrap:wrap;gap:10px;margin-top:16px}
.btn{display:inline-block;font-weight:600;font-size:15px;padding:9px 16px;border:1px solid var(--accent);border-radius:6px;background:var(--accent);color:#fff;text-decoration:none;box-shadow:2px 2px 0 var(--ink)}
.btn.alt{background:var(--surface);color:var(--accent)}
.btn:hover{filter:brightness(1.08)}
.btn:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.ask{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:14px}
.ask-g{font-size:21px;margin:22px 0 10px}
.ask-g:first-child{margin-top:0}
.ask a{display:flex;flex-direction:column;gap:6px;height:100%;box-sizing:border-box;padding:16px 18px;background:var(--surface);border:2px solid var(--ink);border-radius:8px;box-shadow:3px 3px 0 var(--ink);color:var(--ink);text-decoration:none}
.ask a:hover{border-color:var(--accent)}
.ask a:focus-visible{outline:3px solid var(--accent);outline-offset:3px}
.ask b{font-size:20px;line-height:1.2}
.ask span{font-size:15px;color:var(--ink-2)}
.ask em{margin-top:auto;padding-top:4px;font-style:normal;font-weight:700;font-size:14px;color:var(--accent)}
.ask em::after{content:" →"}
.skip{margin:14px 0 0;font-size:15px}
.home .ai-notice{margin:0;width:auto}
.d19 h2{font-size:22px;margin-bottom:10px}
.d19-links{display:flex;flex-wrap:wrap;gap:8px}
.d19-links a{font-size:14.5px;font-weight:600;padding:7px 12px;border:1px solid var(--line);border-radius:6px;background:var(--surface);color:var(--ink);text-decoration:none}
.d19-links a:hover{border-color:var(--accent);color:var(--accent)}
@media (max-width:600px){.intro{flex-direction:column;gap:14px}.intro .logo{width:56px;height:56px}.home{padding-top:14px;gap:26px}.home h1{font-size:32px}}
</style>'''
# Home page: the same groups as the menu, each with a one-line summary, its main page and the deeper pages
_hicons = {**_di.all_icons(30), **_ti.all_icons(30), **{"pw_" + k: v for k, v in _pi.all_icons(30).items()}, **{"ct_" + k: v for k, v in _ci.all_icons(30).items()}, **{"ce_" + k: v for k, v in _cei.all_icons(30).items()}}
HOME_GROUPS = [
    ("Budgets", "ledger", BUDGET_UPDATED, "Where the money comes from and where it goes, for Indianapolis and Beech Grove.",
     [("/budget", "City budget explorer", "Nine years of spending and all 35 departments in the $1.898B 2027 budget"),
      ("/budget/vs-actual", "Budgeted vs. spent", "Proposed, adopted and actually spent, 2017 to 2027"),
      ("/budget/annual-report", "Audited finances", "Ten years of audited results: savings, $2.2B of debt, pensions"),
      ("/beech-grove-budget", "Beech Grove budget", "Every department and fund in the $19.7M 2027 budget")]),
    ("City Council", "ballot", VOTES_UPDATED, "How the Council votes, how your councilor compares to you, and how the city votes.",
     [("/find-my-district", "Find your council district", "Look up an address to get your councilor and how to reach them"),
      ("/council-votes", "How your councilor voted", "Every roll-call vote since 2021, by councilor and topic"),
      ("/council-quiz", "Which councilor votes like you?", "A five-minute quiz built from real contested votes"),
      ("/council-votes/focus", "What the Council acts on", "Every proposal since 2020 by kind, year and committee"),
      ("/turnout", "How Indianapolis votes", "Turnout and margins in 621 precincts across six elections")]),
    ("Streets", "light", TS_UPDATED, "Traffic deaths since 2016, the most dangerous streets, and what the city is doing about them.",
     [("/traffic-safety", "Are streets getting safer?", "Deaths by year and district against the goal of zero by 2035"),
      ("/traffic-safety/map", "Crash map", "Every death since 2016; look up any address"),
      ("/traffic-safety/streets", "Most dangerous streets", "The 166 stretches with the most severe crashes"),
      ("/traffic-safety/walking-biking", "Walking and biking", "When and where people on foot are killed, and why darkness matters"),
      ("/traffic-safety/decisions", "Decisions and money", "Council votes, speed-limit cuts and federal projects built"),
      ("/traffic-safety/plan", "Vision Zero plan", "Where each of the plan's 83 action items stands"),
      ("/traffic-safety/intersection-studies", "Intersection studies", "What engineers found at 13 Marion County intersections"),
      ("/traffic-safety/interstates", "Interstate plans", "Five studies and projects for I-65, I-70 and I-465, and what each would do")]),
    ("Contracts", "ct_contract", CT_UPDATED, "Who the city and county hire: every contract posted since 2007, by vendor and department, with the documents.",
     [("/contracts", "Who gets city contracts", "The largest vendors and departments, and what the records say about bidding"),
      ("/contracts/vendors", "Look up a vendor", "Every contract a company has with the city, with each document"),
      ("/contracts/departments", "By department", "Each department's biggest vendors and kinds of contracts"),
      ("/contracts/amendments", "Contracts that grew", "Contracts whose amounts went up after signing"),
      ("/contracts/money-in-politics", "Money in politics", "Where the campaign finance records are, and what's coming")]),
    ("Public Works", "pw_cone", PW_UPDATED, "Paving, potholes and road work: whether the city is keeping up with its streets, and what's happening on yours.",
     [("/public-works", "Is the city keeping up?", "Share of pavement repaved each year, repair times, and benchmarks"),
      ("/public-works/my-street", "My street", "When nearby streets were repaved, open requests, and road work coming"),
      ("/public-works/repairs", "Potholes and repairs", "Requests and close times for all 25 council districts"),
      ("/public-works/paving", "Paving by district", "Every street on a map, colored by the year it was last paved"),
      ("/public-works/road-projects", "Road projects", "Every project in the city's road closure system, updated hourly"),
      ("/road-funding", "How roads are funded", "Gas tax to pothole: the state formulas, and what Indianapolis and Beech Grove get"),
      ("/transit", "Bus service by district", "Ridership since 2002, the route map, and who lives near a stop")]),
    ("Neighborhoods", "ce_people", CE_UPDATED, "Who lives in each council district, from Census survey estimates, next to Marion County as a whole.",
     [("/census", "Who lives in each district", "Income, poverty, renters, ages, commuting and internet access, with margins of error"),
      ("/census/tracts", "Census tract map", "Every measure for all 253 tracts, flagged where margins are wide"),
      ("/census/change", "How districts changed", "Income, rent and poverty now compared with five years earlier"),
      ("/health", "Health by district", "CDC estimates of diabetes, insurance, food insecurity and more"),
      ("/jobs", "Jobs by district", "Where the jobs are, and how many are near a frequent bus"),
      ("/schools", "Schools by district", "Enrollment, test results and absence at public and charter schools"),
      ("/housing", "Vacant and blighted homes", "The city's vacant list and building code cases, by tract and district"),
      ("/housing/prices", "Home prices and incomes", "Home values and rents against what households nearby earn"),
      ("/housing/owners", "Out-of-state owners", "Share of homes whose owner gets mail outside Indiana"),
      ("/housing/rent", "Rent and evictions", "Eviction filings by district, affordable rentals and subsidized housing"),
      ("/housing/homelessness", "Homelessness", "The yearly count, shelter beds and homeless students"),
      ("/housing/camping", "Camping law", "What the state's ban on sleeping outside says, and what the city is doing")]),
    ("Finance", "money", TIF_UPDATED, "Tax increment financing: the property taxes set aside in special districts, and what they pay for.",
     [("/tif", "TIF explorer", "Every district in the county, rated and mapped"),
      ("/tif/money", "TIF money in and out", "Ten years of what each district took in and spent"),
      ("/tif/debt", "TIF borrowing and debt", "Every bond, and how much TIF money goes to paying it off")]),
    ("Police", "camera", PD_UPDATED, "IMPD records on crime, response times, force and spending.",
     [("/police", "Police overview", "The main figure from each police page, with its limit"),
      ("/police/records", "Police accountability", "Use of force, shootings, complaints and discipline, from city records"),
      ("/police/funding", "Police funding", "Budget, spending, staffing and contracts"),
      ("/police/response-times", "Police response times", "How long officers take to arrive, by council district"),
      ("/police/crime", "Crime by district", "Violent and property crime reports, 2023 to 2025"),
      ("/police/clearance", "Cases cleared", "How many crime reports end in an arrest or are otherwise closed"),
      ("/police/traffic-tickets", "Traffic tickets", "What drivers were ticketed and warned for, and where"),
      ("/police/force-by-district", "Force by district", "Where police reported using force, 2023 to 2025"),
      ("/police/other-cities", "Beech Grove, Lawrence, Speedway", "Crime, clearances and police spending in the cities with their own police"),
      ("/police/sheriff", "Marion County Sheriff", "The jail, the courts and what the office costs"),
      ("/police/data-inconsistencies", "Data inconsistencies", "Gaps and odd figures to check before drawing conclusions"),
      ("/police/records-request", "Ask for police records", "Where to send a request and what to ask for")]),
    ("Flock", "camera", FLOCK_UPDATED, "A local guide to Flock license plate readers: where things stand, what could change and how to take part.",
     [("/flock", "Flock in Indianapolis", "Camera map by council district, key numbers and how we got here"),
      ("/flock/proposal-395", "Proposal 395", "What the new council ordinance would and would not do"),
      ("/flock/options", "Options for rules", "Possible safeguards and the questions each raises"),
      ("/flock/experts", "What experts recommend", "ACLU, EFF and security researchers, and Flock's response"),
      ("/flock/get-involved", "Get involved", "Meetings, contacts and records requests"),
      ("/flock/prices", "Price list", "What each Flock item costs under the city contract"),
      ("/flock/record", "Full record", "Every plate reader approval, the money and the open questions"),
      ("/flock-cancellations", "How cities dropped Flock", "Campaigns that ended contracts, and what they didn't win")]),
]
home_groups = '<section class="groups" aria-label="Research by topic">' + "".join(
    f'<div class="grp"><div class="grp-h">{_hicons[icon]}<h2><a href="{items[0][0]}">{html.escape(g)}</a></h2><span class="upd">Updated {html.escape(upd)}</span></div>'
    f'<p class="grp-s">{html.escape(blurb)}</p><ul>'
    + "".join(f'<li><a href="{h}">{html.escape(t)}</a><span>{html.escape(d)}</span></li>' for h, t, d in items) + "</ul></div>"
    for g, icon, upd, blurb, items in HOME_GROUPS) + "</section>"
tour_cards = "".join(
    f'<h2 class="ask-g">{html.escape(g)}</h2><ul class="ask">' + "".join(
        f'<li><a href="{t["steps"][0]["url"]}?tour={k}&amp;stop=1"><b>{html.escape(t["q"])}</b><span>{html.escape(t["d"])}</span>'
        f'<em>Start · {len(t["steps"])} short stops</em></a></li>' for k, t in _tours_web.items() if t["g"] == g) + "</ul>"
    for g in dict.fromkeys(t["g"] for t in _tours_web.values()))
home_body = f'''<main class="home">
  <section class="intro">
    <img class="logo" src="/assets/apple-touch-icon.png" width="120" height="120" alt="My Friend Fred, for City Council, District 19">
    <div>
      <div class="eyebrow">Fred Miller · District 19 · Beech Grove and Garfield Park</div>
      <h1>What do you want to know about your city?</h1>
      <p class="lede">Pick a question. I'll walk you through the public records one stop at a time and tell you what to look for, and what they can't tell you.</p>
    </div>
  </section>
  <section id="questions" aria-label="Guided tours">
    {tour_cards}
    <p class="skip"><a href="#dashboards">Or skip the tour and go straight to the dashboards ↓</a></p>
  </section>
  <!--notice-->
  <h2 id="dashboards" style="font-size:26px;margin-bottom:-18px">All the dashboards</h2>
  <section class="d19" aria-label="Start with District 19">
    <h2>Start with District 19</h2>
    <div class="d19-links">
      <a href="/beech-grove-budget">Beech Grove's budget, line by line</a>
      <a href="/traffic-safety/map?district=19">Every crash in District 19 since 2023</a>
      <a href="/traffic-safety/streets?district=19">The most dangerous streets in District 19</a>
      <a href="/turnout">How District 19 votes, precinct by precinct</a>
      <a href="/budget">Where Indianapolis's $1.9 billion goes</a>
    </div>
  </section>
{home_groups}
  <section>
    <h2 style="font-size:26px;margin-bottom:14px">How these are made</h2>
    <div class="how">
      <div><h3>Public sources only</h3><p>Budget books, board meeting packets, city web pages and published news. Every page links to what it used.</p></div>
      <div><h3>Drafted with AI</h3><p>An AI assistant (Claude) pulled the numbers from source PDFs, wrote the summaries and built the pages. Totals were cross-checked against the documents' own summary tables.</p></div>
      <div><h3>Not verified line by line</h3><p>Descriptions and interpretations can be wrong. Where something is uncertain, the page says so. Check the source before citing anything.</p></div>
    </div>
  </section>
  <section class="who">
    <h2 style="font-size:26px;margin-bottom:14px">Who's behind this</h2>
    <p>I'm Fred Miller. I've owned a home in Garfield Park since 2017. I'm a working musician, the son of a disabled Air Force veteran, and I spent over a decade in marketing technology before leaving it. Since 2024 my videos as MFFRED have covered utility bills, housing rules and how the city spends our money, and one has passed 2.5 million views.</p>
    <p>I'm running for City-County Council in District 19 (Beech Grove and Garfield Park), and these pages are part of that: I think people deserve to see how their government works before they're asked to vote on who runs it. The research sticks to public records and says where it's unsure, whatever you think of me.</p>
    <div class="cta"><a class="btn" href="https://www.myfriendfred.org/" target="_blank" rel="noopener">Meet Fred at myfriendfred.org</a><a class="btn alt" href="mailto:fred@myfriendfred.org">Email Fred</a></div>
  </section>
</main>'''
# The home page is as current as its newest section
HOME_UPDATED = max((g[2] for g in HOME_GROUPS), key=lambda d: datetime.datetime.strptime(d, "%B %d, %Y"))
home = (head("My Friend Fred Research Docs", "Research by Fred Miller, candidate for City-County Council in District 19, on how Indianapolis and Marion County government spends money and makes decisions: budgets, Council votes, traffic safety and public records.")
        + home_css + "</head>\n<body>\n" + bar("home") + home_body.replace("<!--notice-->", notice("/", HOME_UPDATED)) + foot(HOME_UPDATED) + "\n</body>\n</html>\n")
(ROOT / "index.html").write_text(theme(home, '<main class="home"', "My Friend Fred Research Docs"))
# ---------- My year on Instagram (/year-in-review) ----------
# A swipeable slide deck about Fred's own account, not research: no AI notice. Source _src/year-in-review.html (self-contained
# page; its photos are _src/year-in-review-data/thumbs/*.jpg, copied to /year-in-review/thumbs/). The site bar sits above the deck.
YIR_PAGE = (SRC / "year-in-review.html").read_text()
YIR_PAGE = YIR_PAGE.replace("<head>", "<head>\n" + '<link rel="icon" href="/favicon.ico" sizes="any">\n<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">\n<link rel="stylesheet" href="/assets/site.css">', 1)
YIR_PAGE = YIR_PAGE.replace("<body>\n", "<body>\n" + bar("yir") + "\n", 1)
YIR_PAGE = YIR_PAGE.replace('<nav class="pips"', '<div class="paid">Paid for by My Friend Fred for Indy.</div>\n<nav class="pips"', 1)
YIR_PAGE = YIR_PAGE.replace("</style>", ".paid{flex:none;text-align:center;font-size:11px;color:var(--ymuted);background:var(--sky);padding:3px 8px 0}\nbody{padding:0}\n.site-bar{flex:none;width:100%;max-width:none;margin:0;padding:2px 12px;gap:0 12px;background:var(--sky);border-bottom:1px solid var(--navy);line-height:1.3}\n.site-bar .brand{font:400 14px/26px var(--title);color:var(--navy)}\n.site-bar nav{gap:0 4px;font-size:13px}\n.site-bar nav a,.site-bar summary{color:var(--navy)}\n.site-bar .nav-group summary{padding:1px 7px;margin:0}\n.site-bar nav a.retro-link{margin:2px 4px 2px 8px;padding:4px 7px !important;font-size:10.5px}\n</style>", 1)
(ROOT / "year-in-review").mkdir(exist_ok=True)
(ROOT / "year-in-review" / "index.html").write_text(YIR_PAGE)
shutil.copytree(SRC / "year-in-review-data" / "thumbs", ROOT / "year-in-review" / "thumbs", dirs_exist_ok=True)

# ---------- Crew interest form ----------
# Questions, options and labels come from lib/crew-options.json, the same file api/crew.js validates
# against, so the form and the server can't drift. The page has no AI notice on purpose: it isn't research.
CREW = json.loads((ROOT / "lib" / "crew-options.json").read_text())
CREW_REQ = '<span class="cf-req">Required</span>'

def crew_field(q):
    qid = q["id"]
    label = html.escape(q["label"])
    req_mark = (" " + CREW_REQ) if q.get("required") else ""
    err = '<p class="cf-err" id="err-' + qid + '" hidden></p>'
    if q["type"] in ("text", "email", "zip", "phone"):
        is_email = q["type"] == "email"
        is_zip = q["type"] == "zip"
        is_phone = q["type"] == "phone"
        input_type = "email" if is_email else ("tel" if is_phone else "text")
        attrs = ' type="' + input_type + '" name="' + qid + '" id="f-' + qid + '"'
        if is_zip:
            attrs += ' inputmode="numeric"'
        max_len = CREW["maxEmailLength"] if is_email else (5 if is_zip else (20 if is_phone else CREW["maxTextLength"]))
        attrs += ' autocomplete="' + q.get("autocomplete", "off") + '" maxlength="' + str(max_len) + '"'
        attrs += ' aria-describedby="err-' + qid + '"' + (' aria-required="true"' if q.get("required") else "")
        return ('<div class="cf-field" id="field-' + qid + '"><label for="f-' + qid + '">' + label + req_mark + '</label>'
                + '<input' + attrs + '>' + err + '</div>')
    kind = "checkbox" if q["type"] in ("checkbox", "consent") else "radio"
    opts = "".join(
        '<label class="cf-opt"><input type="' + kind + '" name="' + qid + '" id="f-' + qid + '-' + str(i) + '" value="' + html.escape(o) + '">'
        '<span>' + html.escape(o) + '</span></label>'
        for i, o in enumerate(q["options"]))
    return ('<fieldset class="cf-field cf-group" id="field-' + qid + '" aria-describedby="err-' + qid + '">'
            + '<legend>' + label + req_mark + '</legend><div class="cf-opts">' + opts + '</div>' + err + '</fieldset>')

crew_fields = "\n".join(crew_field(q) for q in CREW["questions"])
crew_css = '''<style>
.crew{max-width:720px;margin:0 auto;padding-top:28px;display:flex;flex-direction:column;gap:20px}
.crew h1{font-family:var(--ps-title,Georgia,serif);font-weight:400;font-size:clamp(32px,5.5vw,46px);line-height:1.05;margin:0}
.crew .eyebrow{font-size:12px;font-weight:600;letter-spacing:.09em;text-transform:uppercase;color:var(--ps-green-ink,#0b6b44)}
.crew .lede{max-width:64ch;margin:0;color:var(--ink-2,#333);font-size:17px}
.crew .intro{display:flex;flex-direction:column;gap:14px}
.crew .intro p{margin:0;font-size:17px;line-height:1.65;max-width:62ch;color:#0f1830}
.crew .intro .lede{font-size:19px;line-height:1.5;color:var(--ps-navy,#1d2a4a)}
.crew-form{display:flex;flex-direction:column;gap:18px;background:var(--ps-cream,#fffdf3);border:1px solid var(--ps-navy,#1d2a4a);box-shadow:var(--ps-drop-window,none);padding:22px 20px}
.cf-field{display:flex;flex-direction:column;gap:8px;min-width:0;border:0;margin:0;padding:0}
.cf-field>label,.cf-field>legend{font-weight:600;font-size:16px;padding:0;margin:0 0 4px;color:var(--ps-navy,#1d2a4a)}
.cf-req{font-size:12px;font-weight:600;color:var(--ps-green-ink,#0b6b44);margin-left:6px;letter-spacing:.02em}
.cf-field input[type=text],.cf-field input[type=email]{font:inherit;font-size:16px;padding:10px 12px;border:1px solid var(--ps-navy,#1d2a4a);background:#fff;color:var(--ps-navy,#1d2a4a);width:100%;max-width:100%;border-radius:0;box-sizing:border-box}
.cf-opts{display:flex;flex-direction:column;gap:6px}
.cf-opt{display:flex;gap:10px;align-items:flex-start;font-size:15px;line-height:1.4;cursor:pointer;padding:6px 8px;border:1px solid transparent}
.cf-opt input{margin:3px 0 0;width:18px;height:18px;flex:none;accent-color:var(--ps-green-ink,#0b6b44)}
.cf-opt:hover{background:rgba(29,42,74,.05)}
.crew input:focus-visible,.crew button:focus-visible{outline:3px solid #ffb000;outline-offset:2px}
.cf-field.is-invalid .cf-opts,.cf-field.is-invalid input[type=text],.cf-field.is-invalid input[type=email]{border-color:#b3261e;box-shadow:0 0 0 1px #b3261e}
.cf-err{margin:0;font-size:14px;font-weight:600;color:#b3261e}
.cf-err[hidden]{display:none}
.cf-hp{position:absolute;left:-10000px;top:auto;width:1px;height:1px;overflow:hidden}
.cf-status{margin:0;padding:12px 14px;border:2px solid #b3261e;background:#fff;color:#b3261e;font-weight:600}
.cf-status[hidden]{display:none}
.cf-submit{font:inherit;font-size:17px;font-weight:700;padding:12px 18px;align-self:flex-start;background:var(--ps-green-ink,#0b6b44);color:#fff;border:1px solid var(--ps-navy,#1d2a4a);cursor:pointer;min-height:44px}
.cf-submit:hover{filter:brightness(1.08)}
.cf-submit:disabled{opacity:.6;cursor:progress}
.crew-thanks{background:var(--ps-cream,#fffdf3);border:1px solid var(--ps-navy,#1d2a4a);border-top:4px solid var(--ps-green,#0b6b44);padding:22px 20px}
.crew-thanks[hidden],.crew-form[hidden]{display:none}
.crew-thanks h2{margin:0 0 8px;font-family:var(--ps-title,Georgia,serif);font-weight:400;font-size:28px}
.crew-thanks p{margin:0;font-size:16px}
</style>'''

crew_body = '''<main class="crew" id="top">
  <p class="eyebrow">Crew call</p>
  <h1>Join the Production</h1>
  <div class="intro">
    <p class="lede">Sound Bites is a tiny desk style video series with a podcast, made with World Famous Hotboys, the Indianapolis hot chicken spot that also hosts live music. Local artists perform, and we film and record every session.</p>
    <p>Each session is shot with 3 cameras and recorded live through a Zoom LiveTrak L8 mixer, so the room stays small and the sound stays real. We’re looking for camera operators, sound engineers, editors, and anyone else who wants to help make it. A few of you will have the chance to take turns producing your own episodes with real creative freedom.</p>
    <p>Cameras and the mixer are provided. If you’d rather use your own camera, you’re welcome to. You don’t need to be a pro, and if you’re newer and want to learn on a real shoot, tell us that too.</p>
    <p>This form takes about 3 minutes and it’s all multiple choice, except your name, email and zip code. Sessions are filmed and recorded, and the video and audio may be published online.</p>
  </div>

  <form class="crew-form" id="crew-form" action="/api/crew" method="post" novalidate>
    <div class="cf-hp" aria-hidden="true">
      <label>Company website (leave this blank)
        <input type="text" name="company_website" tabindex="-1" autocomplete="off">
      </label>
    </div>
    <div id="crew-status" class="cf-status" role="alert" tabindex="-1" hidden></div>
''' + crew_fields + '''
    <button type="submit" class="cf-submit">Send my interest</button>
  </form>

  <section class="crew-thanks" id="crew-thanks" tabindex="-1" hidden>
    <h2>Thanks, we will be in touch.</h2>
    <p>Your answers are in. We will reach out by email when there is a shoot that fits what you told us.</p>
  </section>
</main>
<script src="/assets/crew.js" defer></script>'''

(ROOT / "crew").mkdir(exist_ok=True)
crew_page = (head("Join the Production", "Crew call for a tiny desk style video series and podcast: camera, sound and editing roles. Takes about 3 minutes.")
             + crew_css + "</head>\n<body>\n" + bar("") + crew_body + '\n<footer class="site-foot"><b>Paid for by My Friend Fred for Indy.</b></footer>\n</body>\n</html>\n')
# theme() loads the Pinstripe window styles and turns <main class="crew"> into a titled window, as on /flock.
(ROOT / "crew" / "index.html").write_text(theme(crew_page, '<main class="crew"', "Join the Production"))

print("built", [p.relative_to(ROOT).as_posix() for p in ROOT.rglob("index.html")])
