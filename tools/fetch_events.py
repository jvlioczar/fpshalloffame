"""Download wikitext (batched) and rendered HTML (one every 30 s) of every
event in events.py into tools/cache/. Safe to re-run: cached pages are skipped."""
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from events import all_pages  # noqa: E402
from fetch import html, pages  # noqa: E402

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    by_wiki = defaultdict(list)
    todo = list(all_pages())
    for _, wiki, _, t in todo:
        by_wiki[wiki].append(t)
    for wiki, ts in by_wiki.items():
        r = pages(wiki, ts)
        print(wiki, "wikitext:", sum(1 for x in r.values() if x), "/", len(ts), flush=True)
    for i, (_, wiki, _, t) in enumerate(todo, 1):
        h = html(wiki, t)
        print(f"[{i}/{len(todo)}] {wiki} {t} html={len(h)}", flush=True)
