"""Teams with the most S-Tier titles, per game -> data/teams.json.

Source: Liquipedia's "S-Tier Tournaments" pages (rendered, since the list is
built by a Lua module). Every finished S-Tier event with a winner counts once
for the winning team, as Liquipedia links it (the organisation's page). Events
of the biggest championship of each game are marked "top", matched against the
pages in events.py (Valorant Champions, Six Invitational, CoD Champs, the
Overwatch league title) or, in Counter-Strike, against Liquipedia's Major mark.

Links: the team's Liquipedia page, and its Wikipedia page when Wikidata links
the Liquipedia page to one (same rule as the players).

  python tools/collect_teams.py
"""
import html as H
import json
import re
import time
import urllib.parse
from pathlib import Path

import fetch
from collect_players import wikidata, norm, get_json
from events import COMPETITIONS

OUT = Path(__file__).parent / "data" / "teams.json"
MANUAL = Path(__file__).parent / "data" / "teams_manual.json"
SOURCES = {
    "cs": ("counterstrike", ["S-Tier Tournaments/Post 2023", "S-Tier Tournaments/2012-2023", "S-Tier Tournaments/Pre 2012"]),
    "valorant": ("valorant", ["S-Tier Tournaments"]),
    "r6": ("rainbowsix", ["S-Tier Tournaments"]),
    "cod": ("callofduty", ["S-Tier Tournaments"]),
    "ow": ("overwatch", ["S-Tier Tournaments"]),
}
TOP = {"valorant": "champions", "r6": "invitational", "cod": "champs", "ow": "league"}
# Liquipedia's S-Tier lists mix in other games and non-title rows; these stay out.
SKIP_GAMES = {"cs": {"Source", "Condition Zero"}, "cod": {"Warzone", "Call of Duty: Mobile", "Call of Duty Online"}}
SKIP_NAMES = re.compile(r"Challengers|Regular Season|Game Changers", re.I)
# One team under two Liquipedia pages (renamed organisation, or a page and its redirect).
SAME_TEAM = {"Mousesports": "MOUZ", "FURIA Esports": "FURIA", "CompLexity Gaming": "Complexity Gaming",
             "DarkZero": "DarkZero Esports",
             "Outsiders": "Virtus.pro"}  # the name Virtus.pro played under in 2022
# Across games, teams count under one organisation when they carry its brand: renamed teams and
# franchise teams named after the brand (Atlanta FaZe, OpTic Texas, Los Angeles Thieves).
ORG = {"Atlanta FaZe": "FaZe Clan", "FaZe Vegas": "FaZe Clan", "OpTic Texas": "OpTic Gaming",
       "Los Angeles Thieves": "100 Thieves", "Team EnVyUs": "Envy", "ENVY": "Envy", "ENCE eSports": "ENCE"}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def text(s):
    return H.unescape(re.sub(r"<[^>]+>", "", s)).replace("\xa0", " ").strip()


def page_of(href):
    """'/counterstrike/Team_Liquid' -> 'Team Liquid'; a red link (no page yet) -> ''."""
    if not href or "redlink=1" in href or "action=edit" in href or href.count("/") < 2:
        return ""
    return norm(href.split("/", 2)[2].split("#")[0])


def end_date(s):
    """'Oct 30 – Nov 03, 2024' -> '2024-11-03'; 'Dec 2026' style -> ''."""
    m = re.search(r"(\d{1,2}), (\d{4})\s*$", s)
    months = [x for x in re.findall(r"[A-Z][a-z]{2}", s) if x in MONTHS]
    if not m or not months:
        return ""
    return f"{m.group(2)}-{MONTHS.index(months[-1]) + 1:02d}-{int(m.group(1)):02d}"


