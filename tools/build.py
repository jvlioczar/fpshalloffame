"""FPS Hall of Fame: builds the whole site from tools/data/*.json.

  python tools/build.py

English at the root, Portuguese in /pt/. Never edit the generated HTML.
Data: collect_cs.py -> data/cs.json, collect_events.py -> data/events.json,
data/viewership.json and data/games.json (curated, every number sourced).
"""
import datetime
import html
import json
import re
import shutil
import sys
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

import countries as CT

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
DATA = TOOLS / "data"
STATIC = TOOLS / "static"

NAME = "FPS Hall of Fame"            # the site name lives only here
SITE = "https://fpshalloffame.biblioverse.org"
UPDATED = datetime.date(2026, 12, 24)
VERSION = "2026-12-24-r7"            # cache-busting ?v=
CF_TOKEN = ""                        # Cloudflare Web Analytics; empty = no beacon
LINKEDIN = "https://www.linkedin.com/company/biblioverse.org"
BAR_KEY = "fpshalloffame"

esc = html.escape

# --------------------------------------------------------------------------
# Languages and pages
# --------------------------------------------------------------------------
LANGS = ("en", "pt")
PAGES = {  # id: (en path, pt path)
    "home": ("", "pt/"),
    "titles": ("titles/", "pt/titulos/"),
    "mvps": ("mvps/", "pt/mvps/"),
    "teams": ("teams/", "pt/times/"),
    "year": ("best-of-the-year/", "pt/melhores-do-ano/"),
    "games": ("games/", "pt/jogos/"),
    "watched": ("most-watched/", "pt/mais-assistidos/"),
    "about": ("about/", "pt/sobre/"),
}
NAV = ["titles", "mvps", "teams", "year", "games", "watched", "about"]
# The menu in three groups, so it is clear what each page ranks: players, teams or games.
NAV_GROUPS = [
    ("players", ["titles", "mvps", "year"]),
    ("teams", ["teams"]),
    ("games", ["games", "watched"]),
    ("about", ["about"]),
]
GROUP_NAME = {"players": ("Players", "Jogadores"), "teams": ("Teams", "Times"), "games": ("Games", "Jogos"), "about": ("About", "Sobre")}
GROUP_OF = {p: g for g, ps in NAV_GROUPS for p in ps}
NAV_DESC = {
    "titles": ("Who won the biggest trophy most", "Quem mais ganhou o maior troféu"),
    "mvps": ("Best player awards at the top events", "Prêmios de melhor jogador dos grandes eventos"),
    "year": ("End-of-year rankings, year by year", "Rankings de fim de ano, ano a ano"),
    "games": ("How many people play each shooter", "Quantas pessoas jogam cada shooter"),
    "watched": ("Peak audience of the championships", "Pico de audiência dos campeonatos"),
}

T = {
    "en": {
        "lang": "en", "locale": "en_AU", "skip": "Skip to content",
        "nav": {"home": "Home", "titles": "Titles", "mvps": "MVPs", "teams": "Teams", "year": "Best of the year",
                "games": "Most played", "watched": "Most watched", "about": "About"},
        "tagline": "The greatest players and teams in competitive shooters, counted.",
        "home_lead": "Every world title, every MVP award and every end-of-year ranking in the big first-person shooters, "
                     "from Counter-Strike to Valorant, Rainbow Six, Call of Duty and Overwatch, with the most played "
                     "shooters and the most watched championships of all time.",
        "theme": "Switch to dark mode", "menu": "Menu",
        "updated": "Last updated", "about_sources": "About and sources",
        "review": "Data from Liquipedia, HLTV and Esports Charts, checked event by event. Spotted a mistake?",
        "tell": "Tell us", "credit": "is a special project of the",
        "also": "You may also like:",
        "player": "Player", "country": "Country", "titles": "Titles", "won": "Won", "team": "Team",
        "event": "Event", "year": "Year", "winner": "Champion", "roster": "Roster", "mvp": "MVP",
        "rank": "#", "search": "Search a player or team", "no_mvp": "no MVP award",
        "champions_list": "Champions, event by event", "leaderboard": "Players with the most titles",
        "all_comps": "All", "total": "Total",
        "majors": "Majors", "mvp_awards": "MVP awards",
        "of_which_major": "at Majors",
        "appear": "Times in the Top 20", "num1": "No. 1", "top5": "Top 5", "best": "Best", "years": "Years",
        "show_all": "Show all", "show_less": "Show less",
        "players_n": "{n} players", "events_n": "{n} events",
        "source": "Source", "sources": "Sources",
        "peak": "Peak viewers", "hours": "Hours watched", "game": "Game",
        "see_all": "See the full ranking",
        "first_person": "first-person", "third_person": "third-person",
    },
    "pt": {
        "lang": "pt-BR", "locale": "pt_BR", "skip": "Pular para o conteúdo",
        "nav": {"home": "Início", "titles": "Títulos", "mvps": "MVPs", "teams": "Times", "year": "Melhores do ano",
                "games": "Mais jogados", "watched": "Mais assistidos", "about": "Sobre"},
        "tagline": "Os maiores jogadores e times dos shooters competitivos, em números.",
        "home_lead": "Todos os títulos mundiais, todos os prêmios de MVP e todos os rankings de fim de ano dos grandes "
                     "jogos de tiro em primeira pessoa, do Counter-Strike ao Valorant, Rainbow Six, Call of Duty e "
                     "Overwatch, mais os shooters mais jogados e os campeonatos mais assistidos de todos os tempos.",
        "theme": "Ativar modo escuro", "menu": "Menu",
        "updated": "Última atualização", "about_sources": "Sobre e fontes",
        "review": "Dados da Liquipedia, da HLTV e da Esports Charts, conferidos evento por evento. Achou um erro?",
        "tell": "Conte para a gente", "credit": "é um projeto especial da",
        "also": "Conheça também:",
        "player": "Jogador", "country": "País", "titles": "Títulos", "won": "Venceu", "team": "Time",
        "event": "Evento", "year": "Ano", "winner": "Campeão", "roster": "Elenco", "mvp": "MVP",
        "rank": "#", "search": "Busque um jogador ou time", "no_mvp": "sem prêmio de MVP",
        "champions_list": "Campeões, evento por evento", "leaderboard": "Jogadores com mais títulos",
        "all_comps": "Todos", "total": "Total",
        "majors": "Majors", "mvp_awards": "Prêmios de MVP",
        "of_which_major": "em Majors",
        "appear": "Vezes no Top 20", "num1": "Nº 1", "top5": "Top 5", "best": "Melhor", "years": "Anos",
        "show_all": "Ver todos", "show_less": "Ver menos",
        "players_n": "{n} jogadores", "events_n": "{n} eventos",
        "source": "Fonte", "sources": "Fontes",
        "peak": "Pico de audiência", "hours": "Horas assistidas", "game": "Jogo",
        "see_all": "Ver o ranking completo",
        "first_person": "primeira pessoa", "third_person": "terceira pessoa",
    },
}

GAMES = [
    {"id": "cs", "name": "Counter-Strike", "short": "CS", "color": "#E8A33D"},
    {"id": "valorant", "name": "Valorant", "short": "VAL", "color": "#FF4655"},
    {"id": "r6", "name": "Rainbow Six", "short": "R6", "color": "#8CB4FF"},
    {"id": "cod", "name": "Call of Duty", "short": "COD", "color": "#7BC86C"},
    {"id": "ow", "name": "Overwatch", "short": "OW", "color": "#F99E1A"},
]
GAME = {g["id"]: g for g in GAMES}

COMP_NAMES = {
    "major": ("Valve Majors", "Majors da Valve"),
    "champions": ("Valorant Champions", "Valorant Champions"),
    "masters": ("VCT Masters", "VCT Masters"),
    "invitational": ("Six Invitational", "Six Invitational"),
    "majors": ("Rainbow Six Majors", "Majors de Rainbow Six"),
    "champs": ("Call of Duty Championship (Champs)", "Call of Duty Championship (Champs)"),
    "league": ("Overwatch League and OWCS World Finals", "Overwatch League e OWCS World Finals"),
    "worldcup": ("Overwatch World Cup (national teams)", "Copa do Mundo de Overwatch (seleções)"),
}
COMP_SHORT = {"major": "Major", "champions": "Champions", "masters": "Masters", "invitational": "SI",
              "majors": "Major", "champs": "Champs", "league": "OWL/OWCS", "worldcup": "World Cup"}

# CS team keys (Liquipedia TeamIcon keys) -> display names. Unknown keys show no team.
CS_TEAMS = {
    "astralis": "Astralis", "cloud9": "Cloud9", "c9": "Cloud9", "envyus": "Team EnVyUs", "team envyus": "Team EnVyUs",
    "nv": "Team EnVyUs", "falcons": "Team Falcons", "faze": "FaZe Clan", "faze clan": "FaZe Clan",
    "fnatic": "Fnatic", "fnc": "Fnatic", "furia": "FURIA", "gambit": "Gambit Esports", "gambit esports": "Gambit Esports",
    "ldlc": "Team LDLC", "team ldlc.com": "Team LDLC", "luminosity": "Luminosity Gaming", "lg": "Luminosity Gaming",
    "luminosity gaming": "Luminosity Gaming", "natus vincere": "Natus Vincere", "navi": "Natus Vincere",
    "ninjas in pyjamas": "Ninjas in Pyjamas", "nip": "Ninjas in Pyjamas", "outsiders": "Outsiders",
    "sk": "SK Gaming", "spirit": "Team Spirit", "virtus.pro": "Virtus.pro", "vp": "Virtus.pro",
    "vitality": "Team Vitality", "vit": "Team Vitality", "team vitality": "Team Vitality",
    "big": "BIG", "eg": "Evil Geniuses", "evil geniuses": "Evil Geniuses", "ence": "ENCE", "g2": "G2 Esports",
    "g2 esports": "G2 Esports", "heroic": "Heroic", "ibuypower": "iBUYPOWER", "immortals": "Immortals",
    "legacy": "Legacy", "mongolz": "The MongolZ", "the mongolz": "The MongolZ", "mouz": "MOUZ",
    "mousesports": "MOUZ", "north": "North", "og": "OG", "optic gaming": "OpTic Gaming",
    "team dignitas": "Team Dignitas", "team liquid": "Team Liquid", "team solomid": "Team SoloMid",
    "titan": "Titan", "verygames": "VeryGames", "virtus.pro 2012": "Virtus.pro", "windigo": "Windigo Gaming",
    "esc gaming": "ESC Gaming", "clan-mystik": "Clan-Mystik", "again": "AGAiN",
}


# Liquipedia's short team codes and loose spellings in the MVP awards -> one name per team
MVP_TEAMS = {"fla": "Florida Mayhem", "shd": "Shanghai Dragons", "ldn": "London Spitfire", "sfs": "San Francisco Shock",
             "dal": "Dallas Fuel", "canada": "Canada", "south korea": "South Korea", "usa": "United States",
             "w7m": "w7m esports", "faze": "FaZe Clan", "faze clan": "FaZe Clan"}


def mvp_team(name):
    return MVP_TEAMS.get((name or "").strip().lower(), name or "")


def cs_team(key):
    k = (key or "").lower().strip()
    k = re.sub(r"\s+(orig|updated|\d{4}(\s+\d+)?|nov \d{4}|esports1)$", "", k)
    k = re.sub(r"\s+(orig|updated|\d{4})$", "", k)
    return CS_TEAMS.get(k) or CS_TEAMS.get(key.lower().strip(), "")


# --------------------------------------------------------------------------
# Data
# --------------------------------------------------------------------------
def load(name, default=None):
    f = DATA / name
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else default


NAMES = {}  # (game, key) -> {"name": shown name, "page": Liquipedia page hint}
SAME_PLAYER = {"device": "dev1ce", "pasha": "pashabiceps", "o4": "04", "nbk": "nbk-", "joonas": "jnszki"}  # one person, two spellings in the sources


def YEAR_ORDER(p):
    """Best-of-the-year order: most times No. 1, then Top 5, then Top 10, then appearances, then best place."""
    return (-p["n1"], -p["top5"], -p.get("top10", 0), -p["n"], p["best"])


def pkey(name):
    k = name.strip().lower()
    return SAME_PLAYER.get(k, k)


