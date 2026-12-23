"""Fetch Liquipedia wikitext through the public MediaWiki API, with a local cache.

Liquipedia's API terms: a descriptive User-Agent, gzip, and at most one
request every 2 seconds for action=query. Pages are cached in tools/cache/
so a rebuild never hits the network unless --refresh is given.

Usage:
  python tools/fetch.py counterstrike "Majors/Player Statistics"
  python tools/fetch.py --search counterstrike "MVP"
"""
import gzip
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

UA = "FPSHallOfFame-build/0.1 (static esports stats site)"
CACHE = Path(__file__).parent / "cache"
CACHE.mkdir(exist_ok=True)
_last = [0.0]


GAP = 2.1  # seconds between API calls; raise it when two scripts run at once


def _get(url):
    wait = GAP - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            data = gzip.decompress(data)
    _last[0] = time.time()
    return json.loads(data.decode("utf-8"))


def _slug(wiki, title):
    return wiki + "__" + re.sub(r"[^A-Za-z0-9._-]+", "_", title) + ".wiki"


def page(wiki, title, refresh=False):
    """Return the wikitext of a page (following redirects), cached."""
    f = CACHE / _slug(wiki, title)
    if f.exists() and not refresh:
        return f.read_text(encoding="utf-8")
    q = urllib.parse.urlencode({
        "action": "query", "prop": "revisions", "rvprop": "content",
        "rvslots": "main", "format": "json", "redirects": 1, "titles": title,
    })
    js = _get(f"https://liquipedia.net/{wiki}/api.php?{q}")
    pages = js["query"]["pages"]
    p = next(iter(pages.values()))
    if "revisions" not in p:
        text = ""
    else:
        text = p["revisions"][0]["slots"]["main"]["*"]
    f.write_text(text, encoding="utf-8")
    return text


def pages(wiki, titles, refresh=False):
    """Fetch many pages, 50 per request, into the cache. Returns {title: text}.

    Titles that do not exist come back as "". Redirects are followed and the
    text is stored under the title that was asked for.
    """
    out, todo = {}, []
    for t in titles:
        f = CACHE / _slug(wiki, t)
        if f.exists() and not refresh:
            out[t] = f.read_text(encoding="utf-8")
        else:
            todo.append(t)
    for i in range(0, len(todo), 50):
        chunk = todo[i:i + 50]
        q = urllib.parse.urlencode({
            "action": "query", "prop": "revisions", "rvprop": "content",
            "rvslots": "main", "format": "json", "redirects": 1,
            "titles": "|".join(chunk),
        })
        js = _get(f"https://liquipedia.net/{wiki}/api.php?{q}")
        qy = js["query"]
        step = {}
        for k in ("normalized", "redirects"):
            for m in qy.get(k, []):
                step[m["from"]] = m["to"]
        got = {}
        for p in qy["pages"].values():
            txt = p["revisions"][0]["slots"]["main"]["*"] if "revisions" in p else ""
            got[p["title"]] = txt
        tmap = _titles(wiki)
        for t in chunk:
            cur, n = t, 0
            while cur not in got and cur in step and n < 6:
                cur, n = step[cur], n + 1
            txt = got.get(cur, "")
            (CACHE / _slug(wiki, t)).write_text(txt, encoding="utf-8")
            out[t] = txt
            if txt:
                tmap[t] = cur
        _save_titles(wiki, tmap)
    return out


def _titles(wiki):
    f = CACHE / f"_titles_{wiki}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def _save_titles(wiki, m):
    (CACHE / f"_titles_{wiki}.json").write_text(json.dumps(m, ensure_ascii=False, indent=0), encoding="utf-8")


def final_title(wiki, title):
    """The page a title lands on after redirects (as seen when it was fetched)."""
    return _titles(wiki).get(title, title)


def resolve(wiki, titles):
    """{title: page it lands on after redirects}, without downloading the text. Cached."""
    f = CACHE / f"_redirects_{wiki}.json"
    known = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    todo = sorted({t for t in titles if t not in known})
    for i in range(0, len(todo), 50):
        chunk = todo[i:i + 50]
        q = urllib.parse.urlencode({"action": "query", "redirects": 1, "format": "json", "titles": "|".join(chunk)})
        qy = _get(f"https://liquipedia.net/{wiki}/api.php?{q}")["query"]
        step = {m["from"]: m["to"] for k in ("normalized", "redirects") for m in qy.get(k, [])}
        for t in chunk:
            cur, n = t, 0
            while cur in step and n < 6:
                cur, n = step[cur], n + 1
            known[t] = cur
        f.write_text(json.dumps(known, ensure_ascii=False, indent=0), encoding="utf-8")
    return {t: known[t] for t in titles}


def category(wiki, cat, refresh=False):
    """All page titles in a category (namespace 0), cached as JSON."""
    f = CACHE / (_slug(wiki, "Category_" + cat)[:-5] + ".json")
    if f.exists() and not refresh:
        return json.loads(f.read_text(encoding="utf-8"))
    out, cont = [], {}
    while True:
        q = {"action": "query", "list": "categorymembers", "cmtitle": "Category:" + cat,
             "cmlimit": 500, "cmnamespace": 0, "format": "json", **cont}
        js = _get(f"https://liquipedia.net/{wiki}/api.php?" + urllib.parse.urlencode(q))
        out += [m["title"] for m in js["query"]["categorymembers"]]
        if "continue" not in js:
            break
        cont = {"cmcontinue": js["continue"]["cmcontinue"]}
    f.write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    return out


_last_parse = [0.0]


def html(wiki, title, refresh=False):
    """Rendered HTML of a page (action=parse), cached. Liquipedia allows one
    parse request every 30 seconds, so this is slow on purpose."""
    f = CACHE / "html" / (_slug(wiki, title)[:-5] + ".html")
    f.parent.mkdir(exist_ok=True)
    if f.exists() and not refresh:
        return f.read_text(encoding="utf-8")
    wait = 31 - (time.time() - _last_parse[0])
    if wait > 0:
        time.sleep(wait)
    q = urllib.parse.urlencode({"action": "parse", "page": title, "prop": "text",
                                "format": "json", "redirects": 1, "disablelimitreport": 1})
    js = _get(f"https://liquipedia.net/{wiki}/api.php?{q}")
    _last_parse[0] = time.time()
    txt = js.get("parse", {}).get("text", {}).get("*", "")
    f.write_text(txt, encoding="utf-8")
    return txt


def search(wiki, term, limit=30):
    q = urllib.parse.urlencode({
        "action": "query", "list": "search", "srsearch": term,
        "srlimit": limit, "format": "json",
    })
    js = _get(f"https://liquipedia.net/{wiki}/api.php?{q}")
    return [h["title"] for h in js["query"]["search"]]


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.stdout.reconfigure(encoding="utf-8")
    if a and a[0] == "--search":
        print("\n".join(search(a[1], a[2])))
    else:
        refresh = "--refresh" in a
        a = [x for x in a if x != "--refresh"]
        t = page(a[0], a[1], refresh)
        print(t)
