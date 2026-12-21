"""Small helpers for Liquipedia wikitext."""
import re


def norm_title(t):
    t = t.strip().replace("_", " ")
    t = re.sub(r"\s+", " ", t)
    return t[:1].upper() + t[1:]


def clean_link(inner):
    """'Page|Label' or 'Page' -> (normalised page, label)."""
    parts = inner.split("|", 1)
    page = norm_title(parts[0])
    label = parts[1].strip() if len(parts) > 1 else page
    label = re.sub(r"<[^>]+>|'''|''", "", label).replace("&#8209;", "-").strip()
    return page, label


def player_tpl(s):
    """Read {{player|Name|flag=xx}} or {{player|flag=xx|Name}} (and link=)."""
    m = re.search(r"\{\{[Pp]layer\|([^}]*)\}\}", s)
    if not m:
        return None
    name, flag, link = None, "", None
    for part in m.group(1).split("|"):
        part = part.strip()
        if part.startswith("flag="):
            flag = part[5:]
        elif part.startswith("link="):
            link = part[5:]
        elif "=" not in part and name is None:
            name = part
    return {"name": name, "flag": flag, "link": link or name}
