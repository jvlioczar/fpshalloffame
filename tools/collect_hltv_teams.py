"""HLTV world team ranking: the last ranking of each year -> data/hltv_teams.json

Source: Liquipedia page HLTV/Team Ranking, which copies HLTV's monthly
rankings (one per month, with the hltv.org article link). For each year the
last month on the page is taken; years the page does not reach come from
data/hltv_teams_manual.json (HLTV articles read on hltv.org's sister site).
"""
import json
import re
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import fetch  # noqa: E402
from fetch import pages  # noqa: E402

OUT = Path(__file__).parent / "data" / "hltv_teams.json"
MANUAL = Path(__file__).parent / "data" / "hltv_teams_manual.json"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]


def main():
    x = pages("counterstrike", ["HLTV/Team Ranking"])["HLTV/Team Ranking"]
    snaps = []
    for blk in re.split(r"\n====\{\{hiddenSort\|", x)[1:]:
        head = re.match(r"(\w+) (\d{4})\}\}====", blk)
        if not head:
            continue
        month, year = MONTHS.index(head.group(1)) + 1, int(head.group(2))
        url = re.search(r"\[(https://www\.hltv\.org/[^ \]]+)", blk)
        rows = []
        for r in blk.split("\n|}")[0].split("|-")[1:]:
            pos = re.search(r"'''(\d+)\.'''", r)
            team = re.search(r"\{\{TeamIcon\|([^|}]+)", r)
            pts = re.search(r"\n\|(\d+)\s*\n", r)
            if pos and team:
                rows.append({"pos": int(pos.group(1)), "team_key": team.group(1).strip(),
                             "points": int(pts.group(1)) if pts else None})
        if rows:
            snaps.append({"year": year, "month": month, "url": url.group(1) if url else "", "top": rows})
    # months at number one (only months the page covers)
    years = {}
    for s in sorted(snaps, key=lambda s: (s["year"], s["month"])):
        years[s["year"]] = s  # keeps the last month of each year
    manual = json.loads(MANUAL.read_text(encoding="utf-8")) if MANUAL.exists() else {}
    out = {"monthly_first": [{"year": s["year"], "month": s["month"], "team_key": s["top"][0]["team_key"]}
                             for s in sorted(snaps, key=lambda s: (s["year"], s["month"]))],
           # a year counts only if the page has a ranking from November or December
           # (HLTV stopped ranking in March 2013 and restarted in September 2015)
           "year_end": {str(y): {"month": s["month"], "url": s["url"], "top": s["top"][:10], "source": "liquipedia"}
                        for y, s in years.items() if s["month"] >= 11}}
    for y, v in manual.get("year_end", {}).items():
        out["year_end"][y] = dict(v, source="hltv")
    # team names behind the short keys, as Liquipedia's team templates give them
    keys = sorted({t["team_key"] for v in out["year_end"].values() for t in v["top"] if "team_key" in t})
    txt = "\n".join(f"{k}=={{{{Team|{k}}}}}" for k in keys)
    q = urllib.parse.urlencode({"action": "expandtemplates", "text": txt, "prop": "wikitext", "format": "json"})
    names = {}
    for line in fetch._get(f"https://liquipedia.net/counterstrike/api.php?{q}")["expandtemplates"]["wikitext"].split("\n"):
        m = re.findall(r"\[\[([^|\]]+)\|([^\]]+)\]\]", line)
        if m:
            names[line.split("==")[0]] = m[-1][0]
    for v in out["year_end"].values():
        for t in v["top"]:
            if "team_key" in t:
                t["team"] = names.get(t["team_key"], t["team_key"])
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for y in sorted(out["year_end"]):
        v = out["year_end"][y]
        print(y, MONTHS[v["month"] - 1][:3], [t.get("team_key") or t["team"] for t in v["top"]])
    


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