def build_model():
    cs = load("cs.json")
    ev = load("events.json", {})
    flags = defaultdict(str)  # (game, key) -> code
    NAMES.clear()

    def setflag(g, name, cc, page=None):
        k = pkey(name)
        NAMES.setdefault((g, k), {"name": name, "page": page or ""})
        if page and not NAMES[(g, k)]["page"]:
            NAMES[(g, k)]["page"] = page
        c = CT.code(cc)
        if c and not flags[(g, k)]:
            flags[(g, k)] = c

    # ---- CS ------------------------------------------------------------
    for n, f in cs.get("flags", {}).items():
        setflag("cs", n, f)
    for g, d in load("flags_manual.json", {}).items():
        if not g.startswith("_"):
            for n, f in d.items():
                setflag(g, n, f)
    for m in cs["majors_by_player"]:
        setflag("cs", m["player"], m["flag"])
    for m in cs["major_mvps"]:
        setflag("cs", m["player"], m["flag"])
    for rows in cs["top20"].values():
        for r in rows:
            setflag("cs", r["player"], r["flag"])

    majors = {}
    for m in cs["majors_by_player"]:
        for e in m["events"]:
            x = majors.setdefault(e["page"], {"page": e["page"], "name": e["event"], "date": e["date"],
                                              "year": int(e["date"][:4]), "winner": cs_team(e["team_key"]),
                                              "roster": [], "mvp": []})
            x["roster"].append({"player": m["player"]})
    mv = {x["page"]: x for x in cs["major_mvps"]}
    for p, x in majors.items():
        if p in mv:
            x["mvp"] = [{"player": mv[p]["player"]}]
    cs_events = sorted(majors.values(), key=lambda e: e["date"], reverse=True)

    titles = {"cs": {"comps": [{"id": "major", "events": cs_events}]}}
    for g in ("valorant", "r6", "cod", "ow"):
        comps = []
        for cid, evs in ev.get(g, {}).items():
            for e in evs:
                for r in e["roster"]:
                    setflag(g, r["player"], r.get("country"), r.get("page"))
                for m in e["mvp"]:
                    setflag(g, m["player"], m.get("country") or m.get("flag"), m.get("page"))
            comps.append({"id": cid, "events": sorted(evs, key=lambda e: (e.get("date") or str(e["year"])), reverse=True)})
        titles[g] = {"comps": comps}

    # leaderboards of titles
    for g, t in titles.items():
        people = {}
        for c in t["comps"]:
            for e in c["events"]:
                for r in e["roster"]:
                    k = pkey(r["player"])
                    p = people.setdefault(k, {"player": r["player"], "cc": flags[(g, k)], "n": 0,
                                              "by": defaultdict(int), "events": []})
                    p["n"] += 1
                    p["by"][c["id"]] += 1
                    p["events"].append({"comp": c["id"], "year": e["year"], "name": e["name"], "team": e["winner"]})
        for p in people.values():
            p["events"].sort(key=lambda x: x["year"])
        t["leaders"] = sorted(people.values(), key=lambda p: (-p["n"], p["events"][0]["year"], p["player"].lower()))

    # ---- MVPs ------------------------------------------------------------
    mvps = {}
    # CS: HLTV MVPs at Liquipedia S-Tier events (Majors included)
    lst = []
    for x in cs["hltv_mvps_stier"]:
        lst.append({"player": x["player"], "event": x["event"], "year": int(x["date"][:4]), "date": x["date"],
                    "team": cs_team(x["team_key"]), "major": x["major"]})
    # Majors are always S-Tier; make sure every Major MVP is in the list
    have = {(pkey(x["player"]), x["year"]) for x in lst if x["major"]}
    for x in cs["major_mvps"]:
        if (pkey(x["player"]), int(x["date"][:4])) not in have:
            lst.append({"player": x["player"], "event": x["event"], "year": int(x["date"][:4]), "date": x["date"],
                        "team": cs_team(x["team_key"]), "major": True})
    mvps["cs"] = {"list": sorted(lst, key=lambda x: x["date"], reverse=True)}
    for g in ("valorant", "r6", "cod", "ow"):
        lst = []
        for c in titles[g]["comps"]:
            for e in c["events"]:
                for m in e["mvp"]:
                    lst.append({"player": m["player"], "event": e["name"], "year": e["year"],
                                "date": e.get("date") or str(e["year"]), "team": mvp_team(m.get("team")), "comp": c["id"]})
        mvps[g] = {"list": sorted(lst, key=lambda x: x["date"], reverse=True)}
    for g, m in mvps.items():
        people = {}
        for x in m["list"]:
            k = pkey(x["player"])
            p = people.setdefault(k, {"player": x["player"], "cc": flags[(g, k)], "n": 0, "major": 0, "events": []})
            p["n"] += 1
            p["major"] += 1 if x.get("major") else 0
            p["events"].append(x)
        for p in people.values():
            p["events"].sort(key=lambda x: x["date"])
        m["leaders"] = sorted(people.values(), key=lambda p: (-p["n"], -p["major"], p["events"][0]["date"]))

    # ---- Best of the year ------------------------------------------------
    year = {"cs": {"years": {int(y): rows for y, rows in cs["top20"].items()}}}
    people = {}
    for y, rows in year["cs"]["years"].items():
        for r in rows:
            k = pkey(r["player"])
            p = people.setdefault(k, {"player": r["player"], "cc": flags[("cs", k)], "n": 0, "n1": 0, "top5": 0,
                                      "top10": 0, "best": 99, "years": []})
            p["n"] += 1
            p["n1"] += r["pos"] == 1
            p["top5"] += r["pos"] <= 5
            p["top10"] += r["pos"] <= 10
            p["best"] = min(p["best"], r["pos"])
            p["years"].append((y, r["pos"]))
    for p in people.values():
        p["years"].sort()
    year["cs"]["leaders"] = sorted(people.values(), key=YEAR_ORDER)
    year["cs"]["leaders_by_n"] = sorted(people.values(), key=lambda p: (-p["n"], -p["n1"], -p["top5"], p["best"]))
    owmvp = load("ow_awards.json", [])
    for x in owmvp:
        setflag("ow", x["player"], x["flag"])
    year["ow"] = {"season_mvp": owmvp}

    # other games: each ranking is {source: {year: {"list": [{pos, player, team, (flag)}], url}}}
    def tally(g, lists):
        ppl = {}
        for src, y, rows in lists:
            for r in rows:
                setflag(g, r["player"], r.get("flag"))
                k = pkey(r["player"])
                p = ppl.setdefault(k, {"player": r["player"], "n": 0, "n1": 0, "top5": 0, "top10": 0, "best": 99, "years": []})
                p["n"] += 1
                p["n1"] += r["pos"] == 1
                p["top5"] += r["pos"] <= 5
                p["top10"] += r["pos"] <= 10
                p["best"] = min(p["best"], r["pos"])
                p["years"].append((y, r["pos"], src))
        for p in ppl.values():
            p["years"].sort()
        return sorted(ppl.values(), key=YEAR_ORDER)

    vr = load("valorant_rankings.json", {})
    year["valorant"] = {"raw": vr, "leaders": tally("valorant", [(s, int(y), v["list"]) for s in ("bo3", "sheep")
                                                                   for y, v in vr.get(s, {}).items()])}
    for y, v in vr.get("vct_awards", {}).items():
        if not y.startswith("_"):
            for r in v["list"]:
                setflag("valorant", r["player"], "")
    r6 = load("r6_rankings.json", {})
    year["r6"] = {"raw": r6, "leaders": tally("r6", [("siegegg", int(y), v["list"]) for y, v in r6.get("siegegg", {}).items()
                                                     if v["list"] and v["list"][0]["player"]])}
    for v in r6.get("sixstats", {}).values():
        for r in v["list"]:
            setflag("r6", r["player"], r.get("flag"))
    cr = load("cod_rankings.json", {})
    if cr:
        year["cod"] = {"raw": cr, "leaders": tally("cod", [(s, int(y), v["list"]) for s, d in cr.items() if isinstance(d, dict)
                                                           for y, v in d.items() if isinstance(v, dict) and "list" in v])}
        for x in cr.get("season_mvp", []):
            setflag("cod", x["player"], "")
    # countries still missing: the player's Liquipedia infobox (data/players.json)
    for g, d in load("players.json", {}).items():
        for k, v in d.items():
            if v.get("country") and not flags[(g, k)]:
                flags[(g, k)] = v["country"]
    for g in ("valorant", "r6", "cod"):
        for p in year.get(g, {}).get("leaders", []):
            p["cc"] = flags[(g, pkey(p["player"]))]
    for g in titles:
        for p in titles[g]["leaders"] + mvps[g]["leaders"]:
            p["cc"] = p["cc"] or flags[(g, pkey(p["player"]))]

    return {"titles": titles, "mvps": mvps, "year": year, "flags": flags,
            "views": load("viewership.json"), "games": load("games.json"), "cs_raw": cs,
            "teams": load("teams.json", {})}


# --------------------------------------------------------------------------
# HTML helpers
# --------------------------------------------------------------------------
USED_FLAGS = set()


def flag(cc, L):
    if not cc:
        return '<span class="flag flag--none" aria-hidden="true"></span>'
    USED_FLAGS.add(cc)
    n = CT.name(cc, L)
    return f'<img class="flag" src="{{PRE}}assets/flags/{CT.FLAG_FILE.get(cc, cc)}.svg" alt="{esc(n)}" title="{esc(n)}" width="20" height="15" loading="lazy">'


# Meta descriptions, 70 to 160 characters: what the page has, in plain words.
DESC = {
    "home": ("The greatest players and teams in Counter-Strike, Valorant, Rainbow Six, Call of Duty and Overwatch: world titles, MVP awards and yearly rankings.",
             "Os maiores jogadores e times de Counter-Strike, Valorant, Rainbow Six, Call of Duty e Overwatch: títulos mundiais, MVPs e rankings do ano."),
    "titles": ("Every world champion in Counter-Strike, Valorant, Rainbow Six, Call of Duty and Overwatch, event by event, and the players with the most titles.",
               "Todos os campeões mundiais de Counter-Strike, Valorant, Rainbow Six, Call of Duty e Overwatch, evento por evento, e quem mais venceu."),
    "mvps": ("Who has the most MVP awards in competitive shooters: HLTV awards in Counter-Strike and the official MVPs of world title events in the other games.",
             "Quem tem mais prêmios de MVP nos shooters: os da HLTV no Counter-Strike e os MVPs oficiais dos mundiais nos outros jogos."),
    "teams": ("The teams with the most top-tier titles in Counter-Strike, Valorant, Rainbow Six, Call of Duty and Overwatch, across all games and game by game.",
              "Os times com mais títulos de elite em Counter-Strike, Valorant, Rainbow Six, Call of Duty e Overwatch, no total e jogo a jogo."),
    "year": ("The end-of-year player rankings of Counter-Strike, Valorant, Rainbow Six, Call of Duty and Overwatch, and who made them most often.",
             "Os rankings de fim de ano de Counter-Strike, Valorant, Rainbow Six, Call of Duty e Overwatch, e quem mais apareceu neles."),
    "games": ("The most played shooters in the world: player figures from the publishers and Steam records for each game, with dates and sources.",
              "Os shooters mais jogados do mundo: números de jogadores das publicadoras e recordes no Steam de cada jogo, com datas e fontes."),
    "watched": ("The most watched shooter championships of all time, ranked by peak viewers, with hours watched where published. Data from Esports Charts.",
                "Os campeonatos de shooter mais assistidos de todos os tempos, por pico de audiência, com as horas assistidas. Dados da Esports Charts."),
    "about": ("How FPS Hall of Fame counts titles, MVP awards, teams and yearly rankings, which events are included and where the data comes from.",
              "Como o FPS Hall of Fame conta títulos, MVPs, times e rankings do ano, quais eventos entram e de onde vêm os dados."),
}


def path_of(pid, L):
    return PAGES[pid][0 if L == "en" else 1]


def href(pid, L, pre):
    p = path_of(pid, L)
    return pre + p if p else (pre or "./")


def fmt_int(n, L):
    s = f"{n:,}"
    return s.replace(",", ".") if L == "pt" else s


def fmt_date(d, L):
    if L == "pt":
        meses = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
                 "outubro", "novembro", "dezembro"]
        return f"{d.day} de {meses[d.month - 1]} de {d.year}"
    return d.strftime("%d %B %Y").lstrip("0")


def dense_ranks(items, key):
    """Competition ranking: 1, 2, 2, 4."""
    out, prev, rank = [], None, 0
    for i, it in enumerate(items, 1):
        k = key(it)
        if k != prev:
            rank, prev = i, k
        out.append((rank, it))
    return out


LOGO = ('<svg class="logo-mark" viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="16" r="11" fill="none" '
        'stroke="currentColor" stroke-width="2.4"/><path d="M16 1v8M16 23v8M1 16h8M23 16h8" stroke="currentColor" '
        'stroke-width="2.4" stroke-linecap="round"/><path d="M16 11.2l1.5 3 3.3.5-2.4 2.3.6 3.3-3-1.6-3 1.6.6-3.3-2.4-2.3 3.3-.5z" '
        'fill="var(--gold)"/></svg>')
INSTAGRAM = "https://www.instagram.com/viciadoemesportes/"
ICO = {
    "instagram": '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4.2"/><circle cx="17.2" cy="6.8" r="1.3" fill="currentColor" stroke="none"/></svg>',
    "moon": '<svg class="i-moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z" fill="currentColor"/></svg>',
    "sun": '<svg class="i-sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.5" fill="currentColor"/><path d="M12 1.5v3M12 19.5v3M1.5 12h3M19.5 12h3M4.6 4.6l2.1 2.1M17.3 17.3l2.1 2.1M4.6 19.4l2.1-2.1M17.3 6.7l2.1-2.1" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
    "menu": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
}


def wordmark():
    return f'{LOGO}<span class="wordmark">FPS <b>Hall of Fame</b></span>'


def head(L, pid, title, desc, pre):
    t = T[L]
    url = SITE + "/" + path_of(pid, L)
    alt = "".join(f'<link rel="alternate" hreflang="{T[x]["lang"]}" href="{SITE}/{path_of(pid, x)}">' for x in LANGS)
    alt += f'<link rel="alternate" hreflang="x-default" href="{SITE}/{path_of(pid, "en")}">'
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebSite", "@id": SITE + "/#site", "name": NAME, "url": SITE + "/", "inLanguage": ["en", "pt-BR"],
         "publisher": {"@id": SITE + "/#org"}},
        {"@type": "WebPage", "@id": url, "url": url, "name": title, "description": desc, "inLanguage": t["lang"],
         "isPartOf": {"@id": SITE + "/#site"}, "dateModified": UPDATED.isoformat()},
        {"@type": "Organization", "@id": SITE + "/#org", "name": "BiblioVerse", "url": "https://biblioverse.org",
         "sameAs": [LINKEDIN]}]}
    return f'''<!doctype html>
<html lang="{t["lang"]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index, follow, max-image-preview:large">
<link rel="canonical" href="{url}">
{alt}
<meta property="og:type" content="website">
<meta property="og:site_name" content="{NAME}">
<meta property="og:locale" content="{t["locale"]}">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{SITE}/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#2B2A72">
<meta name="color-scheme" content="dark light">
<link rel="icon" href="{pre}favicon.svg" type="image/svg+xml">
<link rel="icon" href="{pre}favicon-32.png" sizes="32x32">
<link rel="apple-touch-icon" href="{pre}apple-touch-icon.png">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False, separators=(",", ":"))}</script>
<script>document.documentElement.classList.add('js');try{{if(localStorage.getItem('fhof-theme')==='light')document.documentElement.dataset.theme='light'}}catch(e){{}}</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@500;600;700&family=Figtree:wght@400;500;600;700&display=swap" rel="stylesheet">
<script src="https://biblioverse.org/superbar_specials.js" defer></script>
<link rel="stylesheet" href="{pre}assets/styles.css?v={VERSION}">
</head>
'''


