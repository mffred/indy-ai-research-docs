"""Builds the static site from _src into the site root. Run: python3 _src/build.py"""
import pathlib, markdown, re, html, urllib.parse, json, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "_src"
UPDATED = "September 28, 2026"  # default "last updated" date; pages updated since carry their own below
VOTES_UPDATED = "November 23, 2026"
FLOCK_UPDATED = "December 7, 2026"
CANCEL_UPDATED = "November 23, 2026"
BUDGET_UPDATED = "November 23, 2026"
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

# Site menu: grouped dropdowns, in the order Fred chose. Each entry is (href, label, key); key matches bar(current).
NAV_GROUPS = [
    ("Flock", [("/flock", "Flock in Indianapolis", "flock"), ("/flock/proposal-395", "Proposal 395", "flock-395"), ("/flock/options", "Options for rules", "flock-options"), ("/flock/experts", "What experts recommend", "flock-experts"), ("/flock/get-involved", "Get involved", "flock-involved"), ("/flock/prices", "Price list", "flock-prices"), ("/flock/record", "Full record", "flock-record"), ("/flock-cancellations", "How cities dropped Flock", "cancel")]),
    ("City Council", [("/council-votes", "Council votes", "votes"), ("/council-quiz", "Councilor quiz", "quiz"), ("/turnout", "Election map", "citymap")]),
    ("Budgets", [("/budget", "City budget", "budget"), ("/budget/vs-actual", "Budget vs. actual", "budget-vs"), ("/budget/annual-report", "Audited finances", "budget-audit"), ("/beech-grove-budget", "Beech Grove budget", "bg")]),
    ("Finance", [("/tif", "TIF districts", "tif"), ("/tif/money", "TIF money in and out", "tif-money"), ("/tif/debt", "TIF borrowing and debt", "tif-debt")]),
    ("Streets", [("/traffic-safety", "Traffic safety", "ts"), ("/traffic-safety/map", "Crash map", "ts-map"), ("/traffic-safety/streets", "Most dangerous streets", "ts-streets"), ("/traffic-safety/walking-biking", "Walking and biking", "ts-walk"), ("/traffic-safety/decisions", "Safety decisions and money", "ts-decisions"), ("/traffic-safety/plan", "Vision Zero plan", "ts-plan"), ("/traffic-safety/intersection-studies", "Intersection safety studies", "ts-studies"), ("/traffic-safety/interstates", "Interstate plans", "ts-propel")]),
    ("Contracts", [("/contracts", "Who gets city contracts", "ct"), ("/contracts/vendors", "Look up a vendor", "ct-vendors"), ("/contracts/departments", "Contracts by department", "ct-depts"), ("/contracts/amendments", "Contracts that grew", "ct-amend"), ("/contracts/money-in-politics", "Money in politics", "ct-politics")]),
    ("Public Works", [("/public-works", "Is the city keeping up?", "pw"), ("/public-works/my-street", "My street", "pw-street"), ("/public-works/repairs", "Potholes and repairs", "pw-repairs"), ("/public-works/paving", "Paving by district", "pw-paving"), ("/public-works/road-projects", "Road projects", "pw-roads"), ("/road-funding", "How roads are funded", "road-funding")]),
    ("Neighborhoods", [("/census", "Who lives in each district", "ce"), ("/census/tracts", "Census tract map", "ce-tracts")]),
    ("Social", [("https://www.instagram.com/mffred/", "Instagram @mffred", "ig"), ("https://www.youtube.com/@mffred", "YouTube @mffred", "yt"), ("https://www.tiktok.com/@mffred3", "TikTok @mffred3", "tt"), ("/year-in-review", "My year on Instagram", "yir")]),
]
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
    "@media (max-width:700px){.site-bar .nav-group .menu{position:static;box-shadow:none;min-width:0;margin:0 0 4px}"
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
    "g.forEach(function(d){d.addEventListener('toggle',function(){if(d.open)g.forEach(function(o){if(o!==d)o.open=false})})});"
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

