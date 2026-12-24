"""Winners, rosters and MVPs of the Tier S events in events.py -> tools/data/events.json

For each event page (Liquipedia):
  winner  first place of the prize pool (rendered HTML)
  roster  the winner's player roster ("Main" tab of its participant card in
          the rendered HTML; older pages use {{TeamCard}} in the wikitext).
          Coaches, staff and players marked as not having played are left out.
  mvp     the event MVP award ({{Slot|award=MVP|...}} or the MVP row of the
          award table), when the event has one.
Run fetch_events.py first; this script only reads the cache.
"""
import html as H
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from events import COMPETITIONS  # noqa: E402
from fetch import CACHE, _slug  # noqa: E402

OUT = Path(__file__).parent / "data" / "events.json"
MANUAL = Path(__file__).parent / "data" / "events_manual.json"
U = "&#95;&#95;"


def txt(s):
    return H.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def read(wiki, title):
    w = CACHE / _slug(wiki, title)
    h = CACHE / "html" / (_slug(wiki, title)[:-5] + ".html")
    return (w.read_text(encoding="utf-8") if w.exists() else "",
            h.read_text(encoding="utf-8") if h.exists() else "")


def infobox(wiki_text, key):
    m = re.search(rf"\n\|{key}=([^\n]*)", wiki_text)
    return m.group(1).strip() if m else ""


def winner_team(h):
    i = h.find('prizepooltable-badge placement-1"')
    if i < 0:
        return None
    row = h[i:h.find("</tr>", i)]
    t = re.search(r'title="([^"]+)"', row)
    if t:
        return H.unescape(t.group(1))
    # a winner shown as text only (no team page)
    n = re.search(r'class="name"[^>]*>(.*?)</span>', row, re.S)
    return txt(n.group(1)) if n else None


def mvp_html(h):
    i = h.find("prizepooltable-award")
    if i < 0:
        return None
    tbl = h[i:h.find("</table>", i)]
    for row in tbl.split("<tr")[1:]:
        if re.search(r'prizepooltable-place[^>]*>\s*MVP', row):
            flag = re.search(r'class="flag"><img alt="([^"]*)"', row)
            name = re.search(r'class="name"[^>]*><a href="[^"]*" title="([^"]+)">([^<]+)</a>', row)
            team = re.search(r'team-template-team-part" data-highlighting-class="([^"]+)"', row)
            if name:
                return {"player": H.unescape(name.group(2)), "page": H.unescape(name.group(1)),
                        "country": H.unescape(flag.group(1)) if flag else "",
                        "team": H.unescape(team.group(1)) if team else ""}
    return None


MVP_ORDER = {  # award names in the prize pool, best first; per-day, per-stage and "most MVP wins" awards never count
    "r6": ["Tournament MVP", "MVP", "SiegeGG's MVP"],
    # Overwatch sold the award's name to a sponsor: "T-Mobile MVP" is the official event MVP
    "ow": ["Tournament MVP", "MVP", "T-Mobile MVP", "T-Mobile Playoffs MVP", "T-Mobile Grand Finals MVP", "Playoffs MVP",
           "Grand Finals MVP", "Grand Final MVP"],
    "default": ["Tournament MVP", "MVP", "Grand Finals MVP", "Grand Final MVP"],
}


def mvp_award(w, game):
    """The whole-event MVP from the wikitext award slots, with the award's name."""
    w = re.sub(r"<!--.*?-->", "", w, flags=re.S)
    found = {}
    for m in re.finditer(r"\{\{Slot\|award=([^|\n}]+)", w):
        a = m.group(1).strip()
        body = w[m.end():m.end() + 700]
        body = body[:body.find("{{Slot|")] if "{{Slot|" in body else body
        o = re.search(r"\{\{(?:Solo)?Opponent\|([^}]*)\}\}", body)
        if not o or a in found:
            continue
        parts = o.group(1).split("|")
        if not parts[0].strip():
            continue
        d = {"player": parts[0].strip(), "page": parts[0].strip(), "country": "", "team": "", "award": a}
        for p in parts[1:]:
            k, _, v = p.partition("=")
            if k.strip() in ("team", "flag") and v.strip():
                d[k.strip()] = v.strip()
            if k.strip() == "link" and v.strip():
                d["page"] = v.strip()
        found[a] = d
    # older pages: {{prize pool slot award|award=T-Mobile MVP|xQc|flag1=ca|team1=canada}}
    for m in re.finditer(r"\{\{prize pool slot award\|award=([^|\n}]+)(?:\|[a-z]+\d*=[^|\n}]*)*\|([^|\n}=]+)(?=[|}])([^\n}]*)", w, re.I):
        a, who = m.group(1).strip(), m.group(2).strip()
        k = dict(p.split("=", 1) for p in m.group(3).split("|") if "=" in p)
        if a not in found and who:
            found[a] = {"player": who, "page": (k.get("link1") or who).strip(), "country": "", "flag": k.get("flag1", "").strip(),
                        "team": k.get("team1", "").strip(), "award": a}
    for a in MVP_ORDER.get(game, MVP_ORDER["default"]):
        if a in found:
            return found[a]
    return None