def topbar(L, pid, pre):
    t = T[L]

    i = 0 if L == "en" else 1

    def a(p, desc=False):
        cur = " aria-current=page" if p == pid else ""
        if desc and p in NAV_DESC:
            return f'<a href="{href(p, L, pre)}"{cur}><b>{t["nav"][p]}</b><span>{NAV_DESC[p][i]}</span></a>'
        return f'<a href="{href(p, L, pre)}"{cur}>{t["nav"][p]}</a>'

    def links():  # desktop: a link for one-page groups, a menu for the others
        out = []
        for g, ps in NAV_GROUPS:
            here = " is-here" if GROUP_OF.get(pid) == g else ""
            if len(ps) == 1:
                cur = " aria-current=page" if ps[0] == pid else ""
                out.append(f'<a class="ng-link{here}" href="{href(ps[0], L, pre)}"{cur}>{GROUP_NAME[g][i]}</a>')
            else:
                out.append(f'<div class="ng{here}"><button type="button" class="ng-btn" aria-expanded="false" aria-controls="ng-{g}">'
                           f'{GROUP_NAME[g][i]}<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M3 4.5 6 7.5 9 4.5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg></button>'
                           f'<div class="ng-menu" id="ng-{g}">{"".join(a(p, True) for p in ps)}</div></div>')
        return "".join(out)

    def mlinks():  # phone menu: every page under its group heading; About on its own
        out = []
        for g, ps in NAV_GROUPS:
            if g != "about":
                out.append(f'<p class="mnav-h">{GROUP_NAME[g][i]}</p>')
            out += [a(p) for p in ps]
        return "".join(out)
    other = "pt" if L == "en" else "en"
    lang_link = f'<a class="lang" href="{pre}{path_of(pid, other)}" hreflang="{T[other]["lang"]}" lang="{T[other]["lang"]}">{"PT" if other == "pt" else "EN"}</a>'
    return f'''<body>
<nav id="bvbar" class="bvbar" data-current="{BAR_KEY}" data-offset="none" data-bg="#1F1E5B" data-fg="#ffffff" data-accent="#E8EE3C" aria-label="BiblioVerse" style="position:relative;height:36px;z-index:9000;background:#1F1E5B"><a href="https://biblioverse.org" style="color:#fff;line-height:36px;padding:0 14px;font-weight:700;text-decoration:none;font-family:sans-serif">BiblioVerse</a></nav>
<a class="skip" href="#content">{t["skip"]}</a>
<header class="topbar">
 <div class="wrap topbar-in">
  <a class="logo" href="{href("home", L, pre)}" aria-label="{NAME}">{wordmark()}</a>
  <nav class="topnav" aria-label="{t["nav"]["home"]}">{links()}</nav>
  <div class="top-actions">
   <a class="icon-btn" href="{INSTAGRAM}" target="_blank" rel="noopener" aria-label="Instagram: @viciadoemesportes">{ICO["instagram"]}</a>
   {lang_link}
   <button class="icon-btn" id="theme" type="button" aria-label="{t["theme"]}" aria-pressed="false">{ICO["sun"]}{ICO["moon"]}</button>
   <details class="mnav"><summary class="icon-btn" aria-label="{t["menu"]}">{ICO["menu"]}</summary><nav class="mnav-list">{mlinks()}</nav></details>
  </div>
 </div>
</header>
'''


def footer(L, pre):
    t = T[L]
    cf = ""
    if CF_TOKEN:
        cf = ("<script defer src='https://static.cloudflareinsights.com/beacon.min.js' "
              f"data-cf-beacon='{{\"token\": \"{CF_TOKEN}\"}}'></script>\n")
    recs = [("https://goat.biblioverse.org", "GOATs"),
            ("https://brasilnotopodomundo.biblioverse.org", "Brasil no Topo do Mundo"),
            ("https://biggestclubs.biblioverse.org" + ("/en/" if L == "en" else ""), "Biggest Clubs" if L == "en" else "Maiores Clubes")]
    rec = "".join(f'<a href="{u}" target="_blank" rel="noopener">{n}</a>' for u, n in recs)
    credit = (f'{NAME} {t["credit"]} <a href="https://biblioverse.org" target="_blank" rel="noopener">BiblioVerse</a>. '
              f'© {UPDATED.year} BiblioVerse.')
    return f'''<footer class="footer">
 <div class="wrap">
  <a class="logo" href="{href("home", L, pre)}" aria-label="{NAME}">{wordmark()}</a>
  <p><strong>{t["updated"]}:</strong> <time datetime="{UPDATED.isoformat()}">{fmt_date(UPDATED, L)}</time> · <a href="{href("about", L, pre)}">{t["about_sources"]}</a></p>
  <p class="muted">{t["review"]} <a href="{LINKEDIN}" target="_blank" rel="noopener">{t["tell"]}</a>.</p>
  <p class="foot-rec"><strong>{t["also"]}</strong> {rec}</p>
  <p><a class="foot-ig" href="{INSTAGRAM}" target="_blank" rel="noopener" aria-label="Instagram: @viciadoemesportes">{ICO["instagram"]}<span>@viciadoemesportes</span></a></p>
  <p class="credit">{credit}</p>
 </div>
</footer>
<script src="{pre}assets/app.js?v={VERSION}"></script>
{cf}</body>
</html>
'''


def game_tabs(L, ids, panels, label):
    btn = "".join(
        f'<button type="button" role="tab" id="tab-{g}" aria-controls="p-{g}" aria-selected="{"true" if i == 0 else "false"}" '
        f'style="--gc:{GAME[g]["color"]}"><span class="dot"></span>{GAME[g]["name"]}</button>'
        for i, g in enumerate(ids))
    pan = "".join(
        f'<section class="panel" role="tabpanel" id="p-{g}" aria-labelledby="tab-{g}" data-game="{g}"{"" if i == 0 else " hidden"}>'
        f'<h2 class="panel-title" style="--gc:{GAME[g]["color"]}"><span class="dot"></span>{GAME[g]["name"]}</h2>{panels[g]}</section>'
        for i, g in enumerate(ids))
    return f'<div class="tabs" role="tablist" aria-label="{esc(label)}">{btn}</div>{pan}'


def bar(n, mx):
    w = 100 * n / mx if mx else 0
    return f'<span class="bar" aria-hidden="true"><span style="width:{w:.1f}%"></span></span>'


def rank_cell(r):
    cls = {1: " r1", 2: " r2", 3: " r3"}.get(r, "")
    return f'<td class="rk{cls}">{r}</td>'


PLAYERS = {}  # game -> key -> {"lp", "pos", "wp_en", "wp_pt"} from data/players.json
LP_WIKI = {"cs": "counterstrike", "valorant": "valorant", "r6": "rainbowsix", "cod": "callofduty", "ow": "overwatch"}
POS = {  # position id -> (EN, PT, short)
    "awper": ("AWPer", "AWPer", "AWP"), "rifler": ("Rifler", "Rifler", "RIF"), "igl": ("In-game leader", "Capitão (IGL)", "IGL"),
    "duelist": ("Duelist", "Duelista", "DUE"), "controller": ("Controller", "Controlador", "CTR"),
    "initiator": ("Initiator", "Iniciador", "INI"), "sentinel": ("Sentinel", "Sentinela", "SEN"),
    "entry": ("Entry fragger", "Entry", "ENT"), "support": ("Support", "Suporte", "SUP"), "flex": ("Flex", "Flex", "FLX"),
    "anchor": ("Anchor", "Âncora", "ANC"), "smg": ("SMG", "SMG", "SMG"), "ar": ("AR", "AR", "AR"),
    "tank": ("Tank", "Tanque", "TNK"), "dps": ("Damage (DPS)", "Dano (DPS)", "DPS"),
}
WP_ICON = '<svg viewBox="0 0 16 16" aria-hidden="true"><text x="8" y="12.5" text-anchor="middle" font-family="Georgia,serif" font-size="12" font-weight="700" fill="currentColor">W</text></svg>'


def pinfo(g, name):
    return PLAYERS.get(g, {}).get(pkey(name), {})


def pname(g, name, L, with_pos=False):
    """Linked player name: Liquipedia page on the name, Wikipedia as a small W when it exists."""
    d = pinfo(g, name)
    lp = d.get("lp")
    nm = esc(name)
    if lp:
        u = f'https://liquipedia.net/{LP_WIKI[g]}/{urllib.parse.quote(lp.replace(" ", "_"))}'
        nm = f'<a class="pn" href="{esc(u)}" target="_blank" rel="noopener" title="Liquipedia">{nm}</a>'
    wp = d.get("wp_pt") or d.get("wp_en") if L == "pt" else d.get("wp_en")
    if wp:
        nm += f'<a class="wp" href="{esc(wp)}" target="_blank" rel="noopener" title="Wikipedia" aria-label="{esc(name)} — Wikipedia">{WP_ICON}</a>'
    if with_pos and d.get("pos"):
        nm += pos_tags(d["pos"], L)
    return nm


def pos_tags(ps, L):
    return '<span class="pos-tags">' + "".join(
        f'<span class="ptag ptag--{p}" title="{esc(POS[p][0 if L == "en" else 1])}">{POS[p][2]}</span>' for p in ps if p in POS) + "</span>"


def player_cell(g, name, L, flags):
    return f'<td class="pl">{flag(flags[(g, pkey(name))], L)}<span>{pname(g, name, L, True)}</span></td>'


def short_event(name, year):
    """'IEM Katowice 2019' -> 'Katowice 2019'; falls back to the year."""
    generic = {"stage", "season", "major", "championship", "championships", "final", "finals", "playoffs", "cup",
               "winter", "spring", "summer", "fall", "autumn", "premier", "world", "global", "open", "masters",
               "series", "league", "pro", "showdown", "invitational", "grand", "the", "of", "one", "valorant",
               "cs", "csgo", "cs2", "counter", "strike", "lan", "event", "tour", "go", "esports", "sports",
               "edition", "playoff", "regular"}
    w = re.sub(r"[:\-–.]", " ", name).split()
    if not w or w[-1] != str(year):
        return str(year)
    for i in range(len(w) - 2, -1, -1):
        word = w[i]
        if word.isdigit() or word.lower() in generic:
            continue
        if i > 0 and w[i - 1] in ("New", "Rio", "São", "Sao", "Las", "Los", "Cluj"):
            word = w[i - 1] + " " + word
        return f"{word} {year}"
    return str(year)


def year_chips(evs, L, title_fn):
    return '<span class="chips">' + "".join(
        f'<span class="chip" title="{esc(title_fn(e))}">{esc(short_event(e["name"], e["year"]))}</span>' for e in evs) + "</span>"


def search_box(L, target, ph=None):
    ph = ph or T[L]["search"]
    return (f'<label class="search"><span class="sr">{ph}</span>'
            f'<input type="search" placeholder="{ph}" data-filter="{target}" autocomplete="off"></label>')


def collapsible_table(tid, head_html, rows, L, keep=15):
    more = ""
    if len(rows) > keep:
        more = (f'<button class="more" type="button" data-more="{tid}" data-all="{T[L]["show_all"]} ({len(rows)})" '
                f'data-less="{T[L]["show_less"]}">{T[L]["show_all"]} ({len(rows)})</button>')
    body = "".join(r if i < keep else r.replace("<tr", '<tr class="extra"', 1) for i, r in enumerate(rows))
    return (f'<div class="tbl-wrap"><table class="tbl" id="{tid}"><thead>{head_html}</thead><tbody>{body}</tbody></table></div>{more}')


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------
def comp_name(cid, L):
    return COMP_NAMES[cid][0 if L == "en" else 1]


# The biggest official championship of each game, for the "only the biggest" filter.
# CS and CoD count one competition only; in CS the MVP page filters to the Majors.
TOP_COMP = {"valorant": "champions", "r6": "invitational", "ow": "league"}
TOP_LABEL = {"valorant": ("Champions", "Champions"), "r6": ("Six Invitational", "Six Invitational"),
             "ow": ("the league title", "o título da liga")}


def only_switch(g, L, label_top):
    """Two-button switch: everything / only the biggest championship. app.js sets data-only on the panel."""
    all_ = "Everything" if L == "en" else "Tudo"
    return (f'<div class="only-switch" role="group" aria-label="{"Filter" if L == "en" else "Filtro"}">'
            f'<button type="button" data-only="all" aria-pressed="true">{all_}</button>'
            f'<button type="button" data-only="top" aria-pressed="false">{("Only " if L == "en" else "Só ") + esc(label_top)}</button></div>')


def title_leaders(comps):
    people = {}
    for c in comps:
        for e in c["events"]:
            for r in e["roster"]:
                k = pkey(r["player"])
                p = people.setdefault(k, {"player": r["player"], "n": 0, "by": defaultdict(int), "events": []})
                p["n"] += 1
                p["by"][c["id"]] += 1
                p["events"].append({"comp": c["id"], "year": e["year"], "name": e["name"], "team": e["winner"]})
    for p in people.values():
        p["events"].sort(key=lambda x: x["year"])
    return sorted(people.values(), key=lambda p: (-p["n"], p["events"][0]["year"], p["player"].lower()))


