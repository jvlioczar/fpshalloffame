"""Counter-Strike data from Liquipedia -> tools/data/cs.json

Sources (all Liquipedia, counterstrike wiki):
  Majors/Player Statistics   titles per player, Major MVP list
  Majors/Player Database     which Majors each player won (place=1)
  HLTV/MVP Awards            every HLTV MVP, filtered to Liquipedia S-Tier events
  HLTV/Top 20 Players        HLTV's Top 20 of each year since 2010
  Category:S-Tier Tournaments
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from fetch import category, pages, resolve  # noqa: E402
from wikiparse import clean_link, norm_title, player_tpl  # noqa: E402

W = "counterstrike"
OUT = Path(__file__).parent / "data" / "cs.json"

# The player database spells some players by their current page name.
ALIAS = {"device": "dev1ce"}

# Majors that the player database has not filled in yet (place left blank).
# Each one is checked against the official "Titles Won per Player" count,
# which already includes it, and the roster comes from the event page.
PATCH = [
    {"page": "PGL/2026/Singapore", "event": "PGL Singapore 2026", "team_key": "furia",
     "date": "2026-11-24",
     "players": ["yuurih", "KSCERATO", "FalleN", "molodoy", "YEKINDAR"],
     "note": "Winner FURIA; Liquipedia PGL/2026/Singapore participants list and Titles Won per Player table"},
]


def section(text, head):
    i = text.find(head)
    if i < 0:
        raise SystemExit(f"section not found: {head}")
    j = text.find("\n===", i + len(head))
    return text[i:j if j > 0 else None]


def main():
    P = pages(W, ["Majors/Player Statistics", "Majors/Player Database",
                  "HLTV/MVP Awards", "HLTV/Top 20 Players"])
    stier = {norm_title(t) for t in category(W, "S-Tier Tournaments")}

    # ---- Major MVPs -------------------------------------------------------
    stats = P["Majors/Player Statistics"]
    mvp_major = []
    for row in section(stats, "Major MVP Awards").split("|-")[1:]:
        m = re.search(r"\[\[([^|\]]+)\|([^\]]+)\]\]", row)
        p = player_tpl(row)
        d = re.search(r"TeamIcon\|([^|}]+)\|(\d{4}-\d\d-\d\d)", row)
        if m and p:
            mvp_major.append({"event": m.group(2).replace("&#8209;", "-"), "page": norm_title(m.group(1)),
                              "player": p["name"], "flag": p["flag"],
                              "date": d.group(2) if d else "", "team_key": d.group(1) if d else ""})

    # ---- Titles per player (official count table) -------------------------
    titles = {}
    for row in section(stats, "===Titles Won per Player===").split("|-")[2:]:
        p = player_tpl(row)
        c = re.search(r"'''(\d+)'''", row)
        if p and c:
            titles[p["name"]] = {"flag": p["flag"], "n": int(c.group(1))}

    # ---- Which Majors each player won (player database) -------------------
    db = P["Majors/Player Database"]
    won = defaultdict(list)
    for blk in re.split(r"\{\{MajorsPlayerDBTable", db)[1:]:
        names = dict(re.findall(r"\|p(\d+)=([^\n|]+)", blk))
        for m in re.finditer(r"\|p(\d+)event(\d+)place=1\s*\n", blk):
            pid, eid = m.group(1), m.group(2)
            ev = re.search(rf"\|p{pid}event{eid}=\s*\[\[([^\]]+)\]\]", blk)
            team = re.search(rf"\|p{pid}event{eid}team=([^\n|]*)", blk)
            date = re.search(rf"\|p{pid}event{eid}date=([^\n|]*)", blk)
            page, label = clean_link(ev.group(1)) if ev else ("", "")
            won[ALIAS.get(names[pid].strip(), names[pid].strip()).lower()].append({"page": page, "event": label.strip(),
                                             "team_key": team.group(1).strip() if team else "",
                                             "date": date.group(1).strip() if date else ""})

    majors = []
    for name, t in titles.items():
        evs = won.get(name.lower(), []) + [e for e in PATCH if name in e["players"]]
        evs = sorted(evs, key=lambda e: e["date"])
        majors.append({"player": name, "flag": t["flag"], "titles": t["n"], "events": evs,
                       "check": len(evs) == t["n"]})
    majors.sort(key=lambda r: (-r["titles"], r["events"][0]["date"] if r["events"] else "9"))

    # ---- HLTV MVPs at S-Tier events ---------------------------------------
    mvpt = P["HLTV/MVP Awards"]
    mvps = []
    for row in mvpt.split("\n|-"):
        m = re.match(r"[^\n]*\n\|\s*\[\[([^\]]+)\]\]\s*\|\|.*?\|\|\s*(\d{4}-\d\d-\d\d)\s*\|\|\s*(\{\{TeamIcon\|[^}]*\}\})?.*?\|\|\s*(.+)", row, re.S)
        if not m:
            continue
        page, label = clean_link(m.group(1))
        nick = re.search(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", m.group(4))
        if not nick:
            continue
        team = re.search(r"TeamIcon\|([^|}]+)", m.group(3) or "")
        mvps.append({"event": label, "page": page, "date": m.group(2),
                     "player": (nick.group(2) or nick.group(1)).strip(),
                     "team_key": team.group(1).strip() if team else "",
                     "major": "valvemajor-highlighted" in row.split("\n")[0],
                     "stier": page in stier})
    # events whose page was renamed: compare the page the title lands on
    land = resolve(W, [x["page"] for x in mvps if not x["stier"]])
    for x in mvps:
        x["stier"] = x["stier"] or norm_title(land[x["page"]].split("#")[0]) in stier
    mvp_s = [x for x in mvps if x["stier"]]

    # ---- HLTV Top 20 ------------------------------------------------------
    top = P["HLTV/Top 20 Players"]
    top20 = {}
    for blk in re.split(r"!colspan=4\|", top)[1:]:
        blk = blk.split("\n|}")[0]
        y = re.search(r"(20\d\d)\]?", blk[:200])
        if not y:
            continue
        rows = []
        for r in blk.split("|-")[1:]:
            pos = re.search(r'text-align:center"\|(\d+)\s*\n', r)
            pl = re.search(r"\{\{Flag\|(\w*)\}\}\s*([^\n]*)", r)
            if not (pos and pl):
                continue
            nick = re.search(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", pl.group(2))
            if not nick:
                continue
            teams = re.findall(r"TeamIcon\|([^|}]+)", r)
            rows.append({"pos": int(pos.group(1)), "player": (nick.group(2) or nick.group(1)).strip(),
                         "flag": pl.group(1), "teams": teams})
        if rows:
            top20[y.group(1)] = sorted(rows, key=lambda r: r["pos"])

    # flags of every {{player|...|flag=xx}} on the MVP page (multiple-award table)
    flags = {}
    for m in re.finditer(r"\{\{[Pp]layer\|[^}]*\}\}", mvpt):
        p = player_tpl(m.group(0))
        if p and p["name"] and p["flag"]:
            flags.setdefault(p["name"], p["flag"])

    data = {"game": "cs", "flags": flags, "majors_by_player": majors, "major_mvps": mvp_major,
            "hltv_mvps_stier": mvp_s, "hltv_mvps_all_count": len(mvps), "top20": top20}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

    # ---- report -------------------------------------------------------------
    bad = [m["player"] for m in majors if not m["check"]]
    print(f"Major winners: {len(majors)}  (event list != count for: {bad})")
    print("Top:", [(m['player'], m['titles']) for m in majors[:8]])
    print(f"Major MVPs: {len(mvp_major)} last={mvp_major[-1] if mvp_major else None}")
    print(f"HLTV MVPs parsed: {len(mvps)}  S-tier: {len(mvp_s)}")
    print("MVP S-tier top:", Counter(x['player'] for x in mvp_s).most_common(10))
    print("Top20 years:", sorted(top20), {y: len(v) for y, v in top20.items()})
    unmatched = Counter(x['page'] for x in mvps if not x['stier'])
    print("not S-tier sample:", list(unmatched)[:15])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