def bar(current):
    cur = ' aria-current="page"'
    groups = []
    for name, links in NAV_GROUPS:
        # Every TIF page (research, findings, contribute too) lights up the Finance menu
        here = (any(k == current for _, _, k in links) or (name == "Finance" and current.startswith("tif"))
                or (name == "Budgets" and current.startswith("budget")))
        items = "".join(f'<a href="{h}"{cur if k == current else ""}{" target=_blank rel=noopener" if h.startswith("http") else ""}>{t}</a>' for h, t, k in links)
        groups.append(f'<details class="nav-group{" has-current" if here else ""}"><summary>{name}</summary><div class="menu">{items}</div></details>')
    nav = f'<a href="/"{cur if current == "home" else ""}>All docs</a>' + "".join(groups)
    # "Retro mode" opens /desktop, which shows these same pages inside windows; there the bar is hidden (in-desktop).
    inframe = '<style>' + _cur.stylesheet("html.in-desktop") + 'html.in-desktop .site-bar{display:none!important}@media (max-width:700px){.site-bar a.retro-link{display:none!important}}</style><script>try{if(window.top!==window&&window.top.location.pathname.indexOf("/desktop")===0)document.documentElement.classList.add("in-desktop")}catch(e){}</script>'
    return f'{inframe}{NAV_CSS}<header class="site-bar"><a class="brand" href="/">My Friend Fred Research Docs</a><button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav" aria-label="Open menu"><span></span><span></span><span></span></button><nav id="site-nav" aria-label="Site">{nav}<a class="retro-link" href="/desktop" title="Browse this site on a retro computer desktop">Retro mode</a></nav></header>{NAV_JS}'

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
for _pref, _file in (("ts_", "traffic-icons.py"), ("pw_", "public-works-icons.py"), ("ct_", "contracts-icons.py"), ("ce_", "census-icons.py")):
    _s = _ilu.spec_from_file_location(_file[:-3].replace("-", "_"), SRC / _file); _m = _ilu.module_from_spec(_s); _s.loader.exec_module(_m)
    _icons.update({_pref + k: v for k, v in _m.all_icons(32).items()})
d = (SRC / "desktop.html").read_text()
d = d.replace("/*__CURSORS__*/", _cur.stylesheet("html"))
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
lookup_js = (SRC / "flock-lookup.js").read_text().replace("__DATA__", json.dumps(fd, separators=(",", ":")).replace("</", "<\\/"))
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
RF_UPDATED = "December 3, 2026"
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

# ---------- Budget pages: one sub-menu across /budget, /budget/vs-actual, /budget/annual-report, /budget/contribute ----------
BUDGET_PAGES = [("budget", "/budget", "Budget explorer", "money"), ("budget-vs", "/budget/vs-actual", "Budget vs. actual", "ledger"),
                ("budget-audit", "/budget/annual-report", "Audited finances", "badge"), ("budget-contribute", "/budget/contribute", "Help improve this", "contribute")]
_bicons = _di.all_icons(18)
SUBNAV_CSS = ("<style>.subnav{display:flex;flex-wrap:wrap;gap:6px;margin:0}"
              ".subnav a{display:inline-flex;align-items:center;gap:7px;font-size:14px;font-weight:600;padding:6px 12px;border:1px solid var(--axis);border-radius:6px;background:var(--surface);color:var(--ink);text-decoration:none}"
              ".subnav a[aria-current=\"page\"]{background:var(--accent);border-color:var(--accent);color:#fff}"
              ".subnav a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.px{flex:none;image-rendering:pixelated}</style>")
def budget_subnav(current):
    cur = ' aria-current="page"'
    links = "".join(f'<a href="{h}"{cur if k == current else ""}>{_bicons[i]}{t}</a>' for k, h, t, i in BUDGET_PAGES)
    return f'{SUBNAV_CSS}<nav class="subnav" aria-label="Budget explorer pages">{links}</nav>'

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

# ---------- Budget page ----------
b = (SRC / "budget.html").read_text()
title_m = re.search(r"<title>.*?</title>", b)
b = b.replace(title_m.group(0), "")
b = re.sub(r'<link rel="preconnect"[^>]*>\s*<link rel="stylesheet" href="https://fonts.googleapis.com[^>]*>', "", b, count=1)
b = b.replace("padding-inline:16px;padding-block:28px 56px", "padding-inline:16px;padding-block:0 56px")
# Footer first: it goes before the page's own script, and the site bar added next has scripts of its own
b = re.sub(r"(<script>)", FOOT + r"\n\1", b, count=1)
b = b.replace('<div class="wrap">', bar("budget") + notice("/budget", BUDGET_UPDATED) + '<div class="wrap" style="padding-top:20px">' + budget_subnav("budget"), 1)
budget = (head("Indianapolis Budget Explorer", "Nine years of Indianapolis and Marion County spending and a clickable breakdown of all 35 departments in the 2027 adopted budget.")
          + b.split("<style>", 1)[0] + "<style>" + b.split("<style>", 1)[1].split("</style>", 1)[0] + "</style>\n</head>\n<body>\n"
          + b.split("</style>", 1)[1] + "\n</body>\n</html>\n")
(ROOT / "budget" / "index.html").write_text(theme(budget, '<div class="wrap"', "City Budget"))