def mvp_wiki(w):
    out = []
    for m in re.finditer(r"\{\{Slot\|award=MVP[^|]*\|\{\{Opponent\|([^}]*)\}\}", w):
        parts = m.group(1).split("|")
        d = {"player": parts[0].strip(), "page": parts[0].strip(), "country": "", "team": ""}
        for p in parts[1:]:
            if p.startswith("team="):
                d["team"] = p[5:].strip()
            if p.startswith("flag="):
                d["flag"] = p[5:].strip()
            if p.startswith("link="):
                d["page"] = p[5:].strip()
        out.append(d)
    return out


def roster_html(h, team):
    key = f'team-participant-card{U}header"'
    cards = h.split(key)[1:]
    for c in cards:
        t = re.search(r'title="([^"]+)"', c)
        if not t or H.unescape(t.group(1)) != team:
            continue
        main = c.split('data-toggle-area-content="2"')[0]
        out = []
        for mem in main.split(f'class="team-participant-card{U}member"')[1:]:
            role = re.search(rf'member-role-right">(.*?)</div>', mem, re.S)
            role = txt(role.group(1)) if role else ""
            flag = re.search(r'class="flag"><img alt="([^"]*)"', mem)
            nm = re.search(r'class="name"[^>]*>(?:<a href="[^"]*" title="([^"]+)">)?([^<]+)', mem)
            if not nm:
                continue
            dnp = "dnp" in mem.lower() or "did not play" in mem.lower()
            out.append({"player": H.unescape(nm.group(2)).strip(), "page": H.unescape(nm.group(1) or nm.group(2)),
                        "country": H.unescape(flag.group(1)) if flag else "", "role": role, "dnp": dnp})
        return out
    return None


def roster_old_html(h, team):
    """Older Liquipedia pages: <div class="teamcard"> with a roster table."""
    for c in re.split(r'<div class="teamcard', h)[1:]:
        head = c[:2000]
        t = re.search(r'<center>.*?title="([^"]+)"', head, re.S)
        if not t or H.unescape(t.group(1)) != team:
            continue
        body = c.split("</table>")[0]
        out = []
        for row in body.split("<tr")[1:]:
            cells = row.split("<td")
            pos = txt("<td" + cells[1]) if len(cells) > 1 else ""
            if not re.fullmatch(r"\d+|[A-Za-z ]{0,4}", pos or "x") and pos.lower().startswith(("c", "s")):
                pass
            flag = re.search(r'<img alt="([^"]*)"', row)
            nm = re.search(r'<a href="[^"]*" title="([^"]+)">([^<]+)</a>', row.split("flag")[-1] if "flag" in row else row)
            if not nm:
                continue
            out.append({"player": H.unescape(nm.group(2)).strip(), "page": H.unescape(nm.group(1)),
                        "country": H.unescape(flag.group(1)) if flag else "", "role": pos, "dnp": False})
        return out
    return None


STAFF = re.compile(r"coach|analyst|manager|staff|owner|substitute coach|head", re.I)


def main():
    manual = json.loads(MANUAL.read_text(encoding="utf-8")) if MANUAL.exists() else {}
    out, problems = {}, []
    for game, g in COMPETITIONS.items():
        out[game] = {}
        for comp, titles in g["comps"].items():
            evs = []
            for t in titles:
                w, h = read(g["wiki"], t)
                fix = manual.get(t, {})
                name = re.sub(r"\{\{!\}\}.*", "", infobox(w, "name")) or t
                name = H.unescape(name).replace("\xa0", " ").strip()
                year = (infobox(w, "edate") or infobox(w, "sdate") or "")[:4]
                win = fix.get("winner") or winner_team(h)
                if not win:
                    problems.append(f"{game} {t}: no winner (not finished or not fetched)")
                    continue
                ros = fix.get("roster") or roster_html(h, win) or roster_old_html(h, win)
                if not ros:
                    problems.append(f"{game} {t}: winner {win} but no roster found")
                    ros = []
                players = [r for r in ros if not r.get("dnp") and not STAFF.search(r.get("role", ""))]
                if "mvp" in fix:
                    mvps = fix["mvp"]
                elif game == "r6":  # R6 pages list a dozen MVP awards: take the whole-event one by name
                    mvps = [mvp_award(w, game)]
                else:
                    mvps = [mvp_html(h)] if mvp_html(h) else ([mvp_award(w, game)] if mvp_award(w, game) else mvp_wiki(w))
                evs.append({"page": t, "name": fix.get("name", name), "year": int(year) if year else None,
                            "date": infobox(w, "edate"), "location": fix.get("location") or ", ".join(x for x in (infobox(w, "city"), infobox(w, "country")) if x),
                            "winner": win, "roster": players, "excluded": [r for r in ros if r not in players],
                            "mvp": [m for m in (mvps or []) if m]})
            out[game][comp] = evs
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for game, comps in out.items():
        for comp, evs in comps.items():
            print(f"== {game}/{comp}: {len(evs)} events")
            for e in evs:
                print(f"  {e['year']} {e['name'][:40]:40} {e['winner'][:22]:22} n={len(e['roster'])} "
                      f"[{', '.join(r['player'] for r in e['roster'])}] mvp={[m['player'] for m in e['mvp']]}"
                      + (f" excl={[r['player'] + ':' + r['role'] for r in e['excluded']]}" if e['excluded'] else ""))
    print("\nPROBLEMS:\n" + "\n".join(problems))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
