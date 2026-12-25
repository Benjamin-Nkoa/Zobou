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
print(count, "éléments mis à jour")
