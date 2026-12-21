"""Rainbow Six end-of-year player rankings -> data/r6_rankings.json

SiegeGG Awards (Year 4 to Year 10), the long-running ranking of the scene,
and SixStats' Top 20 of 2025, both as recorded on Liquipedia. A Rainbow Six
"Year" starts with the new season in early spring: Year 10 = 2025-26.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from fetch import pages  # noqa: E402

OUT = Path(__file__).parent / "data" / "r6_rankings.json"


def ranking(text):
    i = text.find("===Player of the Year===")
    if i < 0:
        return []
    sec = text[i:text.find("\n===", i + 10)]
    out = []
    for m in re.finditer(r"\{\{Slot\|award=#(\d+) Player of Year \d+[^|]*\|(.*?)\|\{\{Opponent\|([^|}]*)\|flag=([^|}]*)\|team=([^|}]*)\}\}", sec, re.S):
        url = re.search(r"url=([^}|]+)", m.group(2))
        out.append({"pos": int(m.group(1)), "player": m.group(3).strip(), "flag": m.group(4).strip(),
                    "team": m.group(5).strip(), "url": url.group(1).strip() if url else ""})
    return sorted(out, key=lambda r: r["pos"])


def main():
    titles = [f"SiegeGG Awards/Year {i}" for i in range(4, 12)] + ["SixStats Awards/2025"]
    P = pages("rainbowsix", titles)
    data = {"siegegg": {}, "sixstats": {}}
    for i in range(4, 12):
        r = ranking(P[f"SiegeGG Awards/Year {i}"])
        if r:
            data["siegegg"][str(i)] = {"season": f"{2015 + i}–{str(2016 + i)[2:]}", "list": r,
                                       "page": f"https://liquipedia.net/rainbowsix/SiegeGG_Awards/Year_{i}"}
    r = ranking(P["SixStats Awards/2025"])
    if r:
        data["sixstats"]["2025"] = {"season": "2025", "list": r, "page": "https://liquipedia.net/rainbowsix/SixStats_Awards/2025"}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    for src, d in data.items():
        for y, v in d.items():
            print(src, y, v["season"], len(v["list"]), [(r["pos"], r["player"]) for r in v["list"][:5]])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