def titles_panel(g, M, L):
    t = T[L]
    tt = M["titles"][g]
    comps = tt["comps"]
    leaders = tt["leaders"]
    if not leaders:
        return f'<p class="muted">—</p>'
    top = TOP_COMP.get(g) if len(comps) > 1 else None

    def board(tid, comps_, leaders_):
        mx = leaders_[0]["n"]
        multi = len(comps_) > 1
        head_cols = "".join(f'<th class="num">{esc(COMP_SHORT[c["id"]])}</th>' for c in comps_) if multi else ""
        head_html = (f'<tr><th class="rk">{t["rank"]}</th><th>{t["player"]}</th>{head_cols}<th class="num">{t["total"] if multi else t["titles"]}</th>'
                     f'<th class="wide">{t["won"]}</th></tr>')
        rows = []
        for r, p in dense_ranks(leaders_, lambda p: p["n"]):
            cols = "".join(f'<td class="num">{p["by"].get(c["id"], 0) or "–"}</td>' for c in comps_) if multi else ""
            chips = year_chips(p["events"], L, lambda e: f'{e["name"]} · {e["team"]}')
            rows.append(f'<tr data-s="{esc((p["player"] + " " + " ".join(e["team"] for e in p["events"])).lower())}">'
                        f'{rank_cell(r)}{player_cell(g, p["player"], L, M["flags"])}{cols}'
                        f'<td class="num big">{p["n"]}{bar(p["n"], mx)}</td><td class="wide">{chips}</td></tr>')
        return collapsible_table(tid, head_html, rows, L, keep=20)

    out = []
    if top:
        out.append(only_switch(g, L, TOP_LABEL[g][L != "en"]))
    out.append(f'<div class="sub-head"><h3>{t["leaderboard"]}</h3>{search_box(L, f"lt-{g}")}</div>')
    if top:
        tc = [c for c in comps if c["id"] == top]
        out.append(f'<div class="not-top">{board(f"lt-{g}", comps, leaders)}</div>'
                   f'<div class="only-top">{board(f"lt-{g}-top", tc, title_leaders(tc))}</div>')
    else:
        out.append(board(f"lt-{g}", comps, leaders))
    # champions list per competition
    out.append(f'<h3>{t["champions_list"]}</h3>')
    for c in comps:
        hide = top and c["id"] != top
        if hide:
            out.append('<div class="not-top">')
        out.append(f'<h4 class="comp">{esc(comp_name(c["id"], L))} <span class="muted">· {t["events_n"].format(n=len(c["events"]))}</span></h4>')
        rows = []
        for e in c["events"]:
            ros = ", ".join(pname(g, r["player"], L) for r in e["roster"])
            mvp = ", ".join(pname(g, m["player"], L) for m in e["mvp"]) or f'<span class="muted">–</span>'
            rows.append(f'<tr><td class="num">{e["year"]}</td><td>{esc(e["name"])}</td><td class="win">{esc(e["winner"])}</td>'
                        f'<td class="ros">{ros}</td><td>{mvp}</td></tr>')
        head_html = (f'<tr><th class="num">{t["year"]}</th><th>{t["event"]}</th><th>{t["winner"]}</th>'
                     f'<th>{t["roster"]}</th><th>{t["mvp"]}</th></tr>')
        out.append(collapsible_table(f"ev-{g}-{c['id']}", head_html, rows, L, keep=12))
        if hide:
            out.append('</div>')
    return f'<div class="only-wrap">{"".join(out)}</div>' if top else "".join(out)


def mvp_leaders(lst):
    people = {}
    for x in lst:
        k = pkey(x["player"])
        p = people.setdefault(k, {"player": x["player"], "n": 0, "major": 0, "events": []})
        p["n"] += 1
        p["major"] += 1 if x.get("major") else 0
        p["events"].append(x)
    for p in people.values():
        p["events"].sort(key=lambda x: x["date"])
    return sorted(people.values(), key=lambda p: (-p["n"], p["events"][0]["date"], p["player"].lower()))


def mvps_panel(g, M, L):
    t = T[L]
    m = M["mvps"][g]
    leaders = m["leaders"]
    if not leaders:
        return f'<p class="muted">{t["no_mvp"]}</p>'
    is_cs = g == "cs"
    if is_cs:
        is_top, top_label = (lambda x: x.get("major")), "Majors"
    elif TOP_COMP.get(g) and len({x["comp"] for x in m["list"]}) > 1:
        is_top = lambda x: x.get("comp") == TOP_COMP[g]  # noqa: E731
        top_label = TOP_LABEL[g][L != "en"]
    else:
        is_top = None

    def board(tid, leaders_, show_major):
        mx = leaders_[0]["n"]
        head_html = (f'<tr><th class="rk">{t["rank"]}</th><th>{t["player"]}</th>'
                     + (f'<th class="num">{t["of_which_major"]}</th>' if show_major else "")
                     + f'<th class="num">{t["mvp"]}</th><th class="wide">{t["years"]}</th></tr>')
        rows = []
        for r, p in dense_ranks(leaders_, lambda p: p["n"]):
            chips = '<span class="chips">' + "".join(
                f'<span class="chip{" gold" if x.get("major") else ""}" title="{esc(x["event"])}{" · " + esc(x["team"]) if x.get("team") else ""}">{esc(short_event(x["event"], x["year"]))}</span>'
                for x in p["events"]) + "</span>"
            rows.append(f'<tr data-s="{esc(p["player"].lower())}">{rank_cell(r)}{player_cell(g, p["player"], L, M["flags"])}'
                        + (f'<td class="num">{p["major"] or "–"}</td>' if show_major else "")
                        + f'<td class="num big">{p["n"]}{bar(p["n"], mx)}</td><td class="wide">{chips}</td></tr>')
        return collapsible_table(tid, head_html, rows, L, keep=20)

    def listing(tid, lst):
        rows = []
        for x in lst:
            rows.append(f'<tr><td class="num">{x["year"]}</td><td>{esc(x["event"])}{" <span class=\"tag gold\">Major</span>" if x.get("major") else ""}</td>'
                        f'{player_cell(g, x["player"], L, M["flags"])}<td>{esc(x.get("team", ""))}</td></tr>')
        head_html = f'<tr><th class="num">{t["year"]}</th><th>{t["event"]}</th><th>{t["mvp"]}</th><th>{t["team"]}</th></tr>'
        return collapsible_table(tid, head_html, rows, L, keep=12)

    every = "Every MVP, event by event" if L == "en" else "Todos os MVPs, evento por evento"
    head = f'<div class="sub-head"><h3>{t["mvp_awards"]}</h3>{search_box(L, f"lm-{g}")}</div>'
    if not is_top:
        return head + board(f"lm-{g}", leaders, is_cs) + f'<h3>{every}</h3>' + listing(f"me-{g}", m["list"])
    top_list = [x for x in m["list"] if is_top(x)]
    tl = mvp_leaders(top_list)
    for p in tl:
        p["cc"] = M["flags"].get((g, pkey(p["player"])), "")
    return ('<div class="only-wrap">' + only_switch(g, L, top_label) + head
            + f'<div class="not-top">{board(f"lm-{g}", leaders, is_cs)}</div>'
            + f'<div class="only-top">{board(f"lm-{g}-top", tl, False)}</div>'
            + f'<h3>{every}</h3>'
            + f'<div class="not-top">{listing(f"me-{g}", m["list"])}</div>'
            + f'<div class="only-top">{listing(f"me-{g}-top", top_list)}</div></div>')


def page(L, pid, title, desc, body, pre):
    desc = desc or DESC[pid][0 if L == "en" else 1]
    return (head(L, pid, title, desc, pre) + topbar(L, pid, pre) + f'<main id="content">{body}</main>' + footer(L, pre)).replace("{PRE}", pre)


def kick(pid, L):
    g = GROUP_OF.get(pid)
    i = 0 if L == "en" else 1
    if g in ("players", "games"):
        return f'{GROUP_NAME[g][i]} <span class="kick-sep">·</span> {T[L]["nav"][pid]}'
    return T[L]["nav"][pid]


def intro(kicker, h1, lead):
    return f'<section class="intro wrap"><p class="kicker">{kicker}</p><h1>{h1}</h1><p class="lead">{lead}</p></section>'


def page_titles(M, L, pre):
    t = T[L]
    panels = {g["id"]: titles_panel(g["id"], M, L) for g in GAMES}
    if L == "en":
        h1, lead = "World titles", ("Who has lifted the biggest trophy in each shooter, and how many times. Counter-Strike counts the Valve Majors; "
                                    "Valorant, Champions and Masters; Rainbow Six, the Six Invitational and the Majors; Call of Duty, Champs; "
                                    "Overwatch, the league title and the World Cup. Only the players on the winning roster count, not coaches. "
                                    "Where a game has more than one, a switch shows only its biggest championship.")
    else:
        h1, lead = "Títulos mundiais", ("Quem levantou o maior troféu de cada shooter, e quantas vezes. No Counter-Strike contam os Majors da Valve; "
                                        "no Valorant, o Champions e os Masters; no Rainbow Six, o Six Invitational e os Majors; no Call of Duty, o Champs; "
                                        "no Overwatch, o título da liga e a Copa do Mundo. Contam só os jogadores do elenco campeão, não os técnicos. "
                                        "Quando o jogo tem mais de um, um seletor mostra só o maior campeonato.")
    body = intro(kick("titles", L), h1, lead) + f'<div class="wrap">{game_tabs(L, [g["id"] for g in GAMES], panels, h1)}</div>'
    return page(L, "titles", f'{h1} · {NAME}', "", body, pre)


def page_mvps(M, L, pre):
    t = T[L]
    panels = {g["id"]: mvps_panel(g["id"], M, L) for g in GAMES}
    if L == "en":
        h1 = "MVPs of the biggest events"
        lead = ("Counter-Strike: every HLTV MVP award at an S-Tier event (Liquipedia's top tier), with the Majors in gold. "
                "Other games: the official MVP of each world title event in the Titles page, where the event named one.")
    else:
        h1 = "MVPs dos maiores eventos"
        lead = ("Counter-Strike: todos os prêmios de MVP da HLTV em eventos Tier S (o nível mais alto da Liquipedia), com os Majors em dourado. "
                "Nos outros jogos: o MVP oficial de cada evento da página de Títulos, quando o evento escolheu um.")
    body = intro(kick("mvps", L), h1, lead) + f'<div class="wrap">{game_tabs(L, [g["id"] for g in GAMES], panels, h1)}</div>'
    return page(L, "mvps", f'{h1} · {NAME}', "", body, pre)