# ---------- Beech Grove budget page ----------
# Data: _src/beech-grove-data/data.json (from make_data.py, parsed from the city's own Form 1/Form 2 PDFs),
# embedded inline. The shared stylesheet is lifted from the Indianapolis budget page so the two stay in step.
BG_UPDATED = "October 21, 2026"
bg = (SRC / "beech-grove.html").read_text()
bg = bg.replace("/*BUDGET_CSS*/", (SRC / "budget.html").read_text().split("<style>", 1)[1].split("</style>", 1)[0])
bg = bg.replace("__BG_DATA__", (SRC / "beech-grove-data" / "data.json").read_text()).replace("__BG_HIST__", (SRC / "beech-grove-data" / "history.json").read_text())
bg = re.sub(r"<title>.*?</title>", "", bg, count=1)
bg = re.sub(r'<link rel="preconnect"[^>]*>\s*<link rel="stylesheet" href="https://fonts.googleapis.com[^>]*>', "", bg, count=1)
bg = bg.replace("padding-inline:16px;padding-block:28px 56px", "padding-inline:16px;padding-block:0 56px")
bg = "<style>" + bg.split("<style>", 1)[1]
bg = bg.replace("<header>", '<div class="wrap" style="padding-top:28px">\n<header>', 1)
bg = bg.replace('<div class="tip" id="tip" hidden></div>', FOOT + '\n</div>\n<div class="tip" id="tip" hidden></div>', 1)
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
TIF_UPDATED = "November 30, 2026"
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
TS_UPDATED = "December 2, 2026"
(ROOT / "traffic-safety" / "d").mkdir(parents=True, exist_ok=True)
for f in ("data.json", "walk.json", "decisions.json", "studies.json", "plan.json", "propel.json"):
    shutil.copyfile(SRC / "traffic-data" / f, ROOT / "traffic-safety" / f)
for f in (SRC / "traffic-data" / "d").glob("*.json"):
    shutil.copyfile(f, ROOT / "traffic-safety" / "d" / f.name)
_tspec = _ilu.spec_from_file_location("traffic_icons", SRC / "traffic-icons.py"); _ti = _ilu.module_from_spec(_tspec); _tspec.loader.exec_module(_ti)
_tsicons = _ti.all_icons(18)
tsrc = re.sub(r"<!--I:(\w+)-->", lambda m: _tsicons[m.group(1)], (SRC / "traffic.html").read_text())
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
PW_UPDATED = "December 2, 2026"
(ROOT / "public-works" / "p").mkdir(parents=True, exist_ok=True)
for f in ("data.json", "projects.json"):
    shutil.copyfile(SRC / "public-works-data" / f, ROOT / "public-works" / f)
for f in (SRC / "public-works-data" / "p").glob("*.json"):
    shutil.copyfile(f, ROOT / "public-works" / "p" / f.name)
_pspec = _ilu.spec_from_file_location("public_works_icons", SRC / "public-works-icons.py"); _pi = _ilu.module_from_spec(_pspec); _pspec.loader.exec_module(_pi)
_pwicons = _pi.all_icons(18)
psrc = re.sub(r"<!--I:(\w+)-->", lambda m: _pwicons[m.group(1)], (SRC / "public-works.html").read_text())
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
    pw_page = (head(title, desc) + pg.split("<main", 1)[0] + "</head>\n<body>\n" + bar(navkey) + notice(path, PW_UPDATED)
               + "<main" + pg.split("<main", 1)[1].replace("</main>", foot(PW_UPDATED) + "\n</main>", 1) + "\n</body>\n</html>\n")
    out_dir = ROOT / "public-works" / sub if sub else ROOT / "public-works"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(theme(pw_page, '<main class="dt', "Public Works").replace('<main class="dt data-ps-title="Public Works"', '<main data-ps-title="Public Works" class="dt', 1))

# ---------- City contracts pages (/contracts) ----------
# Data: _src/contracts-data/ (built by _src/contracts-data/build.py from the city's public contract search).
CT_UPDATED = "December 2, 2026"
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
CE_UPDATED = "December 2, 2026"
(ROOT / "census").mkdir(parents=True, exist_ok=True)
for f in ("data.json", "tracts.json"):
    shutil.copyfile(SRC / "census-data" / f, ROOT / "census" / f)
_cespec = _ilu.spec_from_file_location("census_icons", SRC / "census-icons.py"); _cei = _ilu.module_from_spec(_cespec); _cespec.loader.exec_module(_cei)
_ceicons = _cei.all_icons(18)
cesrc = re.sub(r"<!--I:(\w+)-->", lambda m: _ceicons[m.group(1)], (SRC / "census.html").read_text())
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
     "topics": TOPIC_NAMES, "props": props, "meetings": meetings, "votes": rows}, separators=(",", ":")))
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


