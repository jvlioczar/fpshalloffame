# FPS Hall of Fame: how the site is made

Generated site. Edit the data or the tools, never the HTML. English at the root, Portuguese in `/pt/`.
The site name lives only in `NAME` in `build.py` (and the wordmark/logo text in `wordmark()` and `icons.py`).

## Rebuild after a big event

```
python tools/fetch.py --refresh counterstrike "Majors/Player Statistics"   # when a CS Major ends
python tools/fetch.py --refresh counterstrike "Majors/Player Database"
python tools/fetch.py --refresh counterstrike "HLTV/MVP Awards"
python tools/fetch.py --refresh counterstrike "HLTV/Top 20 Players"         # every January
python tools/collect_cs.py
# other games: add the new event page to tools/events.py, then
python tools/fetch_events.py      # one rendered page every 30 s (Liquipedia's limit)
python tools/collect_events.py    # prints every event with roster and MVP: check it
python tools/collect_hltv_teams.py   # HLTV team ranking; add the new year-end list to data/hltv_teams_manual.json
python tools/collect_r6_awards.py    # SiegeGG / SixStats rankings, when a new year is out
# Valorant and CoD yearly lists: add them by hand to data/valorant_rankings.json and data/cod_rankings.json
python tools/collect_teams.py     # S-Tier titles per team; refetch the lists with fetch.py --refresh first
python tools/collect_players.py   # positions, Liquipedia and Wikipedia links of every player shown (slow the first time)
python tools/build.py             # bump UPDATED and VERSION first
```

To refetch one cached page, delete it from `tools/cache/` (wikitext) or `tools/cache/html/` (rendered) and rerun.

## Files

- `fetch.py` Liquipedia API client with cache. Respects the API terms: User-Agent, gzip, 2 s between queries, 30 s between `action=parse`.
- `collect_cs.py` Counter-Strike: Major titles per player (official count table, events from the player database, plus `PATCH` for Majors the database has not filled in yet), Major MVPs, HLTV MVPs filtered to Liquipedia S-Tier events, HLTV Top 20.
- `events.py` the Tier S world-level events of Valorant, Rainbow Six, Call of Duty and Overwatch.
- `collect_events.py` winner, roster (players only, no coaches or players marked as not playing) and MVP of each event. `data/events_manual.json` overrides a page: `{"Page title": {"winner": "", "roster": [{"player": "", "country": ""}], "mvp": []}}`.
- `data/ow_awards.json` Overwatch League season MVPs.
- `collect_hltv_teams.py` HLTV world team ranking at the end of each year (Liquipedia up to 2022, `data/hltv_teams_manual.json` from news reports since 2023, because hltv.org cannot be read).
- `collect_r6_awards.py` SiegeGG players of the year (Years 4-7 and 10; 8 and 9 were never published) and SixStats 2025.
- `data/valorant_rankings.json` bo3.gg Top 20, Sheep Esports panel and VCT Players of the Year. `data/cod_rankings.json` BreakingPoint Top 20 per game and the CDL season MVP; its `_` keys hold the page and About texts.
- `collect_teams.py` teams with the most S-Tier titles: Liquipedia's rendered "S-Tier Tournaments" lists (`fetch.html`), counted per winning team page; other games in those lists (Source, CZ, Warzone, Mobile, CoD Online), Challengers, Game Changers and regular seasons are skipped; Wikipedia from Wikidata, else the team's own name checked to be about esports. `data/teams_manual.json` can skip an event (`{"cs": {"Page": {"skip": true}}}`) or fix links (`{"links": {"Team page": {"wp_en": ""}}}`).
- `collect_players.py` every player shown -> `data/players.json`: Liquipedia page, positions (infobox `roles=`; Valorant from VLR.gg agent classes), Wikipedia pages (Wikidata P10918, else a search that must match nickname, real name and game), country. `data/players_manual.json` fixes a player (CoD positions come from there). Check `cache/_wikipedia_found.txt` after a run.
- `data/games.json` most played shooters: only checkable numbers (publisher statements, Steam Charts), each with date and link; `note_pt` is the Portuguese note.
- `data/viewership.json` most watched championships: Esports Charts peak viewers, each with the page the figure was read on.
- `countries.py` country codes and names; flags are flag-icons SVGs (MIT), downloaded once into `assets/flags/`.
- `icons.py` favicons and `og-image.png`.

## Criteria

See the About page (`page_about` in `build.py`), the single place where the rules are written.

Preview: launch config `fpshalloffame`, port 8894.