def page_year(M, L, pre):
    t = T[L]
    Y = M["year"]["cs"]
    flags = M["flags"]
    # leaderboard
    head_html = (f'<tr><th class="rk">{t["rank"]}</th><th>{t["player"]}</th><th class="num">{t["num1"]}</th><th class="num">{t["top5"]}</th>'
                 f'<th class="num">Top 10</th><th class="num">{t["appear"]}</th><th class="num">{t["best"]}</th><th class="wide">{t["years"]}</th></tr>')
    en = L == "en"

    def leader_table(g, tid, leaders, keep=20, label=None):
        rows = []
        mx = max(p["n1"] for p in leaders) or 1
        order = sorted(leaders, key=YEAR_ORDER)
        for r, p in dense_ranks(order, lambda p: YEAR_ORDER(p)[:4]):
            chips = '<span class="chips">' + "".join(
                f'<span class="chip{" gold" if x[1] == 1 else (" silver" if x[1] <= 5 else "")}" '
                f'title="{esc((label(x) if label else str(x[0])) + ": #" + str(x[1]))}">{esc(label(x) if label else str(x[0]))} · {x[1]}</span>'
                for x in p["years"]) + "</span>"
            rows.append(f'<tr data-s="{esc(p["player"].lower())}">{rank_cell(r)}{player_cell(g, p["player"], L, flags)}'
                        f'<td class="num big">{p["n1"] or "–"}{bar(p["n1"], mx) if p["n1"] else ""}</td><td class="num">{p["top5"] or "–"}</td>'
                        f'<td class="num">{p.get("top10") or "–"}</td><td class="num">{p["n"]}</td><td class="num">#{p["best"]}</td><td class="wide">{chips}</td></tr>')
        return collapsible_table(tid, head_html, rows, L, keep=keep)

    def grid(g, cards_in):
        """cards_in: [(title, url, source name, rows)]"""
        out = []
        for title, url, sname, rows in cards_in:
            lis = "".join(f'<li><span class="pos">{r.get("pos", "")}</span>{flag(flags[(g, pkey(r["player"]))], L)}'
                          f'<span>{pname(g, r["player"], L)}</span></li>' for r in rows)
            src = f'<p class="yr-src">{src_link(url, sname)}</p>' if url else ""
            out.append(f'<article class="yr"><h4>{esc(title)}</h4><ol>{lis}</ol>{src}</article>')
        return f'<div class="yr-grid">{"".join(out)}</div>'

    def sub(title, tid=None):
        return f'<div class="sub-head"><h3>{title}</h3>{search_box(L, tid) if tid else ""}</div>'

    yby = "Year by year" if en else "Ano a ano"
    cs_html = [sub("HLTV Top 20 players of the year" if en else "Top 20 da HLTV, jogadores do ano", "ly-cs"),
               f'<p class="note">{"HLTV has ranked the 20 best Counter-Strike players of every year since 2010, except 2012, the change from 1.6 to CS:GO. The 2026 list comes out in January." if en else "A HLTV elege os 20 melhores jogadores de Counter-Strike de cada ano desde 2010, menos 2012, ano da troca do 1.6 para o CS:GO. A lista de 2026 sai em janeiro."}</p>',
               leader_table("cs", "ly-cs", Y["leaders"]),
               f'<h3>{yby}</h3>',
               grid("cs", [(str(y), "", "", Y["years"][y]) for y in sorted(Y["years"], reverse=True)])]

    # HLTV world team ranking at the end of each year
    ht = load("hltv_teams.json", {}).get("year_end", {})

    def team_of(x):
        if x.get("team_key") and cs_team(x["team_key"]):
            return cs_team(x["team_key"])
        nm = x.get("team") or x.get("team_key", "")
        return ("? (time dinamarquês)" if not en else nm) if nm == "? (Danish team)" else nm
    if ht:
        n1 = defaultdict(list)
        for y, v in ht.items():
            n1[team_of(v["top"][0])].append(int(y))
        lead = sorted(n1.items(), key=lambda x: (-len(x[1]), min(x[1])))
        trs = "".join(f'<tr>{rank_cell(r)}<td>{esc(tm)}</td><td class="num big">{len(ys)}</td>'
                      f'<td class="wide"><span class="chips">{"".join(f"<span class=chip>{y}</span>" for y in sorted(ys))}</span></td></tr>'
                      for r, (tm, ys) in dense_ranks(lead, lambda x: len(x[1])))
        cards = []
        for y in sorted(ht, reverse=True):
            v = ht[y]
            lis = "".join(f'<li><span class="pos">{x["pos"]}</span><span>{esc(team_of(x))}</span></li>'
                          for x in v["top"][:10])
            when = f'{["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][v["month"] - 1]} {y}' if v.get("month") else y
            if not en and v.get("month"):
                when = f'{["jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez"][v["month"] - 1]} {y}'
            if v.get("date"):
                dd = int(v["date"][8:10])
                when = f'{dd} {when}' if en else f'{dd} {when}'
            if v.get("latest"):
                when += " · latest" if en else " · mais recente"
            src = f'<p class="yr-src">{src_link(v["url"], "HLTV" if "hltv.org" in v["url"] else "")}</p>' if v.get("url") else ""
            cards.append(f'<article class="yr"><h4>{esc(str(y))} <small>{esc(when)}</small></h4><ol>{lis}</ol>{src}</article>')
        cs_html += [sub("HLTV world ranking: number one at the end of the year" if en else "Ranking mundial da HLTV: número um no fim do ano"),
                    f'<p class="note">{"HLTV ranks the teams every week. This is the last ranking of each year; the small date says which one. HLTV first ranked teams in late 2011, tried again from late 2012 to March 2013, and has ranked them for good since September 2015, so 2013 and 2014 have no year-end ranking. HLTV’s own pages cannot be read by our tools, so from 2023 on each list comes from a news report of that ranking, linked on the card; the reports of the 2025 list confirm only the top 8." if en else "A HLTV ranqueia os times toda semana. Aqui vale o último ranking de cada ano; a data pequena diz qual. A HLTV ranqueou times pela primeira vez no fim de 2011, tentou de novo do fim de 2012 a março de 2013 e ranqueia sem parar desde setembro de 2015, então 2013 e 2014 não têm ranking de fim de ano. As páginas da própria HLTV não podem ser lidas pelas nossas ferramentas, então de 2023 em diante cada lista vem de uma notícia sobre aquele ranking, com link no cartão; as notícias da lista de 2025 só confirmam até o 8º lugar."}</p>',
                    f'<div class="tbl-wrap"><table class="tbl"><thead><tr><th class="rk">{t["rank"]}</th><th>{t["team"]}</th><th class="num">{"Years at #1" if en else "Anos em 1º"}</th><th class="wide">{t["years"]}</th></tr></thead><tbody>{trs}</tbody></table></div>',
                    f'<h3>{"Top 10 at the end of each year" if en else "Top 10 no fim de cada ano"}</h3>',
                    f'<div class="yr-grid">{"".join(cards)}</div>']

    # VALORANT
    VY = M["year"]["valorant"]
    vr = VY["raw"]
    src_name = {"bo3": "bo3.gg", "sheep": "Sheep Esports"}
    v_cards = [(f'{y} · {src_name[s]}', v["url"], src_name[s], v["list"])
               for s in ("bo3", "sheep") for y, v in vr.get(s, {}).items()]
    v_cards.sort(key=lambda c: c[0], reverse=True)
    vct = vr.get("vct_awards", {})
    vct_rows = "".join(f'<tr><td class="num">{y}</td><td>{esc(r["region"])}</td>{player_cell("valorant", r["player"], L, flags)}<td>{esc(r["team"])}</td></tr>'
                       for y in sorted((k for k in vct if not k.startswith("_")), reverse=True) for r in vct[y]["list"])
    vct_src = " · ".join(src_link(vct[y]["url"]) for y in sorted(k for k in vct if not k.startswith("_")))
    val_html = [sub("Year-end Top 20 rankings" if en else "Top 20 de fim de ano", "ly-val"),
                f'<p class="note">{"VALORANT has no ranking with the weight of HLTV’s, and VLR.gg publishes no yearly list. The only complete yearly Top 20 is bo3.gg’s (2024 and 2025, out on 30 December). Sheep Esports’ 2026 list is a vote by a panel of players, coaches and casters, of the players at Champions. The 2026 bo3.gg list is not out yet." if en else "O VALORANT não tem um ranking com o peso do da HLTV, e a VLR.gg não publica lista anual. O único Top 20 anual completo é o do bo3.gg (2024 e 2025, sai em 30 de dezembro). A lista de 2026 da Sheep Esports é um voto de um painel de jogadores, técnicos e narradores, entre os jogadores do Champions. A lista de 2026 do bo3.gg ainda não saiu."}</p>',
                leader_table("valorant", "ly-val", VY["leaders"], label=lambda x: f"{x[0]}"),
                f'<h3>{yby}</h3>', grid("valorant", v_cards),
                sub("VCT Player of the Year, by league" if en else "Jogador do ano da VCT, por liga"),
                f'<p class="note">{"Riot’s official season awards name one player of the year in each of the four international leagues, not one for the world." if en else "Os prêmios oficiais da Riot elegem um jogador do ano em cada uma das quatro ligas internacionais, não um para o mundo."} {vct_src}</p>',
                f'<div class="tbl-wrap"><table class="tbl"><thead><tr><th class="num">{t["year"]}</th><th>{"League" if en else "Liga"}</th><th>{t["player"]}</th><th>{t["team"]}</th></tr></thead><tbody>{vct_rows}</tbody></table></div>']

    # Rainbow Six
    RY = M["year"]["r6"]
    r6 = RY["raw"]
    r_cards = [(f'{"Year" if en else "Ano"} {k} ({v["season"]}) · SiegeGG', v["list"][0].get("url", "") or v["page"], "SiegeGG", v["list"])
               for k, v in sorted(r6.get("siegegg", {}).items(), key=lambda x: -int(x[0])) if v["list"] and v["list"][0]["player"]]
    s_cards = [(f'{y} · SixStats', v["page"], "Liquipedia", v["list"]) for y, v in r6.get("sixstats", {}).items()]
    r6_html = [sub("SiegeGG players of the year" if en else "Melhores do ano da SiegeGG", "ly-r6"),
               f'<p class="note">{"SiegeGG, the main Rainbow Six news site, has ranked the best players of each Rainbow Six year (which starts in early spring) since Year 4, 2019–20: a Top 10 until Year 7 and a Top 20 from Year 10. It paused the awards for Years 8 and 9 (2023–25) and brought them back with Year 10." if en else "A SiegeGG, principal site de notícias de Rainbow Six, elege os melhores jogadores de cada ano do Rainbow Six (que começa no início da primavera do hemisfério norte) desde o Ano 4, 2019–20: um Top 10 até o Ano 7 e um Top 20 a partir do Ano 10. Ela pausou os prêmios nos Anos 8 e 9 (2023–25) e voltou no Ano 10."}</p>',
               leader_table("r6", "ly-r6", RY["leaders"], label=lambda x: f'{"Y" if en else "A"}{x[0]}'),
               f'<h3>{yby}</h3>', grid("r6", r_cards),
               sub("SixStats Top 20 of 2025" if en else "Top 20 de 2025 da SixStats"),
               f'<p class="note">{"SixStats, a stats site, made its own Top 20 for 2025 with a committee of eight casters and former players. Shown apart, not counted above." if en else "A SixStats, site de estatísticas, fez o próprio Top 20 de 2025 com um comitê de oito narradores e ex-jogadores. Aparece à parte, sem contar na tabela acima."}</p>',
               grid("r6", s_cards)]

    # Call of Duty
    cod_html = [f'<p class="note">{"No end-of-year ranking has become the reference for this game yet, so none is counted here." if en else "Nenhum ranking de fim de ano virou referência neste jogo ainda, então nenhum é contado aqui."}</p>']
    CY = M["year"].get("cod")
    if CY:
        cr = CY["raw"]
        c_cards = []
        for s, d in cr.items():
            if not isinstance(d, dict):
                continue
            for y, v in d.items():
                if isinstance(v, dict) and "list" in v:
                    c_cards.append((f'{y} · {v.get("edition", "")}',v.get("url", ""), v.get("source", s), v["list"]))
        c_cards.sort(key=lambda c: c[0], reverse=True)
        cod_html = [sub(cr.get("_title_en", "Players of the year") if en else cr.get("_title_pt", "Melhores do ano"), "ly-cod"),
                    f'<p class="note">{cr.get("_note_en" if en else "_note_pt", "")}</p>',
                    leader_table("cod", "ly-cod", CY["leaders"]), f'<h3>{yby}</h3>', grid("cod", c_cards)]
        sm = cr.get("season_mvp", [])
        if sm:
            rows_ = "".join(f'<tr><td class="num">{x["year"]}</td>{player_cell("cod", x["player"], L, flags)}<td>{esc(x["team"])}</td></tr>' for x in sm)
            note = ("The league’s official award for the best player of the regular season, since the league began in 2020." if en
                    else "O prêmio oficial da liga para o melhor jogador da temporada regular, desde que a liga começou, em 2020.")
            cod_html += [sub("Call of Duty League season MVP" if en else "MVP da temporada da Call of Duty League"),
                         f'<p class="note">{note}</p>',
                         f'<div class="tbl-wrap"><table class="tbl"><thead><tr><th class="num">{t["year"]}</th><th>{t["player"]}</th>'
                         f'<th>{t["team"]}</th></tr></thead><tbody>{rows_}</tbody></table></div>']

    # Overwatch season MVP
    ow = M["year"]["ow"]["season_mvp"]
    ow_rows = "".join(f'<tr><td class="num">{x["year"]}</td>{player_cell("ow", x["player"], L, flags)}<td>{esc(x["team"])}</td></tr>'
                      for x in sorted(ow, key=lambda x: -x["year"]))
    ow_html = (f'<h3>{"Overwatch League regular season MVP" if L == "en" else "MVP da temporada regular da Overwatch League"}</h3>'
               f'<p class="note">{"The league named a season MVP from 2018 to 2023, when it ended. The Overwatch Champions Series, its successor, has no season award." if L == "en" else "A liga elegeu um MVP da temporada de 2018 a 2023, quando acabou. A Overwatch Champions Series, que veio depois, não tem prêmio de temporada."}</p>'
               f'<div class="tbl-wrap"><table class="tbl"><thead><tr><th class="num">{t["year"]}</th><th>{t["player"]}</th><th>{t["team"]}</th></tr></thead><tbody>{ow_rows}</tbody></table></div>')
    ow_html = M["year"]["ow"].get("extra_html", "") + ow_html
    panels = {"cs": "".join(cs_html), "ow": ow_html, "valorant": "".join(val_html),
              "r6": "".join(r6_html), "cod": "".join(cod_html)}
    if L == "en":
        h1, lead = "Best of the year", "The end-of-year rankings of each game, year by year, and how often each player made them. Players are ordered by times at No. 1, then times in the Top 5, then in the Top 10, then appearances."
    else:
        h1, lead = "Melhores do ano", "Os rankings de fim de ano de cada jogo, ano a ano, e quantas vezes cada jogador entrou neles. A ordem é: mais vezes em 1º, depois mais vezes no Top 5, depois no Top 10, depois total de aparições."
    body = intro(kick("year", L), h1, lead) + f'<div class="wrap">{game_tabs(L, ["cs", "valorant", "r6", "cod", "ow"], panels, h1)}</div>'
    return page(L, "year", f'{h1} · {NAME}', "", body, pre)


def src_link(url, name=""):
    if not url:
        return ""
    dom = re.sub(r"^https?://(www\.)?", "", url).split("/")[0]
    return f'<a href="{esc(url)}" target="_blank" rel="noopener">{esc(name or dom)}</a>'


def tname(team, L):
    """Linked team name: Liquipedia on the name, Wikipedia as a small W when it exists."""
    nm = esc(team.get("name") or team["team"])
    if team.get("lp"):
        nm = f'<a class="pn" href="{esc(team["lp"])}" target="_blank" rel="noopener" title="Liquipedia">{nm}</a>'
    wp = (team.get("wp_pt") or team.get("wp_en")) if L == "pt" else team.get("wp_en")
    if wp:
        nm += f'<a class="wp" href="{esc(wp)}" target="_blank" rel="noopener" title="Wikipedia" aria-label="{esc(team.get("name") or team["team"])} — Wikipedia">{WP_ICON}</a>'
    return nm


TEAM_TOP = {"cs": ("Majors", "Majors"), "valorant": ("Champions", "Champions"), "r6": ("Six Invitational", "Six Invitational"),
            "cod": ("Champs", "Champs"), "ow": ("the league title", "o título da liga")}
TEAM_TOP_COL = {"cs": "Majors", "valorant": "Champions", "r6": "SI", "cod": "Champs", "ow": "OWL/OWCS"}