# ---------- Countywide turnout map (/turnout) ----------
# Data: _src/turnout-data/city/ (built by _src/turnout-data/build_city.py): data.json has district outlines and every
# precinct's numbers; d/<n>.json has one district's precinct shapes and roads, loaded when someone clicks into it.
CITYMAP_UPDATED = "November 23, 2026"
import shutil
(ROOT / "turnout" / "d").mkdir(parents=True, exist_ok=True)
shutil.copyfile(SRC / "turnout-data" / "city" / "data.json", ROOT / "turnout" / "data.json")
for f in (SRC / "turnout-data" / "city" / "d").glob("*.json"):
    shutil.copyfile(f, ROOT / "turnout" / "d" / f.name)
cp = (SRC / "turnout-city.html").read_text()
city_page = (head("How Indianapolis Votes", "Turnout, party margins and the 2023 mayor's race for all 621 Marion County precincts across six elections, 2023 to 2026, by City-County Council district.")
             + "</head>\n<body>\n" + bar("citymap") + notice("/turnout", CITYMAP_UPDATED) + cp + foot(CITYMAP_UPDATED) + "\n</body>\n</html>\n")
(ROOT / "turnout" / "index.html").write_text(theme(city_page, '<main class="dt"', "Election Map"))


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
.d19 h2{font-size:22px;margin-bottom:10px}
.d19-links{display:flex;flex-wrap:wrap;gap:8px}
.d19-links a{font-size:14.5px;font-weight:600;padding:7px 12px;border:1px solid var(--line);border-radius:6px;background:var(--surface);color:var(--ink);text-decoration:none}
.d19-links a:hover{border-color:var(--accent);color:var(--accent)}
@media (max-width:600px){.intro{flex-direction:column;gap:14px}.intro .logo{width:88px;height:88px}}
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
     [("/council-votes", "How your councilor voted", "Every roll-call vote since 2021, by councilor and topic"),
      ("/council-quiz", "Which councilor votes like you?", "A five-minute quiz built from real contested votes"),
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
      ("/road-funding", "How roads are funded", "Gas tax to pothole: the state formulas, and what Indianapolis and Beech Grove get")]),
    ("Neighborhoods", "ce_people", CE_UPDATED, "Who lives in each council district, from Census survey estimates, next to Marion County as a whole.",
     [("/census", "Who lives in each district", "Income, poverty, renters, ages, commuting and internet access, with margins of error"),
      ("/census/tracts", "Census tract map", "Every measure for all 253 tracts, flagged where margins are wide")]),
    ("Finance", "money", TIF_UPDATED, "Tax increment financing: the property taxes set aside in special districts, and what they pay for.",
     [("/tif", "TIF explorer", "Every district in the county, rated and mapped"),
      ("/tif/money", "TIF money in and out", "Ten years of what each district took in and spent"),
      ("/tif/debt", "TIF borrowing and debt", "Every bond, and how much TIF money goes to paying it off")]),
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
home_body = f'''<main class="home">
  <section class="intro">
    <img class="logo" src="/assets/apple-touch-icon.png" width="120" height="120" alt="My Friend Fred, for City Council, District 19">
    <div>
      <div class="eyebrow">Fred Miller · District 19 · Beech Grove and Garfield Park</div>
      <h1>My Friend Fred Research Docs</h1>
      <p class="lede">For over a decade I watched tech companies build tools to nudge and track people. Now I use those same skills to explain how our city government spends money and makes decisions. These pages pull the city's own budget books, Council votes and public records into a form you can actually read, and every one links its sources so you can check the work.</p>
      <div class="cta"><a class="btn" href="https://www.myfriendfred.org/" target="_blank" rel="noopener">Meet Fred at myfriendfred.org</a><a class="btn alt" href="mailto:fred@myfriendfred.org">Email Fred</a></div>
    </div>
  </section>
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
    <p><a href="https://www.myfriendfred.org/" target="_blank" rel="noopener">Read more at myfriendfred.org →</a></p>
  </section>
</main>'''
home = (head("My Friend Fred Research Docs", "Research by Fred Miller, candidate for City-County Council in District 19, on how Indianapolis and Marion County government spends money and makes decisions: budgets, Council votes, traffic safety and public records.")
        + home_css + "</head>\n<body>\n" + bar("home") + notice("/") + home_body + FOOT + "\n</body>\n</html>\n")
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
