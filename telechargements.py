"""Écrit downloads.json (dernier installateur et compteur) et met le lien direct dans lab.html."""
import json, os, re, sys, urllib.request

REPO = os.environ.get("GITHUB_REPOSITORY", "Benjamin-Nkoa/Zobou")
NOM = re.compile(r"^zobou[ ._-]?lab.*?(\d+(?:\.\d+)*)\.exe$", re.I)

def releases():
    if len(sys.argv) > 1:                       # essai local : fichier JSON
        return json.load(open(sys.argv[1], encoding="utf-8"))
    tout, page = [], 1
    while True:
        req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases?per_page=100&page={page}")
        if os.environ.get("GITHUB_TOKEN"):
            req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
        with urllib.request.urlopen(req, timeout=30) as r:   # une erreur arrête tout : rien n'est écrasé
            lot = json.load(r)
        tout += lot
        if len(lot) < 100:
            return tout
        page += 1

total, best = 0, None
for rel in releases():
    if rel.get("draft"):
        continue
    for f in rel.get("assets", []):
        m = NOM.match(f["name"])
        if not m:
            continue
        total += f.get("download_count", 0)
        cle = tuple(int(x) for x in m[1].split("."))
        if not rel.get("prerelease") and (best is None or cle > best[0]):
            best = (cle, {"version": m[1], "url": f["browser_download_url"], "size": f["size"]})

if best is None:
    sys.exit("Aucun installateur Zobou Lab trouvé : rien n'est modifié.")

with open("downloads.json", "w", encoding="utf-8", newline="\n") as out:
    json.dump({**best[1], "total": total}, out, indent=2)
    out.write("\n")

with open("lab.html", encoding="utf-8", newline="") as f:
    html = f.read()
html = re.sub(r'(<a class="[^"]*\bjs-dl\b[^"]*" href=")[^"]*(")', lambda m: m[1] + best[1]["url"] + m[2], html)
with open("lab.html", "w", encoding="utf-8", newline="") as f:
    f.write(html)
