"""Every player the site shows -> data/players.json

For each player: the Liquipedia page (after redirects), the positions from the
infobox (`roles=`, or the older `role=`/`role2=`), and the Wikipedia pages in
English and Portuguese, found through Wikidata's "Liquipedia ID" (P10918), so a
link is only given when Wikipedia really has a page about that player.

data/players_manual.json can fix a player: {"game": {"name": {"lp": "Page", "roles": [...], "wp_en": "", "wp_pt": ""}}}
Run after collect_cs.py / collect_events.py and the ranking collectors.
"""
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import fetch  # noqa: E402
import build  # noqa: E402

OUT = Path(__file__).parent / "data" / "players.json"
MANUAL = Path(__file__).parent / "data" / "players_manual.json"
WIKI = {"cs": "counterstrike", "valorant": "valorant", "r6": "rainbowsix", "cod": "callofduty", "ow": "overwatch"}
UA = fetch.UA

# Liquipedia role values -> our position ids. Anything not listed is a staff or
# talent role (coach, analyst, caster...) and is not shown as a position.
ROLE = {
    "cs": {"igl": "igl", "in-game leader": "igl", "rifle": "rifler", "rifler": "rifler", "awp": "awper", "awper": "awper",
           "entry": "rifler", "support": "rifler", "lurker": "rifler", "lurk": "rifler", "entryfragger": "rifler"},
    "valorant": {"duelist": "duelist", "controller": "controller", "initiator": "initiator", "sentinel": "sentinel",
                 "igl": "igl", "flex": "flex"},
    "r6": {"entry": "entry", "support": "support", "flex": "flex", "igl": "igl", "anchor": "anchor", "fragger": "entry",
           "roamer": "flex"},
    "cod": {"smg": "smg", "ar": "ar", "flex": "flex", "igl": "igl", "objective": "ar", "slayer": "smg"},
    "ow": {"tank": "tank", "dps": "dps", "damage": "dps", "support": "support", "flex": "flex", "hitscan": "dps",
           "projectile": "dps", "main tank": "tank", "off tank": "tank", "main support": "support",
           "flex support": "support"},
}


AGENT = {  # VALORANT agent -> class
    "duelist": "jett raze reyna phoenix yoru neon iso waylay hush",
    "controller": "brimstone omen viper astra harbor clove miks",
    "initiator": "sova breach skye kayo fade gekko tejo",
    "sentinel": "sage cypher killjoy chamber deadlock vyse veto",
}
AGENT = {a: c for c, s in AGENT.items() for a in s.split()}
VLR_CACHE = fetch.CACHE / "vlr"
_vlr_last = [0.0]


def vlr_roles(vid, unknown):
    """Classes that make up at least a quarter of a player's maps on VLR.gg (all time)."""
    VLR_CACHE.mkdir(exist_ok=True)
    f = VLR_CACHE / f"{vid}.html"
    if not f.exists():
        wait = 3 - (time.time() - _vlr_last[0])
        if wait > 0:
            time.sleep(wait)
        url = f"https://www.vlr.gg/player/{vid}/?timespan=all"
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
            f.write_text(r.read().decode("utf-8"), encoding="utf-8")
        _vlr_last[0] = time.time()
    h = f.read_text(encoding="utf-8")
    use = {}
    for a, n in re.findall(r'agents/([a-z0-9_-]+)\.png" alt="[^"]*">\s*</td>\s*<td class="mod-use">\((\d+)\)', h):
        c = AGENT.get(a.replace("-", "").replace("_", ""))
        if not c:
            unknown.add(a)
            continue
        use[c] = use.get(c, 0) + int(n)
    tot = sum(use.values())
    return [c for c, n in sorted(use.items(), key=lambda x: -x[1]) if tot and n / tot >= 0.25], tot


def infobox_roles(text):
    m = re.search(r"\{\{Infobox[ _]player", text, re.I)
    if not m:
        return None
    i = m.start()
    box = text[i:i + 6000]
    vals = []
    for k in ("roles", "role", "role2", "role3"):
        m = re.search(r"\n\|" + k + r"=([^\n]*)", box)
        if m:
            vals += [v.strip().lower() for v in re.split(r"[,/]", m.group(1)) if v.strip()]
    return vals


def wikidata(wiki):
    """{normalised Liquipedia page: {"en": url, "pt": url}} for one wiki."""
    f = fetch.CACHE / f"_wikidata_{wiki}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    q = ('SELECT ?id ?en ?pt WHERE { ?item wdt:P10918 ?id . FILTER(STRSTARTS(?id, "' + wiki + '/")) '
         'OPTIONAL { ?en schema:about ?item ; schema:isPartOf <https://en.wikipedia.org/> } '
         'OPTIONAL { ?pt schema:about ?item ; schema:isPartOf <https://pt.wikipedia.org/> } '
         'FILTER(BOUND(?en) || BOUND(?pt)) }')
    url = "https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(q)
    js = get_json(url)
    out = {}
    for b in js["results"]["bindings"]:
        k = norm(b["id"]["value"].split("/", 1)[1])
        d = out.setdefault(k, {})
        for lang in ("en", "pt"):
            if lang in b:
                d[lang] = b[lang]["value"]
    f.write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    time.sleep(2)
    return out