def rows(wiki, title):
    h = fetch.html(wiki, title) or ""
    out = []
    for tr in re.split(r"<tr\b", h)[1:]:
        tr = tr.split("</tr>")[0]
        m = re.search(r'class="column&#95;&#95;tournament"[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>', tr, re.S)
        if not m:
            continue
        a = re.search(r'<a href="([^"]+)"[^>]*>(.*?)</a>', m.group(1), re.S)
        if not a:
            continue
        cls = tr.split(">", 1)[0]
        gm = re.search(r'<td[^>]*>\s*<span class="icon-16px"><a href="[^"]*" title="([^"]+)"', tr)
        places = re.findall(r'class="column&#95;&#95;placement"[^>]*>(.*?)</td>', tr, re.S)
        win = None
        if places:
            names = re.findall(r'<span class="name"[^>]*>(.*?)</span>', places[0], re.S)
            if names:
                wa = re.search(r'<a href="([^"]+)"[^>]*>(.*?)</a>', names[0], re.S)
                win = {"team": text(names[0]), "page": page_of(wa.group(1)) if wa else ""}
        out.append({"name": text(a.group(2)), "page": page_of(a.group(1)), "date": end_date(text(m.group(2))),
                    "when": text(m.group(2)), "game": H.unescape(gm.group(1)) if gm else "", "major": "row--highlighted" in cls, "winner": win})
    return out


WPT_CACHE = fetch.CACHE / "_wikipedia_teams.json"
TEAM_WORDS = ("esports", "e-sports", "electronic sports", "gaming organi", "professional gaming", "video game",
              "counter-strike", "valorant", "rainbow six", "call of duty", "overwatch")


def wp_teams(lang, names):
    """{name: url} for teams whose Wikipedia page (the name itself, or 'name (esports)') is about an esports team."""
    cache = json.loads(WPT_CACHE.read_text(encoding="utf-8")) if WPT_CACHE.exists() else {}
    want = [t for n in names for t in (n, f"{n} (esports)", f"{n} (esports team)") if f"{lang}|{t}" not in cache]
    for i in range(0, len(want), 20):
        part = want[i:i + 20]
        q = urllib.parse.urlencode({"action": "query", "prop": "extracts", "exintro": 1, "explaintext": 1, "exlimit": 20,
                                    "titles": "|".join(part), "redirects": 1, "format": "json", "formatversion": 2})
        js = get_json(f"https://{lang}.wikipedia.org/w/api.php?{q}")
        qy = js.get("query", {})
        back = {x["to"]: x["from"] for x in qy.get("normalized", []) + qy.get("redirects", [])}
        for pg in qy.get("pages", []):
            if pg.get("missing") or "extract" not in pg:
                continue
            src = pg["title"]
            while src in back:
                src = back[src]
            cache[f"{lang}|{src}"] = [pg["title"], pg["extract"][:1500]]
        for t in part:
            cache.setdefault(f"{lang}|{t}", None)
        WPT_CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=0), encoding="utf-8")
        time.sleep(0.5)
    out = {}
    for n in names:
        for t in (n, f"{n} (esports)", f"{n} (esports team)"):
            hit = cache.get(f"{lang}|{t}")
            if hit and not re.search(r"may (also )?(refer to|mean)", hit[1][:400]) and any(w in hit[1].lower() for w in TEAM_WORDS):
                out[n] = f"https://{lang}.wikipedia.org/wiki/{urllib.parse.quote(hit[0].replace(' ', '_'))}"
                break
    return out


