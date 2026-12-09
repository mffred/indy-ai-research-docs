"""Check every sourced item in profiles.json against its page.

For each item, fetch its url, turn the HTML into plain text (tags removed, entities decoded, curly quotes
and dashes and whitespace normalized), and confirm the item's 'check' string appears in it word for word.
On success the item gets "verified": today's date. Items that fail keep their old value and the script
exits with status 1, so build.py (which refuses unverified items) will not publish them.

Usage: python3 -I _src/council-data/tools/verify_profile_items.py
"""
import datetime, html, json, pathlib, re, sys, urllib.request

PATH = pathlib.Path(__file__).resolve().parent.parent / "profiles.json"
UA = "Mozilla/5.0 (Macintosh) research-check"  # generic client name, no personal details


def plain(raw):
    raw = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", raw)
    text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    text = text.translate(str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"',
                                         "–": "-", "—": "-", " ": " "}))
    return re.sub(r"\s+", " ", text)


def main():
    data = json.loads(PATH.read_text())
    today = datetime.date.today().isoformat()
    bad = 0
    cache = {}
    for item in data["items"]:
        url, check = item["url"], item["check"]
        if url not in cache:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=40) as r:
                    cache[url] = plain(r.read().decode("utf-8", "replace"))
            except Exception as e:  # network or HTTP error: report it and move on
                cache[url] = None
                print(f"FETCH FAILED {url}: {e}")
        text = cache[url]
        ok = text is not None and check in text
        print(("OK      " if ok else "MISSING ") + item["member"] + " " + item["kind"] + " :: " + check[:70])
        if ok:
            item["verified"] = today
        else:
            bad += 1
    PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    print(f"{len(data['items']) - bad} verified, {bad} not verified")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