def teams_panel(g, M, L):
    t = T[L]
    en = L == "en"
    d = (M.get("teams") or {}).get(g)
    if not d or not d["teams"]:
        return '<p class="muted">—</p>'

    def label(e):
        y = e["date"][:4]
        if e["top"] and g == "cod":
            return f"Champs {y}"
        if e["top"] and g == "ow":
            return ("OWCS " if "Champions Series" in e["name"] else "OWL ") + y
        return short_event(e["name"], int(y)) if y else e["name"]

    def chips(evs, all_):
        top_ = [e for e in evs if e["top"]]
        rest = [e for e in evs if not e["top"]] if all_ else []
        out = ""
        if top_:
            out += '<span class="chips">' + "".join(
                f'<span class="chip gold" title="{esc(e["name"])}{" · " + esc(e["as"]) if e["as"] else ""}">{esc(label(e))}</span>'
                for e in top_) + "</span>"
        if rest:
            more = (f'{len(rest)} other S-Tier title{"s" if len(rest) > 1 else ""}' if en else
                    f'{len(rest)} outro{"s" if len(rest) > 1 else ""} título{"s" if len(rest) > 1 else ""} Tier S')
            if top_:
                more = ("+ " if en else "+ ") + more
            items = "".join(f'<li><span class="muted">{esc(e["date"][:4])}</span> {esc(e["name"])}'
                            f'{" <span class=\"muted\">(" + esc(e["as"]) + ")</span>" if e["as"] and e["as"] != e.get("team_now") else ""}</li>'
                            for e in reversed(rest))
            out += f'<details class="evs"><summary>{more}</summary><ul>{items}</ul></details>'
        return out

    def board(tid, teams, key, show_top):
        mx = max(x[key] for x in teams)
        head_html = (f'<tr><th class="rk">{t["rank"]}</th><th>{"Team" if en else "Time"}</th>'
                     + (f'<th class="num">{TEAM_TOP_COL[g]}</th>' if show_top else "")
                     + f'<th class="num">{"Titles" if en else "Títulos"}</th><th class="wide">{t["won"]}</th></tr>')
        rows = []
        for r, x in dense_ranks(teams, lambda x: (x[key], x["top"])):
            evs = x["events"]
            for e in evs:
                e["team_now"] = x.get("name") or x["team"]
            rows.append(f'<tr data-s="{esc((x.get("name", "") + " " + x["team"] + " " + " ".join(e["as"] for e in x["events"])).lower())}">{rank_cell(r)}'
                        f'<td class="pl"><span>{tname(x, L)}</span></td>'
                        + (f'<td class="num">{x["top"] or "–"}</td>' if show_top else "")
                        + f'<td class="num big">{x[key]}{bar(x[key], mx)}</td><td class="wide">{chips(evs, show_top)}</td></tr>')
        return collapsible_table(tid, head_html, rows, L, keep=20)

    every = sorted(d["teams"], key=lambda x: (-x["n"], -x["top"], x["team"].lower()))
    top = sorted([x for x in d["teams"] if x["top"]], key=lambda x: (-x["top"], -x["n"], x["team"].lower()))
    note = (f'<p class="note">{d["events"]} S-Tier events, from {d["first"][:4]} to {d["last"][:4]}. The gold chips are {esc(TEAM_TOP[g][0])}.</p>' if en else
            f'<p class="note">{d["events"]} eventos Tier S, de {d["first"][:4]} a {d["last"][:4]}. Os destaques em dourado são {esc(TEAM_TOP[g][1])}.</p>')
    return ('<div class="only-wrap">' + only_switch(g, L, TEAM_TOP[g][0 if en else 1])
            + f'<div class="sub-head"><h3>{"Teams with the most titles" if en else "Times com mais títulos"}</h3>{search_box(L, f"tt-{g}")}</div>'
            + f'<div class="not-top">{note}{board(f"tt-{g}", every, "n", True)}</div>'
            + f'<div class="only-top">{board(f"tt-{g}-top", top, "top", False)}</div></div>')


def orgs_section(M, L):
    """Organisations with S-Tier titles in more than one game."""
    en = L == "en"
    T_ = M.get("teams") or {}
    orgs = {}
    for g in GAMES:
        for x in T_.get(g["id"], {}).get("teams", []):
            o = orgs.setdefault(x.get("org") or x["team"], {"org": x.get("org") or x["team"], "by": {}, "members": []})
            b = o["by"].setdefault(g["id"], {"n": 0, "top": 0})
            b["n"] += x["n"]
            b["top"] += x["top"]
            o["members"].append(x)
    for o in orgs.values():
        o["games"] = len(o["by"])
        o["n"] = sum(b["n"] for b in o["by"].values())
        o["top"] = sum(b["top"] for b in o["by"].values())
        o["top_games"] = sum(1 for b in o["by"].values() if b["top"])
        same = [m for m in o["members"] if m["team"] == o["org"]] or sorted(o["members"], key=lambda m: -m["n"])
        link = dict(same[0])
        link["name"] = o["org"] if not same[0]["team"] == o["org"] else (same[0].get("name") or o["org"])
        link["wp_en"] = next((m["wp_en"] for m in same + o["members"] if m.get("wp_en")), "")
        link["wp_pt"] = next((m["wp_pt"] for m in same + o["members"] if m.get("wp_pt")), "")
        o["link"] = link
    ids = [g["id"] for g in GAMES]

    def table(tid, rows_, key, games_key):
        mx = max(o[key] for o in rows_)
        head = (f'<tr><th class="rk">#</th><th>{"Organisation" if en else "Organização"}</th>'
                + "".join(f'<th class="num" style="--gc:{GAME[i]["color"]}"><span class="dot"></span> {GAME[i]["short"]}</th>' for i in ids)
                + f'<th class="num">{"Games" if en else "Jogos"}</th><th class="num">{"Titles" if en else "Títulos"}</th></tr>')
        out = []
        for r, o in dense_ranks(rows_, lambda o: (o[key], o[games_key])):
            cells = ""
            for i in ids:
                b = o["by"].get(i)
                v = (b[key] if b else 0)
                tip = ""
                if b and key == "n" and b["top"]:
                    tip = f'<span class="topc" title="{esc(TEAM_TOP[i][0 if en else 1])}">{b["top"]}</span>'
                cells += f'<td class="num">{v or "–"}{tip}</td>'
            out.append(f'<tr data-s="{esc((o["org"] + " " + " ".join(m["team"] for m in o["members"])).lower())}">{rank_cell(r)}'
                       f'<td class="pl"><span>{tname(o["link"], L)}</span></td>{cells}'
                       f'<td class="num">{o[games_key]}</td><td class="num big">{o[key]}{bar(o[key], mx)}</td></tr>')
        return collapsible_table(tid, head, out, L, keep=20)

    multi = sorted([o for o in orgs.values() if o["games"] > 1], key=lambda o: (-o["n"], -o["games"], o["org"].lower()))
    multi_top = sorted([o for o in orgs.values() if o["top_games"] > 1], key=lambda o: (-o["top"], -o["top_games"], o["org"].lower()))
    if not multi:
        return ""
    note = ("Organisations with S-Tier titles in more than one of the five games, ordered by titles, then number of games. "
            "Franchise teams that carry the brand count for it (Atlanta FaZe and FaZe Vegas for FaZe Clan, OpTic Texas for OpTic Gaming, "
            "Los Angeles Thieves for 100 Thieves). The small gold number is how many of those titles are the game's biggest championship."
            if en else
            "Organizações com títulos Tier S em mais de um dos cinco jogos, na ordem de títulos e depois de número de jogos. "
            "Times de franquia que levam a marca contam para ela (Atlanta FaZe e FaZe Vegas para a FaZe Clan, OpTic Texas para a OpTic Gaming, "
            "Los Angeles Thieves para a 100 Thieves). O número pequeno em dourado diz quantos desses títulos são do maior campeonato do jogo.")
    sw = (f'<div class="only-switch" role="group" aria-label="{"Filter" if en else "Filtro"}">'
          f'<button type="button" data-only="all" aria-pressed="true">{"All S-Tier" if en else "Todo Tier S"}</button>'
          f'<button type="button" data-only="top" aria-pressed="false">{"Only the biggest championships" if en else "Só os maiores campeonatos"}</button></div>')
    return (f'<section class="orgs only-wrap"><h2 class="sec">{"Across games" if en else "Em mais de um jogo"}</h2>{sw}'
            f'<div class="sub-head"><p class="note">{note}</p>{search_box(L, "orgs")}</div>'
            f'<div class="not-top">{table("orgs", multi, "n", "games")}</div>'
            f'<div class="only-top">{table("orgs-top", multi_top, "top", "top_games")}</div></section>')


def page_teams(M, L, pre):
    t = T[L]
    panels = {g["id"]: teams_panel(g["id"], M, L) for g in GAMES}
    if L == "en":
        h1 = "Teams with the most titles"
        lead = ("Every S-Tier title in each shooter, the top level of Liquipedia, counted for the winning team, first across games and then game by game. "
                "A switch keeps only the biggest championship: the Majors in Counter-Strike, Champions in Valorant, "
                "the Six Invitational in Rainbow Six, Champs in Call of Duty and the league title in Overwatch.")
    else:
        h1 = "Times com mais títulos"
        lead = ("Todos os títulos Tier S de cada shooter, o nível mais alto da Liquipedia, contados para o time campeão, primeiro somando os jogos e depois jogo a jogo. "
                "Um seletor deixa só o maior campeonato: os Majors no Counter-Strike, o Champions no Valorant, "
                "o Six Invitational no Rainbow Six, o Champs no Call of Duty e o título da liga no Overwatch.")
    per_game = "By game" if L == "en" else "Por jogo"
    body = (intro(t["nav"]["teams"], h1, lead) + f'<div class="wrap">{orgs_section(M, L)}'
            f'<h2 class="sec">{per_game}</h2>{game_tabs(L, [g["id"] for g in GAMES], panels, h1)}</div>')
    return page(L, "teams", f'{h1} · {NAME}', "", body, pre)


def page_watched(M, L, pre):
    t = T[L]
    V = M["views"] or {"events": []}
    allev = sorted(V.get("events", []), key=lambda e: -e["peak_viewers"])
    marks = {"nimo": "*", "prelim": "†"}
    head_html = (f'<tr><th class="rk">{t["rank"]}</th><th>{t["event"]}</th><th>{t["game"]}</th><th class="num">{t["year"]}</th>'
                 f'<th class="num">{t["peak"]}</th><th class="num">{t["hours"]}</th><th>{t["source"]}</th></tr>')

    def table(tid, evs):
        mx = max((e["peak_viewers"] for e in evs), default=1)
        rows = []
        for r, e in dense_ranks(evs, lambda e: e["peak_viewers"]):
            hrs = fmt_int(e["hours_watched"], L) if e.get("hours_watched") else "–"
            persp = "" if e.get("persp") == "first" else f' <span class="tag">{"TPS" if e.get("persp") == "third" else "FPS/TPS"}</span>'
            mk = marks.get(e.get("flag"), "")
            rows.append(f'<tr data-s="{esc((e["event"] + " " + e["game"]).lower())}">{rank_cell(r)}<td>{esc(e["event"])}{mk}</td><td>{esc(e["game"])}{persp}</td>'
                        f'<td class="num">{e["year"]}</td><td class="num big">{fmt_int(e["peak_viewers"], L)}{bar(e["peak_viewers"], mx)}</td>'
                        f'<td class="num">{hrs}</td><td class="src">{src_link(e.get("source_url"), e.get("source_name"))}</td></tr>')
        ph = "Search an event or game" if L == "en" else "Busque um evento ou jogo"
        return (f'<div class="sub-head"><h3>{t["peak"]}</h3>{search_box(L, tid, ph)}</div>'
                + collapsible_table(tid, head_html, rows, L, keep=25))

    fps = [e for e in allev if e.get("persp") == "first"]
    if L == "en":
        foot = ("* Most of this peak came from the Nimo TV platform; without it, about 1.4 million. "
                "† Preliminary figure, published right after the event. TPS = third-person shooter. "
                "Riot's own Valorant figures include China and are much higher (9.1 million at Champions 2024), so they are not comparable.")
        lab = [("fps", "First-person shooters"), ("all", "All shooters")]
    else:
        foot = ("* A maior parte desse pico veio da plataforma Nimo TV; sem ela, cerca de 1,4 milhão. "
                "† Número preliminar, publicado logo depois do evento. TPS = shooter em terceira pessoa. "
                "Os números da própria Riot para o Valorant incluem a China e são bem maiores (9,1 milhões no Champions 2024), então não dá para comparar.")
        lab = [("fps", "Shooters em primeira pessoa"), ("all", "Todos os shooters")]
    tabs = "".join(f'<button type="button" role="tab" id="tab-{k}" aria-controls="p-{k}" aria-selected="{"true" if i == 0 else "false"}" style="--gc:var(--gold)"><span class="dot"></span>{v}</button>'
                   for i, (k, v) in enumerate(lab))
    panels = (f'<section class="panel" role="tabpanel" id="p-fps" aria-labelledby="tab-fps"><h2 class="panel-title">{lab[0][1]}</h2>{table("vw-fps", fps)}</section>'
              f'<section class="panel" role="tabpanel" id="p-all" aria-labelledby="tab-all" hidden><h2 class="panel-title">{lab[1][1]}</h2>{table("vw-all", allev)}</section>')
    if L == "en":
        h1 = "The most watched shooter championships"
        lead = ("Ranked by peak viewers: the most people watching at the same moment, as measured by Esports Charts, "
                "which leaves out Chinese platforms. Hours watched, where published, show how long the audience stayed.")
    else:
        h1 = "Os campeonatos de shooter mais assistidos"
        lead = ("Em ordem de pico de audiência: o maior número de pessoas assistindo ao mesmo tempo, na medição da Esports Charts, "
                "que deixa de fora as plataformas chinesas. As horas assistidas, quando publicadas, mostram quanto tempo o público ficou.")
    body = intro(kick("watched", L), h1, lead) + (
        f'<div class="wrap"><div class="tabs" role="tablist" aria-label="{esc(h1)}">{tabs}</div>{panels}'
        f'<p class="note foot">{foot}</p></div>')
    return page(L, "watched", f'{h1} · {NAME}', "", body, pre)


MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
             "October", "November", "December"]
MONTHS_PT = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
             "outubro", "novembro", "dezembro"]


def tr_when(s):
    """English date notes in games.json -> Portuguese."""
    fixed = {"last 30 days": "últimos 30 dias", "first 3 days": "primeiros 3 dias",
             "App Store page": "página na App Store", "Smilegate fact sheet": "ficha da Smilegate"}
    if s in fixed:
        return fixed[s]
    s = re.sub(r"Q(\d) (\d{4})", r"\1º trimestre de \2", s)
    for en, pt in zip(MONTHS_EN, MONTHS_PT):
        s = re.sub(rf"\b{en}\b", pt, s)
        s = re.sub(rf"\b{en[:3]}\b", pt[:3], s)
    s = re.sub(r"^(\d{1,2}) ([a-zç]+) (\d{4})$", r"\1 de \2 de \3", s)
    s = re.sub(r"^([a-zç]+) (\d{4})$", r"\1 de \2", s)
    return s