def main():
    manual = json.loads(MANUAL.read_text(encoding="utf-8")) if MANUAL.exists() else {}
    data = {}
    problems = []
    for g, (wiki, titles) in SOURCES.items():
        top_pages = set()
        if g in TOP:
            top_pages = {norm(p) for p in COMPETITIONS[g]["comps"][TOP[g]]}
            top_pages |= {fetch.final_title(wiki, p) for p in top_pages}
        seen, events = set(), []
        for t in titles:
            for r in rows(wiki, t):
                if r["page"] in seen or r["game"] in SKIP_GAMES.get(g, ()) or SKIP_NAMES.search(r["name"]):
                    continue
                seen.add(r["page"])
                fix = manual.get(g, {}).get(r["page"], {})
                if fix.get("skip"):
                    continue
                r.update({k: v for k, v in fix.items() if k != "skip"})
                if not r["winner"] or not r["winner"]["team"] or r["winner"]["team"] == "TBD":
                    continue
                r["top"] = r["major"] if g == "cs" else (r["page"] in top_pages)
                events.append(r)
        if g in TOP:
            found = {e["page"] for e in events if e["top"]}
            for p in sorted(top_pages - found):
                if not any(norm(p) == norm(q) for q in found):
                    problems.append(f"{g}: top event not in the S-Tier list: {p}")
        events.sort(key=lambda e: e["date"] or "9999")
        wd = wikidata(wiki)
        teams = {}
        for e in events:
            w = e["winner"]
            key = w["page"] or w["team"]
            key = fetch.final_title(wiki, key) if w["page"] else key
            key = SAME_TEAM.get(key, key)
            w["page"] = key if w["page"] else ""
            tm = teams.setdefault(key, {"team": w["team"], "lp": f"https://liquipedia.net/{wiki}/{urllib.parse.quote(key.replace(' ', '_'))}" if w["page"] else "",
                                        "wp_en": "", "wp_pt": "", "n": 0, "top": 0, "events": []})
            tm["team"] = w["page"] or w["team"]   # Liquipedia page: the key for links
            tm["name"] = w["team"]                # shown name: the latest one it won under
            tm["org"] = ORG.get(tm["team"], tm["team"])
            tm["n"] += 1
            tm["top"] += e["top"]
            tm["events"].append({"name": e["name"], "date": e["date"], "top": e["top"], "as": w["team"]})
            links = wd.get(norm(key), {})
            tm["wp_en"], tm["wp_pt"] = links.get("en", ""), links.get("pt", "")
        dated = [e["date"] for e in events if e["date"]]
        data[g] = {"events": len(events), "first": min(dated), "last": max(dated), "teams": sorted(teams.values(), key=lambda t: (-t["n"], -t["top"], t["team"].lower()))}
        print(f"{g}: {len(events)} S-Tier events, {len(teams)} winning teams, top events {sum(e['top'] for e in events)}")
        for tm in data[g]["teams"][:8]:
            print(f"   {tm['n']:3} ({tm['top']} top)  {tm['team']}  wp={'en' if tm['wp_en'] else ''}{' pt' if tm['wp_pt'] else ''}")
        print("   first/last:", events[0]["date"], events[0]["name"], "|", events[-1]["date"], events[-1]["name"])
    # Wikipedia: Wikidata first (above), then the team's own name on Wikipedia, checked to be about esports
    names = sorted({t["team"] for d in data.values() for t in d["teams"] if not t["wp_en"]})
    en = wp_teams("en", names)
    for d in data.values():
        for t in d["teams"]:
            t["wp_en"] = t["wp_en"] or en.get(t["team"], "")
    # Portuguese page: the language link of the English one
    titles = sorted({urllib.parse.unquote(t["wp_en"].split("/wiki/")[1]).replace("_", " ") for d in data.values()
                     for t in d["teams"] if t["wp_en"] and not t["wp_pt"]})
    pt = {}
    for i in range(0, len(titles), 50):
        q = urllib.parse.urlencode({"action": "query", "prop": "langlinks", "lllang": "pt", "lllimit": 500,
                                    "titles": "|".join(titles[i:i + 50]), "format": "json", "formatversion": 2})
        js = get_json(f"https://en.wikipedia.org/w/api.php?{q}")
        norm_ = {x["to"]: x["from"] for x in js.get("query", {}).get("normalized", [])}
        for pg in js.get("query", {}).get("pages", []):
            for ll in pg.get("langlinks", []):
                pt[norm_.get(pg["title"], pg["title"])] = f"https://pt.wikipedia.org/wiki/{urllib.parse.quote(ll['title'].replace(' ', '_'))}"
        time.sleep(0.5)
    for d in data.values():
        for t in d["teams"]:
            if t["wp_en"] and not t["wp_pt"]:
                t["wp_pt"] = pt.get(urllib.parse.unquote(t["wp_en"].split("/wiki/")[1]).replace("_", " "), "")
    print("Wikipedia (pt):", sum(1 for d in data.values() for t in d["teams"] if t["wp_pt"]))
    for g, d in data.items():
        for t in d["teams"]:
            fix = manual.get("links", {}).get(t["team"], {})
            t.update(fix)
    print("Wikipedia (en) found by name:", len(en), sorted(en)[:60])
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print("PROBLEMS:", *problems, sep="\n  ")


if __name__ == "__main__":
    main()