def get_json(url, tries=5):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or i == tries - 1:
                raise
            time.sleep(int(e.headers.get("Retry-After") or 0) or 20 * (i + 1))


WP_CACHE = fetch.CACHE / "_wikipedia_search.json"
_wp_last = [0.0]


def wp_search(lang, handle, real, game):
    """A Wikipedia page whose text has both the handle and the real name, and
    whose title is the handle or the real name. Returns the URL or ''."""
    if not real or not handle:
        return ""
    cache = json.loads(WP_CACHE.read_text(encoding="utf-8")) if WP_CACHE.exists() else {}
    key = f"{lang}|{handle}|{real}"
    if key not in cache:
        wait = 0.5 - (time.time() - _wp_last[0])
        if wait > 0:
            time.sleep(wait)
        q = urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": f'"{handle}" "{real}"',
                                    "srlimit": 5, "format": "json", "srnamespace": 0})
        js = get_json(f"https://{lang}.wikipedia.org/w/api.php?{q}")
        _wp_last[0] = time.time()
        cache[key] = [h["title"] for h in js.get("query", {}).get("search", [])]
        WP_CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=0), encoding="utf-8")
    h, r = handle.lower(), real.lower()
    for t in cache[key]:
        base = re.sub(r"\s*\(.*\)$", "", t).lower()
        if base in (h, r) and wp_about_game(lang, t, game):
            return f"https://{lang}.wikipedia.org/wiki/{urllib.parse.quote(t.replace(' ', '_'))}"
    return ""


GAME_WORDS = {"cs": ["counter-strike"], "valorant": ["valorant"], "r6": ["rainbow six"], "cod": ["call of duty"],
              "ow": ["overwatch"]}
WPV_CACHE = fetch.CACHE / "_wikipedia_check.json"


def wp_about_game(lang, title, game):
    """True when the page's opening text names the player's game (so a namesake is not linked)."""
    cache = json.loads(WPV_CACHE.read_text(encoding="utf-8")) if WPV_CACHE.exists() else {}
    key = f"{lang}|{title}"
    if key not in cache:
        q = urllib.parse.urlencode({"action": "query", "prop": "extracts", "exintro": 1, "explaintext": 1,
                                    "titles": title, "redirects": 1, "format": "json", "formatversion": 2})
        js = get_json(f"https://{lang}.wikipedia.org/w/api.php?{q}")
        pg = js.get("query", {}).get("pages", [{}])
        cache[key] = (pg[0].get("extract") or "")[:3000]
        WPV_CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=0), encoding="utf-8")
        time.sleep(0.5)
    text = cache[key].lower()
    return any(w in text for w in GAME_WORDS[game])


def norm(t):
    t = urllib.parse.unquote(t).replace("_", " ").strip()
    return (t[:1].upper() + t[1:]) if t else t