def page_games(M, L, pre):
    t = T[L]
    G = (M["games"] or {}).get("games", [])
    cards = []
    for g in G:
        facts = []

        def fact(label, d, fmt=lambda v: fmt_int(v, L)):
            if d and d.get("value"):
                when = d.get("date") or d.get("period") or ""
                if L == "pt":
                    when = tr_when(when)
                extra = f' <span class="muted">({esc(when)})</span>' if when else ""
                facts.append(f'<div class="fact"><dt>{label}</dt><dd>{fmt(d["value"])}{extra} {src_link(d.get("url"), "↗")}</dd></div>')
        kind = (g.get("official_players") or {}).get("kind", "")
        KIND = {"MAU": ("monthly players", "jogadores por mês"), "DAU": ("daily players", "jogadores por dia"),
                "total players": ("total players", "jogadores no total"), "downloads": ("downloads", "downloads"),
                "registered": ("registered accounts", "contas registradas"),
                "players in one day": ("players in one day", "jogadores em um dia")}
        kl = KIND.get(kind, (kind, kind))[0 if L == "en" else 1]
        fact(("Official: " + kl) if L == "en" else ("Oficial: " + kl), g.get("official_players"))
        fact("Steam all-time peak" if L == "en" else "Recorde simultâneo no Steam", g.get("steam_peak"))
        fact("Steam, recent average" if L == "en" else "Steam, média recente", g.get("steam_avg_recent"))
        fact("Copies sold" if L == "en" else "Cópias vendidas", g.get("sales"))
        model = {"f2p": "free-to-play" if L == "en" else "gratuito", "paid": "paid" if L == "en" else "pago"}.get(g.get("model"), "")
        persp = {"first": t["first_person"], "third": t["third_person"], "both": t["first_person"] + " / " + t["third_person"]}.get(g.get("perspective"), "")
        meta = " · ".join(x for x in [str(g.get("year") or ""), g.get("publisher") or g.get("developer") or "", model, persp] if x)
        note = g.get("note_pt" if L == "pt" else "note", "")
        cards.append(f'<article class="gcard"><h3>{esc(g["name"])}</h3><p class="muted">{esc(meta)}</p>'
                     f'<dl>{"".join(facts)}</dl>{"<p class=note>" + esc(note) + "</p>" if note else ""}</article>')
    if L == "en":
        h1 = "The most played shooters in the world"
        lead = ("There is no single public player count for every game, so each card shows what can be checked: the publisher's own "
                "figures and, for games on Steam, the all-time and recent concurrent players. Console and mobile players are not on Steam.")
    else:
        h1 = "Os shooters mais jogados do mundo"
        lead = ("Não existe uma contagem pública única de jogadores para todos os jogos, então cada ficha mostra o que dá para conferir: "
                "os números da própria publicadora e, nos jogos do Steam, o recorde e a média de jogadores simultâneos. Quem joga no console ou no celular não aparece no Steam.")
    body = intro(kick("games", L), h1, lead) + f'<div class="wrap"><div class="gcards">{"".join(cards)}</div></div>'
    return page(L, "games", f'{h1} · {NAME}', "", body, pre)


def page_about(M, L, pre):
    t = T[L]
    if L == "en":
        h1 = "About and sources"
        body = f'''
<h2>What counts</h2>
<ul>
<li><strong>Titles.</strong> Counter-Strike: the Valve Majors, from DreamHack Winter 2013 on. Valorant: Champions and Masters, the two international events of the VCT. Rainbow Six: the Six Invitational and the Majors. Call of Duty: the world championship, called Champs (Call of Duty Championship up to 2019, the Call of Duty League playoffs since 2020). Overwatch: the Overwatch League title (2018–2023), the Overwatch Champions Series World Finals (since 2024) and the Overwatch World Cup, played by national teams.</li>
<li><strong>Only the biggest championship.</strong> A switch on the Titles and MVPs pages keeps only the top event of each game: the Valorant Champions, the Six Invitational (the Rainbow Six world championship, run by Ubisoft) and the league title in Overwatch (Overwatch League, then OWCS World Finals), leaving out the World Cup of national teams. On the MVPs page of Counter-Strike it keeps only the Majors. Counter-Strike titles and Call of Duty already count only one championship each, the Major and Champs, so they have no switch.</li>
<li><strong>Teams.</strong> Every S-Tier event in Liquipedia's list for each game, counted once for the winning team as Liquipedia links it, so a renamed team keeps its titles under the organisation's page. Events of other games in the same lists are left out (Counter-Strike: Source and Condition Zero; Call of Duty: Warzone, Mobile and Online), and so are the Call of Duty Challengers circuit and regular-season standings. Counter-Strike counts from the first S-Tier events of 1.6, so world championships before the Majors, like ESWC, WCG and CPL, are in. Across games, a team counts for the organisation whose brand it carries: renamed teams (Team EnVyUs and ENVY; Outsiders, the name Virtus.pro used in 2022), and franchise teams named after the brand (Atlanta FaZe and FaZe Vegas for FaZe Clan, OpTic Texas for OpTic Gaming, Los Angeles Thieves for 100 Thieves). Franchises with a city name of their own, like Dallas Fuel or Toronto Ultra, stay apart even when the owner also runs other teams.</li>
<li><strong>Who gets the title.</strong> The players on the winning roster. Coaches, analysts and substitutes marked as not having played are left out.</li>
<li><strong>MVPs.</strong> Counter-Strike uses HLTV's MVP award at every event that Liquipedia ranks as S-Tier, its highest level; Majors are marked in gold. For the other games, the official MVP award of each event in the Titles page; not every event gave one. Rainbow Six events name an MVP for every day and stage; only the whole-event MVP counts, and where there was none (events up to the 2021 Six Invitational, and the 2025 Major), SiegeGG's MVP of the event. In Overwatch the award often carried a sponsor's name (T-Mobile MVP); it is the official one. For the 2016 Overwatch World Cup only Wikipedia records an MVP.</li>
<li><strong>Best of the year.</strong> Counter-Strike: HLTV's Top 20 players (since 2010) and HLTV's world team ranking as it stood at the end of each year. Valorant: bo3.gg's year-end Top 20 (2024 and 2025), Sheep Esports' 2026 panel vote and Riot's VCT Players of the Year, one per league. Rainbow Six: SiegeGG's players of the year (Years 4–7 and 10) and SixStats' Top 20 of 2025. {{COD_EN}}Overwatch: the Overwatch League's season MVP (2018–2023). Only HLTV's lists carry the weight of a reference; each tab says what its lists are.</li>
<li><strong>Players.</strong> Each name links to the player's page on Liquipedia; the small W links to Wikipedia, only when Wikipedia has a page about that player (found through Wikidata or a search that matches both the nickname and the real name). Positions come from the player's Liquipedia profile and list every position the player has had. In Valorant, where Liquipedia rarely gives one, the position is the agent class that makes up at least a quarter of the player's maps on VLR.gg, all time. In Call of Duty, where Liquipedia gives none, only the players in BreakingPoint's 2026 Top 20 have one, as BreakingPoint describes them.</li>
<li><strong>Most watched.</strong> Peak viewers measured by Esports Charts, without Chinese platforms. Each row links to the page where the figure was read.</li>
<li><strong>Most played.</strong> Only figures that can be checked: the publisher's own announcements and Steam's public counters, each with date and link.</li>
</ul>
<h2>Sources</h2>
<ul>
<li><a href="https://liquipedia.net" target="_blank" rel="noopener">Liquipedia</a>: results, rosters, MVP awards, Major statistics and the HLTV award lists, under CC BY-SA 3.0.</li>
<li><a href="https://www.hltv.org" target="_blank" rel="noopener">HLTV</a>: Top 20 players of the year and MVP awards (Counter-Strike).</li>
<li><a href="https://www.vlr.gg" target="_blank" rel="noopener">VLR.gg</a>: Valorant results, for checking, and the agents each player has played.</li>
<li><a href="https://bo3.gg" target="_blank" rel="noopener">bo3.gg</a>, <a href="https://www.sheepesports.com" target="_blank" rel="noopener">Sheep Esports</a>, <a href="https://siege.gg" target="_blank" rel="noopener">SiegeGG</a> and SixStats: year-end player rankings. {{COD_SRC_EN}}</li>
<li><a href="https://www.wikidata.org" target="_blank" rel="noopener">Wikidata</a> and <a href="https://www.wikipedia.org" target="_blank" rel="noopener">Wikipedia</a>: links to players' Wikipedia pages.</li>
<li><a href="https://escharts.com" target="_blank" rel="noopener">Esports Charts</a>: audience figures.</li>
<li><a href="https://steamcharts.com" target="_blank" rel="noopener">Steam Charts</a> and <a href="https://steamdb.info" target="_blank" rel="noopener">SteamDB</a>: Steam player counts.</li>
</ul>
<h2>Updates</h2>
<p>The site is rebuilt after each big event. The date of the last update is at the foot of every page.</p>'''
    else:
        h1 = "Sobre e fontes"
        body = f'''
<h2>O que conta</h2>
<ul>
<li><strong>Títulos.</strong> Counter-Strike: os Majors da Valve, a partir da DreamHack Winter 2013. Valorant: o Champions e os Masters, os dois eventos internacionais do VCT. Rainbow Six: o Six Invitational e os Majors. Call of Duty: o mundial, chamado Champs (Call of Duty Championship até 2019, playoffs da Call of Duty League desde 2020). Overwatch: o título da Overwatch League (2018–2023), as World Finals da Overwatch Champions Series (desde 2024) e a Copa do Mundo de Overwatch, disputada por seleções.</li>
<li><strong>Só o maior campeonato.</strong> Um seletor nas páginas de Títulos e MVPs deixa só o principal evento de cada jogo: o Valorant Champions, o Six Invitational (o mundial de Rainbow Six, organizado pela Ubisoft) e o título da liga no Overwatch (Overwatch League, depois OWCS World Finals), sem a Copa do Mundo de seleções. Na página de MVPs do Counter-Strike ele deixa só os Majors. Os títulos de Counter-Strike e de Call of Duty já contam um campeonato só cada, o Major e o Champs, então não têm seletor.</li>
<li><strong>Times.</strong> Todo evento Tier S da lista da Liquipedia de cada jogo, contado uma vez para o time campeão do jeito que a Liquipedia o liga, então um time que mudou de nome mantém os títulos na página da organização. Ficam de fora eventos de outros jogos que aparecem nas mesmas listas (Counter-Strike: Source e Condition Zero; Call of Duty: Warzone, Mobile e Online), o circuito Challengers do Call of Duty e as classificações de temporada regular. O Counter-Strike conta desde os primeiros eventos Tier S do 1.6, então os mundiais anteriores aos Majors, como ESWC, WCG e CPL, entram. Somando os jogos, um time conta para a organização cuja marca ele leva: times que mudaram de nome (Team EnVyUs e ENVY; Outsiders, o nome que a Virtus.pro usou em 2022) e times de franquia com o nome da marca (Atlanta FaZe e FaZe Vegas para a FaZe Clan, OpTic Texas para a OpTic Gaming, Los Angeles Thieves para a 100 Thieves). Franquias com nome próprio de cidade, como Dallas Fuel ou Toronto Ultra, ficam à parte mesmo quando o dono também tem outros times.</li>
<li><strong>Quem leva o título.</strong> Os jogadores do elenco campeão. Técnicos, analistas e reservas marcados como quem não jogou ficam de fora.</li>
<li><strong>MVPs.</strong> No Counter-Strike vale o prêmio de MVP da HLTV em todo evento que a Liquipedia classifica como Tier S, o nível mais alto; os Majors aparecem em dourado. Nos outros jogos, o prêmio oficial de MVP de cada evento da página de Títulos; nem todo evento deu um. Os eventos de Rainbow Six elegem um MVP por dia e por fase; só conta o MVP do evento inteiro e, onde não houve (eventos até o Six Invitational 2021 e o Major de 2025), o MVP do evento eleito pela SiegeGG. No Overwatch, o prêmio levou muitas vezes o nome do patrocinador (T-Mobile MVP); é o oficial. Na Copa do Mundo de Overwatch de 2016, só a Wikipedia registra um MVP.</li>
<li><strong>Melhores do ano.</strong> Counter-Strike: o Top 20 de jogadores da HLTV (desde 2010) e o ranking mundial de times da HLTV como estava no fim de cada ano. Valorant: o Top 20 de fim de ano do bo3.gg (2024 e 2025), o voto do painel da Sheep Esports em 2026 e os jogadores do ano da VCT, da Riot, um por liga. Rainbow Six: os melhores do ano da SiegeGG (Anos 4 a 7 e 10) e o Top 20 de 2025 da SixStats. {{COD_PT}}Overwatch: o MVP da temporada da Overwatch League (2018–2023). Só as listas da HLTV têm peso de referência; cada aba diz o que são as suas listas.</li>
<li><strong>Jogadores.</strong> Cada nome leva à página do jogador na Liquipedia; o W pequeno leva à Wikipedia, só quando a Wikipedia tem uma página sobre aquele jogador (achada pela Wikidata ou por uma busca que bate o apelido e o nome real). As posições vêm do perfil do jogador na Liquipedia e mostram todas as que ele já teve. No Valorant, onde a Liquipedia quase nunca informa, a posição é a classe de agente que soma pelo menos um quarto dos mapas do jogador na VLR.gg, em toda a carreira. No Call of Duty, onde a Liquipedia não informa, só os jogadores do Top 20 de 2026 da BreakingPoint têm posição, como a BreakingPoint os descreve.</li>
<li><strong>Mais assistidos.</strong> Pico de audiência medido pela Esports Charts, sem as plataformas chinesas. Cada linha leva à página onde o número foi lido.</li>
<li><strong>Mais jogados.</strong> Só números que dá para conferir: anúncios da própria publicadora e os contadores públicos do Steam, cada um com data e link.</li>
</ul>
<h2>Fontes</h2>
<ul>
<li><a href="https://liquipedia.net" target="_blank" rel="noopener">Liquipedia</a>: resultados, elencos, prêmios de MVP, estatísticas dos Majors e as listas de prêmios da HLTV, sob licença CC BY-SA 3.0.</li>
<li><a href="https://www.hltv.org" target="_blank" rel="noopener">HLTV</a>: Top 20 jogadores do ano e prêmios de MVP (Counter-Strike).</li>
<li><a href="https://www.vlr.gg" target="_blank" rel="noopener">VLR.gg</a>: resultados do Valorant, para conferência, e os agentes que cada jogador já usou.</li>
<li><a href="https://bo3.gg" target="_blank" rel="noopener">bo3.gg</a>, <a href="https://www.sheepesports.com" target="_blank" rel="noopener">Sheep Esports</a>, <a href="https://siege.gg" target="_blank" rel="noopener">SiegeGG</a> e SixStats: rankings de jogadores do ano. {{COD_SRC_PT}}</li>
<li><a href="https://www.wikidata.org" target="_blank" rel="noopener">Wikidata</a> e <a href="https://www.wikipedia.org" target="_blank" rel="noopener">Wikipedia</a>: links para as páginas dos jogadores na Wikipedia.</li>
<li><a href="https://escharts.com" target="_blank" rel="noopener">Esports Charts</a>: números de audiência.</li>
<li><a href="https://steamcharts.com" target="_blank" rel="noopener">Steam Charts</a> e <a href="https://steamdb.info" target="_blank" rel="noopener">SteamDB</a>: jogadores no Steam.</li>
</ul>
<h2>Atualização</h2>
<p>O site é refeito depois de cada grande evento. A data da última atualização fica no pé de todas as páginas.</p>'''
    cr = load("cod_rankings.json", {})
    body = (body.replace("{COD_EN}", cr.get("_about_en", "")).replace("{COD_PT}", cr.get("_about_pt", ""))
            .replace("{COD_SRC_EN}", cr.get("_src_en", "")).replace("{COD_SRC_PT}", cr.get("_src_pt", "")))
    html_ = intro(t["nav"]["about"], h1, "") .replace('<p class="lead"></p>', "") + f'<div class="wrap prose">{body}</div>'
    return page(L, "about", f'{h1} · {NAME}', "", html_, pre)


