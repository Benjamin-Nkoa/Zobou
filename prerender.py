#!/usr/bin/env python3
"""Ecrit dans index.html les valeurs de config.json (version française), pour les robots
qui n'exécutent pas JavaScript. A relancer après chaque modification de config.json."""
import html, json, math, re
from pathlib import Path

root = Path(__file__).parent
cfg = json.loads((root / "config.json").read_text(encoding="utf-8"))
page = (root / "index.html").read_text(encoding="utf-8")
P, C, V = cfg["prix"], cfg["contact"], cfg.get("videos", {})

every, n = P["ventes_par_palier"], max(0, int(cfg["licences_vendues"]))
tier = n // every
price = min(P["final"], P["depart"] + P["increment"] * tier)
has_next, rest = price < P["final"], every - n % every
money = lambda v: f"{v} $"
values = {
    "{p}": money(price),
    "{launch}": " (prix de lancement)" if tier == 0 else "",
    "{restText}": "Prix final." if not has_next else
        "Dernière licence à ce prix." if rest == 1 else f"Plus que {rest} licences à ce prix.",
    "{sold}": str(n), "{stepM}": "+" + money(P["increment"]), "{every}": str(every),
    "{email}": C["email"], "{wa}": C["whatsapp"], "{waDisplay}": C["whatsapp_affichage"],
    "{nextText}": "Prochain prix : " + money(min(P["final"], price + P["increment"])) if has_next else "",
}

def fill(m):
    text = html.unescape(m["fr"])
    for k, v in values.items():
        text = text.replace(k, v)
    return m["open"] + text + m["close"]

page, count = re.subn(
    r'(?P<open><(?P<tag>[a-z][a-z0-9]*)\b[^<>]*?\sdata-fr="(?P<fr>[^"]*)"[^<>]*>).*?(?P<close></(?P=tag)>)',
    fill, page, flags=re.S)

def inner(pattern, content):
    global page
    page, k = re.subn(pattern, lambda m: m[1] + content + m[2], page, flags=re.S)
    assert k, "Introuvable : " + pattern

inner(r'(<span class="js-price-big">).*?(</span>)', money(price))
inner(r'(<[^<>]*id="tier-label"[^<>]*>).*?(</p>)', "Prix de lancement" if tier == 0 else "Prix actuel")

rows = ""
for i in range(3):
    pr = money(min(P["final"], P["depart"] + P["increment"] * i))
    cell = f"<strong>{pr}</strong> (prix de lancement)" if i == 0 else pr
    rows += f"<tr><td>{i*every+1} à {(i+1)*every}</td><td>{cell}</td></tr>"
last = math.ceil((P["final"] - P["depart"]) / P["increment"])
rows += f"<tr><td>…</td><td>+{money(P['increment'])} après chaque tranche de {every} ventes</td></tr>"
rows += f"<tr><td>à partir de la {last*every+1}ᵉ</td><td><strong>{money(P['final'])}</strong> (prix final)</td></tr>"
inner(r'(<tbody id="price-rows">).*?(</tbody>)', rows)

# Vrais liens vers les vidéos au lieu de #demo
def link(m):
    tag = m[0]
    url = V.get("courte") if m[1] == "yt-short" else V.get("longue") if m[1] != "short" else ""
    return re.sub(r'href="[^"]*"', f'href="{url}"', tag) if url else tag
page = re.sub(r'<a\b[^<>]*data-video="([^"]*)"[^<>]*>', link, page)

(root / "index.html").write_text(page, encoding="utf-8")
# Page anglaise : générée dans en/index.html à partir de la page française
B = "https://zobou-mcko.kennhosting.app/"
money_en = lambda v: f"${v}"
values_en = dict(values)
values_en.update({
    "{p}": money_en(price), "{launch}": " (launch price)" if tier == 0 else "",
    "{restText}": "Final price." if not has_next else
        "Last license at this price." if rest == 1 else f"Only {rest} licenses left at this price.",
    "{stepM}": "+" + money_en(P["increment"]),
    "{nextText}": "Next price: " + money_en(min(P["final"], price + P["increment"])) if has_next else "",
})

def fill_en(m):
    attr = re.search(r'\sdata-en="([^"]*)"', m["open"])
    if not attr:
        return m[0]
    text = html.unescape(attr[1])
    for k, v in values_en.items():
        text = text.replace(k, v)
    return m["open"] + text + m["close"]

page = re.sub(r'(?P<open><(?P<tag>[a-z][a-z0-9]*)\b[^<>]*?\sdata-fr="[^"]*"[^<>]*>).*?(?P<close></(?P=tag)>)',
              fill_en, page, flags=re.S)
inner(r'(<span class="js-price-big">).*?(</span>)', money_en(price))
inner(r'(<[^<>]*id="tier-label"[^<>]*>).*?(</p>)', "Launch price" if tier == 0 else "Current price")
rows = ""
for i in range(3):
    pr = money_en(min(P["final"], P["depart"] + P["increment"] * i))
    cell = f"<strong>{pr}</strong> (launch price)" if i == 0 else pr
    rows += f"<tr><td>{i*every+1} to {(i+1)*every}</td><td>{cell}</td></tr>"
nth = last * every + 1
suffix = "th" if 11 <= nth % 100 <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(nth % 10, "th")
rows += f"<tr><td>…</td><td>+{money_en(P['increment'])} after every {every} sales</td></tr>"
rows += f"<tr><td>from the {nth}{suffix}</td><td><strong>{money_en(P['final'])}</strong> (final price)</td></tr>"
inner(r'(<tbody id="price-rows">).*?(</tbody>)', rows)

def alt_en(m):
    tag = m[0]
    v = re.search(r'\sdata-en-alt="([^"]*)"', tag)
    return re.sub(r'\salt="[^"]*"', lambda _: f' alt="{v[1]}"', tag) if v else tag
page = re.sub(r'<img\b[^<>]*>', alt_en, page)

title = "Zobou: trading journal for Windows"
desc = "Zobou is a trading journal for Windows. It applies your risk rules for you and works offline."
page = page.replace('<html lang="fr" data-page-lang="fr">', '<html lang="en" data-page-lang="en">')
page = re.sub(r'<title>.*?</title>', f'<title>{title}</title>', page)
page = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m[1] + desc, page)
page = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m[1] + title, page)
page = re.sub(r'(<meta property="og:description" content=")[^"]*', lambda m: m[1] + desc, page)
page = page.replace(f'<link rel="canonical" href="{B}">', f'<link rel="canonical" href="{B}en/">')
page = page.replace(f'<meta property="og:url" content="{B}">', f'<meta property="og:url" content="{B}en/">')
# chemins relatifs depuis le dossier en/
page = re.sub(r'\b(src|href)="(assets/|screenshots/|challenge\.html|commander\.html|lab\.html)', r'\1="../\2', page)
page = page.replace('href="../commander.html"', 'href="../commander.html?lang=en"')
page = page.replace('href="../lab.html"', 'href="../lab.html?lang=en"')
# boutons de langue
def button(m):
    tag = re.sub(r'\shref="[^"]*"', ' href="../"' if 'data-set-lang="fr"' in m[0] else ' href="./"', m[0])
    tag = tag.replace(" active", "")
    return tag.replace('class="lang-btn', 'class="lang-btn active') if 'data-set-lang="en"' in tag else tag
page = re.sub(r'<a\b[^<>]*data-set-lang="[^"]*"[^<>]*>', button, page)
(root / "en").mkdir(exist_ok=True)
(root / "en" / "index.html").write_text(page, encoding="utf-8")
print(count, "éléments mis à jour")