def main():
    fetch.GAP = 3.0  # the event downloader may be running at the same time
    global M
    M = build.build_model()
    unknown_agents = set()
    found_by_search = []
    manual = json.loads(MANUAL.read_text(encoding="utf-8")) if MANUAL.exists() else {}
    by_game = {}
    for (g, k), v in build.NAMES.items():
        by_game.setdefault(g, {})[k] = v
    out, problems = {}, []
    for g, people in by_game.items():
        wiki = WIKI[g]
        fix = {build.pkey(n): v for n, v in manual.get(g, {}).items()}
        want = {k: norm(fix.get(k, {}).get("lp") or v["page"] or v["name"]) for k, v in people.items()}
        texts = fetch.pages(wiki, sorted(set(want.values())))
        # disambiguation pages: pick the entry whose country matches the player's flag
        again = {}
        for k, title in want.items():
            text = texts.get(title, "")
            if "{{disambiguation" in text.lower() and k not in fix:
                cc = M["flags"].get((g, k), "")
                country = build.CT.name(cc, "en") if cc else ""
                hit = [p.strip() for p, rest in re.findall(r"\n\*[^\n\[]*\[\[([^|\]]+)[^\]]*\]\]([^\n]*)", text)
                       if country and country.lower() in rest.lower()]
                if len(hit) == 1:
                    again[k] = norm(hit[0])
                else:
                    problems.append(f"{g}: {people[k]['name']} -> disambiguation, country '{country}', candidates {hit}")
        if again:
            want.update(again)
            texts.update(fetch.pages(wiki, sorted(set(again.values()))))
        wd = wikidata(wiki)
        res = {}
        for k, title in want.items():
            text = texts.get(title, "")
            roles = infobox_roles(text)
            if g == "valorant" and roles is not None:
                vid = re.search(r"\n\|vlr=(\d+)", text)
                igl = ["igl"] if "igl" in roles else []
                if vid:
                    vr, n = vlr_roles(vid.group(1), unknown_agents)
                    if n:
                        roles = vr + igl
            final = norm(fetch.final_title(wiki, title))
            if roles is None:
                problems.append(f"{g}: {people[k]['name']} -> '{title}' is not a player page")
                final, roles = "", []
            pos = []
            for r in roles:
                p = ROLE[g].get(r)
                if p and p not in pos:
                    pos.append(p)
            w = wd.get(final, {}) if final else {}
            if final and not w.get("en"):
                # English Wikipedia search; the Portuguese page comes later from its language links
                rn = re.search(r"\n\|romanized_name=([^\n|]+)", text) or re.search(r"\n\|name=([^\n|]+)", text)
                real = re.sub(r"\s+", " ", rn.group(1)).strip() if rn else ""
                if real and re.fullmatch(r"[\w .'\-À-ÿ]+", real):
                    u = wp_search("en", people[k]["name"], real, g)
                    if u:
                        w = dict(w, en=u)
                        found_by_search.append(f"{g}: {people[k]['name']} ({real}) -> {u}")
            cm = re.search(r"\n\|country=([^\n|]*)", text) if final else None
            d = {"lp": final, "pos": pos, "wp_en": w.get("en", ""), "wp_pt": w.get("pt", ""),
                 "country": build.CT.code(cm.group(1).strip()) if cm else ""}
            f = fix.get(k, {})
            if "roles" in f:
                d["pos"] = f["roles"]
            for key in ("wp_en", "wp_pt"):
                if key in f:
                    d[key] = f[key]
            res[k] = d
        out[g] = res
        unknown = sorted({r for t in texts.values() for r in (infobox_roles(t) or []) if r not in ROLE[g]})
        n = len(res)
        print(f"{g}: {n} players · Liquipedia {sum(1 for d in res.values() if d['lp'])} · "
              f"positions {sum(1 for d in res.values() if d['pos'])} · Wikipedia EN {sum(1 for d in res.values() if d['wp_en'])} "
              f"PT {sum(1 for d in res.values() if d['wp_pt'])} · other role values: {unknown}")
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    # Portuguese Wikipedia pages: the language links of the English pages, 50 at a time
    need = sorted({d["wp_en"] for r in out.values() for d in r.values() if d["wp_en"] and not d["wp_pt"]})
    title_of = {u: urllib.parse.unquote(u.rsplit("/wiki/", 1)[1]).replace("_", " ") for u in need}
    pt = {}
    titles = sorted(set(title_of.values()))
    for i in range(0, len(titles), 50):
        q = urllib.parse.urlencode({"action": "query", "prop": "langlinks", "lllang": "pt", "redirects": 1,
                                    "titles": "|".join(titles[i:i + 50]), "format": "json", "formatversion": 2})
        js = get_json(f"https://en.wikipedia.org/w/api.php?{q}")
        back = {}
        for m in js["query"].get("normalized", []) + js["query"].get("redirects", []):
            back[m["to"]] = back.get(m["from"], m["from"])
        for p in js["query"].get("pages", []):
            ll = p.get("langlinks")
            if ll:
                pt[back.get(p["title"], p["title"])] = "https://pt.wikipedia.org/wiki/" + urllib.parse.quote(ll[0]["title"].replace(" ", "_"))
                pt[p["title"]] = pt[back.get(p["title"], p["title"])]
        time.sleep(1)
    for r in out.values():
        for d in r.values():
            if d["wp_en"] and not d["wp_pt"]:
                d["wp_pt"] = pt.get(title_of[d["wp_en"]], "")
    for g, r in out.items():  # manual links win over the language links
        for n, f in manual.get(g, {}).items() if not g.startswith("_") else ():
            if build.pkey(n) in r:
                r[build.pkey(n)].update({k: f[k] for k in ("wp_en", "wp_pt") if k in f})
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Portuguese pages from language links: {sum(1 for r in out.values() for d in r.values() if d['wp_pt'])}")
    (fetch.CACHE / "_wikipedia_found.txt").write_text("\n".join(found_by_search), encoding="utf-8")
    print(f"Wikipedia pages found by search (check list in cache/_wikipedia_found.txt): {len(found_by_search)}")
    if unknown_agents:
        problems.append(f"VALORANT agents with no class yet: {sorted(unknown_agents)}")
    print("\n".join(problems) or "no problems")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