def page_home(M, L, pre):
    t = T[L]
    tt, mm, yy = M["titles"], M["mvps"], M["year"]
    n_events = sum(len(c["events"]) for g in tt.values() for c in g["comps"])
    n_mvps = sum(len(m["list"]) for m in mm.values())
    n_champs = sum(len(g["leaders"]) for g in tt.values())
    stats = [(n_events, "world title events" if L == "en" else "eventos de título mundial"),
             (n_champs, "world champions" if L == "en" else "campeões mundiais"),
             (n_mvps, "MVP awards" if L == "en" else "prêmios de MVP"),
             (sum(d["events"] for d in (M.get("teams") or {}).values()), "S-Tier titles counted for teams" if L == "en" else "títulos Tier S contados para times")]
    stat_html = "".join(f'<div class="stat"><b>{fmt_int(n, L)}</b><span>{s}</span></div>' for n, s in stats)

    def top_list(rows, val, extra=lambda p: "", k=5):
        lis = []
        for r, p in dense_ranks(rows[:k], val):
            lis.append(f'<li><span class="pos{" r" + str(r) if r <= 3 else ""}">{r}</span>{p["flag"]}<span class="nm">{p.get("nm") or esc(p["player"])}</span>'
                       f'<span class="val">{val(p)}</span>{extra(p)}</li>')
        return "<ol class=mini>" + "".join(lis) + "</ol>"

    def fl(g, p):
        return dict(p, flag=flag(M["flags"][(g, pkey(p["player"]))], L), nm=pname(g, p["player"], L))

    blocks = []
    for g in GAMES:
        gid = g["id"]
        lt = [fl(gid, p) for p in tt[gid]["leaders"][:5]]
        lm = [fl(gid, p) for p in mm[gid]["leaders"][:5]]
        comps = " + ".join(COMP_SHORT[c["id"]] for c in tt[gid]["comps"])
        col1 = f'<div><h4>{t["titles"]} <span class="muted">({esc(comps)})</span></h4>{top_list(lt, lambda p: p["n"])}</div>'
        col2 = f'<div><h4>{t["mvp_awards"]}</h4>{top_list(lm, lambda p: p["n"]) if lm else "<p class=muted>–</p>"}</div>'
        tm = sorted([x for x in (M.get("teams") or {}).get(gid, {}).get("teams", []) if x["top"]],
                    key=lambda x: (-x["top"], -x["n"], x["team"].lower()))[:5]
        top_name = TEAM_TOP_COL[gid] if gid != "ow" else "OWL/OWCS"
        col_t = ""
        if tm:
            lis = "".join(f'<li><span class="pos{" r" + str(r) if r <= 3 else ""}">{r}</span><span class="nm">{tname(x, L)}</span><span class="val">{x["top"]}</span></li>'
                          for r, x in dense_ranks(tm, lambda x: x["top"]))
            col_t = f'<div><h4>{"Teams" if L == "en" else "Times"} <span class="muted">({esc(top_name)})</span></h4><ol class="mini">{lis}</ol></div>'
        col3 = ""
        if gid == "cs":
            ly = [fl("cs", p) for p in yy["cs"]["leaders_by_n"][:5]]
            col3 = f'<div><h4>{"Times in HLTV Top 20" if L == "en" else "Vezes no Top 20 da HLTV"}</h4>{top_list(ly, lambda p: p["n"])}</div>'
        blocks.append(f'<article class="hof" style="--gc:{g["color"]}"><header><h3><span class="dot"></span>{g["name"]}</h3>'
                      f'<a href="{href("titles", L, pre)}#{gid}">{t["see_all"]} →</a></header><div class="hof-cols">{col1}{col_t}{col2}{col3}</div></article>')

    V = sorted([e for e in (M["views"] or {}).get("events", []) if e.get("persp") == "first"],
               key=lambda e: -e["peak_viewers"])[:5]
    vw = "".join(f'<li><span class="pos{" r" + str(i) if i <= 3 else ""}">{i}</span><span class="nm">{esc(e["event"])} <span class="muted">· {esc(e["game"])}</span></span><span class="val">{fmt_int(e["peak_viewers"], L)}</span></li>'
                 for i, e in enumerate(V, 1))
    watched = (f'<article class="hof wide-card"><header><h3>{t["nav"]["watched"]}</h3><a href="{href("watched", L, pre)}">{t["see_all"]} →</a></header>'
               f'<p class="muted">{t["peak"]}</p><ol class="mini">{vw}</ol></article>') if V else ""

    # hero panel: the leader of each game, player and team
    kings = []
    for g in GAMES:
        gid = g["id"]
        lp = tt[gid]["leaders"]
        n1 = [p for p in lp if p["n"] == lp[0]["n"]] if lp else []
        tms = (M.get("teams") or {}).get(gid, {}).get("teams", [])
        bt = max(tms, key=lambda x: (x["top"], x["n"])) if tms else None
        def bare(html_):  # the name without the small Wikipedia W, to keep the panel quiet
            return re.sub(r'<a class="wp".*?</a>', "", html_)
        who = (f'{flag(M["flags"][(gid, pkey(n1[0]["player"]))], L)}{bare(pname(gid, n1[0]["player"], L))}' if n1 else "–")
        more = (f' <span class="muted k-tie">{"and" if L == "en" else "e mais"} {len(n1) - 1}</span>') if len(n1) > 1 else ""
        unit = ("titles" if L == "en" else "títulos")
        team = (f'<div class="k-row"><span class="k-lbl">{"Team" if L == "en" else "Time"}</span><span class="k-who">{re.sub(r'<a class="wp".*?</a>', "", tname(bt, L))}</span>'
                f'<span class="k-n">{bt["top"]} <small>{esc(TEAM_TOP_COL[gid])}</small></span></div>') if bt else ""
        kings.append(f'<li style="--gc:{g["color"]}"><div class="k-game"><span class="dot"></span>{g["name"]}</div>'
                     f'<div class="k-row"><span class="k-lbl">{"Player" if L == "en" else "Jogador"}</span><span class="k-who">{who}{more}</span>'
                     f'<span class="k-n">{lp[0]["n"] if lp else "–"} <small>{unit}</small></span></div>{team}</li>')
    panel = (f'<aside class="kings" aria-label="{"Leaders of each game" if L == "en" else "Os líderes de cada jogo"}">'
             f'<h2>{"Leaders of each game" if L == "en" else "Os líderes de cada jogo"}</h2><ol>{"".join(kings)}</ol>'
             f'<p class="muted">{"World titles for players; biggest championship for teams." if L == "en" else "Títulos mundiais para jogadores; maior campeonato para times."}</p></aside>')

    h1 = 'FPS <span>Hall of Fame</span>'
    body = f'''<section class="hero wrap"><div class="hero-main">
<p class="kicker">{t["tagline"]}</p>
<h1>{h1}</h1>
<p class="lead">{t["home_lead"]}</p>
<div class="stats">{stat_html}</div>
<div class="cta"><a class="btn" href="{href("titles", L, pre)}">{t["nav"]["titles"]}</a><a class="btn ghost" href="{href("teams", L, pre)}">{t["nav"]["teams"]}</a><a class="btn ghost" href="{href("mvps", L, pre)}">{t["nav"]["mvps"]}</a><a class="btn ghost" href="{href("year", L, pre)}">{t["nav"]["year"]}</a></div>
</div>{panel}</section>
<section class="wrap hof-grid">{"".join(blocks)}{watched}</section>'''
    title = f'{NAME}: ' + ("the greatest players and teams in competitive shooters" if L == "en" else "os maiores jogadores e times dos shooters competitivos")
    return page(L, "home", title, "", body, pre)


def page_404():
    """404.html at the root. GitHub Pages serves it at any address, so every path is absolute; English first, Portuguese below."""
    pre = "/"
    h = page("en", "home", f"Page not found · {NAME}", "This page does not exist.", "{BODY}", pre)
    h = re.sub(r'<link rel="(?:canonical|alternate)"[^>]*>\n?|<meta property="og:url"[^>]*>\n|<script type="application/ld\+json">.*?</script>\n', "", h)
    h = re.sub(r'<meta name="robots"[^>]*>', '<meta name="robots" content="noindex">', h)
    h = h.replace(" aria-current=page", "")

    def links(L):
        return "".join(f'<a class="btn ghost" href="{href(p, L, pre)}">{T[L]["nav"][p]}</a>' for p in ("titles", "teams", "mvps", "year"))
    body = (f'<section class="intro wrap"><p class="kicker">404</p><h1>Page not found</h1>'
            f'<p class="lead">This page does not exist or has moved.</p>'
            f'<div class="cta"><a class="btn" href="/">Home</a>{links("en")}</div></section>'
            f'<section class="wrap nf-pt" lang="pt-BR"><h2 class="sec">Página não encontrada</h2>'
            f'<p class="lead">Esta página não existe ou mudou de endereço.</p>'
            f'<div class="cta"><a class="btn" href="/pt/">Início</a>{links("pt")}</div></section>')
    return h.replace("{BODY}", body)


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------
def write(rel, text):
    f = ROOT / rel / "index.html" if (rel == "" or rel.endswith("/")) else ROOT / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")


def fetch_flags():
    d = ROOT / "assets" / "flags"
    d.mkdir(parents=True, exist_ok=True)
    for cc in sorted(USED_FLAGS):
        fn = CT.FLAG_FILE.get(cc, cc)
        f = d / f"{fn}.svg"
        if f.exists():
            continue
        url = f"https://cdn.jsdelivr.net/gh/lipis/flag-icons@7.2.3/flags/4x3/{fn}.svg"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "FPSHallOfFame-build"}), timeout=30) as r:
                f.write_bytes(r.read())
        except Exception as e:  # noqa: BLE001
            print("flag missing:", cc, e)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    M = build_model()
    PLAYERS.update(load("players.json", {}))
    (ROOT / "assets").mkdir(exist_ok=True)
    for f in STATIC.iterdir():
        if f.is_file():
            shutil.copy(f, ROOT / "assets" / f.name)
    for L in LANGS:
        pre_for = lambda pid: "../" * path_of(pid, L).count("/")  # noqa: E731
        write(path_of("home", L), page_home(M, L, pre_for("home")))
        write(path_of("titles", L), page_titles(M, L, pre_for("titles")))
        write(path_of("mvps", L), page_mvps(M, L, pre_for("mvps")))
        write(path_of("year", L), page_year(M, L, pre_for("year")))
        write(path_of("games", L), page_games(M, L, pre_for("games")))
        write(path_of("watched", L), page_watched(M, L, pre_for("watched")))
        write(path_of("teams", L), page_teams(M, L, pre_for("teams")))
        write(path_of("about", L), page_about(M, L, pre_for("about")))
    write("404.html", page_404())
    fetch_flags()
    urls = [SITE + "/" + path_of(p, L) for p in PAGES for L in LANGS]
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "".join(f"<url><loc>{u}</loc><lastmod>{UPDATED.isoformat()}</lastmod></url>\n" for u in urls)
                                      + "</urlset>\n", encoding="utf-8")
    (ROOT / "CNAME").write_text(SITE.split("//")[1] + "\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
    # report
    for g in GAMES:
        tt = M["titles"][g["id"]]
        print(f'{g["name"]:15} events={sum(len(c["events"]) for c in tt["comps"]):3} champions={len(tt["leaders"]):3} '
              f'mvps={len(M["mvps"][g["id"]]["list"]):3} top={[(p["player"], p["n"]) for p in tt["leaders"][:3]]}')
    nof = sorted({f"{k[0]}:{k[1]}" for k, v in M["flags"].items() if not v})
    print("players without country:", len(nof), nof)


if __name__ == "__main__":
    main()
