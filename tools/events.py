"""The Tier S world-level events counted for each game (besides CS Majors,
which come from Liquipedia's own Major statistics pages).

Each competition is a list of Liquipedia page titles. Only events that have
already finished are counted; the collector skips pages with no winner yet.
"""

COMPETITIONS = {
    "valorant": {
        "wiki": "valorant",
        "comps": {
            "champions": [
                "VALORANT Champions Tour/2021/Champions",
                "VCT/2022/Champions", "VCT/2023/Champions", "VCT/2024/Champions",
                "VCT/2025/Champions", "VCT/2026/Champions",
            ],
            "masters": [
                "VALORANT Champions Tour/2021/Stage 2/Masters",
                "VALORANT Champions Tour/2021/Stage 3/Masters",
                "VCT/2022/Stage 1/Masters", "VCT/2022/Stage 2/Masters",
                "VCT/2023/Masters",
                "VCT/2024/Stage 1/Masters", "VCT/2024/Stage 2/Masters",
                "VCT/2025/Stage 1/Masters", "VCT/2025/Stage 2/Masters",
                "VCT/2026/Stage 1/Masters", "VCT/2026/Stage 2/Masters",
            ],
        },
    },
    "r6": {
        "wiki": "rainbowsix",
        "comps": {
            "invitational": [
                "Six Invitational/2017/PC",
                "Six Invitational/2018", "Six Invitational/2019", "Six Invitational/2020",
                "Six Invitational/2021", "Six Invitational/2022", "Six Invitational/2023",
                "Six Invitational/2024", "Six Invitational/2025", "Six Invitational/2026",
            ],
            "majors": [
                "Six Major/2018", "Six Major/2019",
                # 2020 Stages 1-2 and 2021 Stage 1 were cancelled (COVID-19)
                "Six Major/2021/Stage 2", "Six Major/2021/Stage 3",
                "Six Major/2022/Stage 1", "Six Major/2022/Stage 2", "Six Major/2022/Stage 3",
                "BLAST Major/2023/Stage 1", "BLAST Major/2023/Stage 2",
                "BLAST Major/2024/Stage 1", "BLAST Major/2024/Stage 2",
                "BLAST Major/2025", "BLAST Major/2026/May", "BLAST Major/2026/November",
            ],
        },
    },
    "cod": {
        "wiki": "callofduty",
        "comps": {
            "champs": [
                "Call of Duty Championship/2013", "Call of Duty Championship/2014",
                "Call of Duty Championship/2015",
                "Call of Duty World League/2016/Championship",
                "Call of Duty World League/2017/Championship",
                "Call of Duty World League/2018/Championship",
                "Call of Duty World League/2019/Championship",
                "Call of Duty League/Season 1/Playoffs", "Call of Duty League/Season 2/Playoffs",
                "Call of Duty League/Season 3/Playoffs", "Call of Duty League/Season 4/Playoffs",
                "Call of Duty League/Season 5/Playoffs", "Call of Duty League/Season 6/Playoffs",
                "Call of Duty League/Season 7/Playoffs",
            ],
        },
    },
    "ow": {
        "wiki": "overwatch",
        "comps": {
            "league": [
                "Overwatch League/2018/Playoffs", "Overwatch League/2019/Playoffs",
                "Overwatch League/2020/Playoffs", "Overwatch League/2021/Playoffs",
                "Overwatch League/2022/Playoffs", "Overwatch League/2023/Playoffs",
                "Overwatch Champions Series/2024/World Finals",
                "Overwatch Champions Series/2025/World Finals",
                "Overwatch Champions Series/2026/World Finals",
            ],
            "worldcup": [
                "Overwatch World Cup/2016", "Overwatch World Cup/2017",
                "Overwatch World Cup/2018", "Overwatch World Cup/2019",
                "Overwatch World Cup/2023", "Overwatch World Cup/2026",
            ],
        },
    },
}


def all_pages():
    for game, g in COMPETITIONS.items():
        for comp, titles in g["comps"].items():
            for t in titles:
                yield game, g["wiki"], comp, t
