"""Favicons and the social share image. Run once, or after a logo change."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
BG, GOLD, WHITE, MUTED = (43, 42, 114), (232, 238, 60), (255, 255, 255), (182, 181, 221)

SVG = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="0" fill="#2B2A72"/>
<circle cx="16" cy="16" r="9.5" fill="none" stroke="#FFFFFF" stroke-width="2.2"/>
<path d="M16 3v6M16 23v6M3 16h6M23 16h6" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round"/>
<path d="M16 11.2l1.5 3 3.3.5-2.4 2.3.6 3.3-3-1.6-3 1.6.6-3.3-2.4-2.3 3.3-.5z" fill="#E8EE3C"/></svg>
'''


def mark(size, pad=0.0, bg=True):
    s = size * 4
    im = Image.new("RGBA", (s, s), BG + (255,) if bg else (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c, r, w = s / 2, s * (0.30 - pad / 3), max(2, int(s * 0.07))
    d.ellipse([c - r, c - r, c + r, c + r], outline=WHITE, width=w)
    a, b = s * (0.09 + pad), s * 0.28
    for x0, y0, x1, y1 in [(c, a, c, b), (c, s - b, c, s - a), (a, c, b, c), (s - b, c, s - a, c)]:
        d.line([x0, y0, x1, y1], fill=WHITE, width=w)
    import math
    R, rr, pts = s * 0.15, s * 0.065, []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = R if i % 2 == 0 else rr
        pts.append((c + rad * math.cos(ang), c + rad * math.sin(ang)))
    d.polygon(pts, fill=GOLD)
    return im.resize((size, size), Image.LANCZOS)


def font(sz, bold=True):
    for f in ["C:/Windows/Fonts/bahnschrift.ttf", "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]:
        try:
            ft = ImageFont.truetype(f, sz)
            if "bahnschrift" in f and bold:
                try:
                    ft.set_variation_by_name("Bold")
                except Exception:  # noqa: BLE001
                    pass
            return ft
        except OSError:
            continue
    return ImageFont.load_default()


def og():
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    big = mark(300, bg=False)
    im.paste(big, (820, 165), big)
    d.text((80, 120), "THE GREATEST PLAYERS AND TEAMS IN COMPETITIVE SHOOTERS", font=font(24), fill=GOLD)
    d.text((76, 175), "FPS", font=font(150), fill=WHITE)
    d.text((76, 330), "HALL OF FAME", font=font(108), fill=GOLD)
    d.text((80, 490), "Titles · Teams · MVPs · Best of the year · Most watched", font=font(30, False), fill=MUTED)
    d.text((80, 540), "Counter-Strike · Valorant · Rainbow Six · Call of Duty · Overwatch", font=font(26, False), fill=MUTED)
    im.save(ROOT / "og-image.png", optimize=True)


if __name__ == "__main__":
    (ROOT / "favicon.svg").write_text(SVG, encoding="utf-8")
    mark(32).save(ROOT / "favicon-32.png")
    mark(180).save(ROOT / "apple-touch-icon.png")
    mark(512).save(ROOT / "icon-512.png")
    mark(48).save(ROOT / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    og()
    print("icons done")
