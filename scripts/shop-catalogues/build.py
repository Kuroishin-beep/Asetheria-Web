"""Build the Asetheria shop catalogues: HTML (-> PDF via Playwright), codex JSON, Foundry JSON.

usage: python build.py <out-dir>
  <out-dir>/html/player/<slug>.html, <out-dir>/html/dm/<slug>.html
  <out-dir>/codex-shops.json      (asetheria-codex import file)
  <out-dir>/foundry-shops.json    (read by the Foundry macro)
"""
import html, json, os, re, sys
from content import CATALOGUES, TIERS, EMPIRES, LOCALES, FOUND, TABLES, TEMPLE_CASTERS, CREDIT

OUT = sys.argv[1]
BASE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "base.json"), encoding="utf-8"))
os.makedirs(os.path.join(OUT, "html", "player"), exist_ok=True)
os.makedirs(os.path.join(OUT, "html", "dm"), exist_ok=True)

E = html.escape
PDF_PLAYER = "/books/catalogues/{slug}.pdf"
PDF_DM = "/books/dm-catalogues/{slug}.pdf"
FOUNDRY_DIR = "asetheria-shared/catalogues"

GROUP_LABEL = {"Arcane Focus": "Arcane focus", "Druidic Focus": "Druidic focus", "Holy Symbol": "Holy symbol",
               "Potions": "Potion", "Spell Scrolls": "Spell scroll", "Gaming Set": None, "Musical Instrument": None,
               "Artisan's Tools": None, "Ammunition": None}
GROUP_MEMBERS = {
    "Arcane Focus": {"Crystal", "Orb", "Rod", "Staff", "Wand"},
    "Druidic Focus": {"Sprig of Mistletoe", "Totem", "Wooden Staff", "Yew Wand"},
    "Holy Symbol": {"Amulet", "Emblem", "Reliquary"},
    "Potions": {"Common", "Uncommon", "Rare"},
    "Spell Scrolls": {"Common (Cantrip)", "Common (Level 1)", "Uncommon (Level 2)", "Uncommon (Level 3)", "Rare (Level 4)", "Rare (Level 5)"},
}


def item_name(r):
    sub = r.get("sub")
    if sub in GROUP_MEMBERS and r["name"] in GROUP_MEMBERS[sub]:
        return f"{GROUP_LABEL[sub]}: {r['name'].lower() if sub != 'Spell Scrolls' else r['name']}"
    return r["name"]


def mark(v):
    return {"X": "●", "O": "◆"}.get(v, "")


def gp(n):
    return f"{n:,} gp" if n else "—"


def svc_price(cost, note):
    if note.startswith("sp"):
        return f"{cost} sp", note[2:].lstrip(" ,;")
    if cost == 0:
        return "see note", note
    return f"{cost:,} gp", note


# ------------------------------------------------------------------------------------ HTML
CSS = """
@page { size: A4; margin: 16mm 14mm 18mm; }
:root { --ink:#2a1c10; --muted:#6b5640; --rule:#b9a27e; --accent:#7a2c18; --paper:#f6eedc; --band:#efe2c4; }
* { box-sizing: border-box; }
body { margin:0; color:var(--ink); background:#fff; font:10.2pt/1.42 "Cormorant Garamond", Georgia, serif; }
h1 { font:600 26pt/1.05 "Cinzel", serif; letter-spacing:.04em; margin:0 0 4pt; color:var(--accent); }
h2 { font:600 13.5pt/1.2 "Cinzel", serif; letter-spacing:.05em; color:var(--accent); margin:16pt 0 5pt; padding-bottom:3pt; border-bottom:1.2pt solid var(--rule); break-after:avoid; }
h3 { font:600 11pt/1.25 "Cinzel", serif; margin:10pt 0 3pt; break-after:avoid; }
p { margin:0 0 5pt; }
.kicker { font:600 8pt "Cinzel", serif; letter-spacing:.22em; text-transform:uppercase; color:var(--muted); }
.names { color:var(--muted); font-style:italic; margin-bottom:8pt; }
.intro { font-size:11pt; }
table { width:100%; border-collapse:collapse; margin:3pt 0 8pt; font-size:9.2pt; break-inside:auto; }
th { font:600 7.6pt "Cinzel", serif; letter-spacing:.06em; text-align:left; color:var(--muted); border-bottom:1pt solid var(--rule); padding:3pt 4pt; }
td { padding:2.6pt 4pt; border-bottom:.4pt solid #dccbaa; vertical-align:top; }
tr { break-inside:avoid; }
td.c, th.c { text-align:center; }
td.n, th.n { text-align:right; white-space:nowrap; }
tr.sec td { font:600 8.4pt "Cinzel", serif; letter-spacing:.08em; color:var(--accent); background:var(--band); border-bottom:none; padding-top:4pt; }
.card { border:.8pt solid var(--rule); background:#fbf5e7; padding:7pt 9pt; margin:6pt 0 8pt; break-inside:avoid; }
.card h3 { margin-top:0; }
.tag { display:inline-block; font:600 7pt "Cinzel", serif; letter-spacing:.12em; text-transform:uppercase; border:.6pt solid var(--accent); color:var(--accent); padding:1pt 4pt; margin-left:4pt; vertical-align:2pt; }
.meta { color:var(--muted); font-style:italic; }
.legend { font-size:8.6pt; color:var(--muted); }
.rumour { font-style:italic; }
.empire { break-inside:avoid; }
.credit { margin-top:14pt; padding-top:5pt; border-top:.6pt solid var(--rule); font-size:8pt; color:var(--muted); }
.dm { border-left:2.4pt solid var(--accent); padding-left:6pt; }
.cols3 { display:grid; grid-template-columns:repeat(3,1fr); gap:8pt; }
"""

FONTS = ('<link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@500;600&family=Cormorant+Garamond:ital,wght@0,400;0,600;1,400&display=swap" rel="stylesheet">')


def stock_table(rows):
    out = ['<table><thead><tr><th>Item</th><th class="n">Normal</th><th class="n">Cheap</th><th class="n">Expensive</th>'
           '<th class="c">Ltd</th><th class="c">Rural</th><th class="c">Urban</th><th class="c">Prem.</th></tr></thead><tbody>']
    sec = None
    for r in rows:
        if r["section"] != sec:
            sec = r["section"]
            out.append(f'<tr class="sec"><td colspan="8">{E(sec)}</td></tr>')
        out.append(f'<tr><td>{E(item_name(r))}</td><td class="n">{E(r["normal"])}</td><td class="n">{E(r["cheap"])}</td>'
                   f'<td class="n">{E(r["expensive"])}</td><td class="c">{mark(r["limited"])}</td><td class="c">{mark(r["rural"])}</td>'
                   f'<td class="c">{mark(r["urban"])}</td><td class="c">{mark(r["premium"])}</td></tr>')
    out.append("</tbody></table>")
    return "".join(out)


def simple_table(t):
    head = "".join(f"<th>{E(c)}</th>" for c in t["cols"])
    body = "".join("<tr>" + "".join(f"<td>{E(x)}</td>" for x in r) + "</tr>" for r in t["rows"])
    return f'<h3>{E(t["title"])}</h3><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def items_table(items, show_wt=True):
    out = ['<table><thead><tr><th style="width:24%">Item</th><th class="n">Cost</th>' + ('<th class="n">Wt</th>' if show_wt else "") + '<th>Rules</th></tr></thead><tbody>']
    for it in items:
        wt = f'{it["wt"]} lb' if it.get("wt") else "—"
        out.append(f'<tr><td><b>{E(it["name"])}</b></td><td class="n">{gp(it["cost"])}</td>' + (f'<td class="n">{wt}</td>' if show_wt else "") + f'<td>{E(it["text"])}</td></tr>')
    out.append("</tbody></table>")
    return "".join(out)


def page(c, dm):
    caps = c["caps"]
    p = [f'<!doctype html><html><head><meta charset="utf-8"><title>{E(c["title"])}</title>{FONTS}<style>{CSS}</style></head><body>']
    p.append(f'<div class="kicker">Asetheria · Shop Catalogue{" · DM edition" if dm else ""}</div>')
    p.append(f'<h1>{E(c["title"])}</h1>')
    p.append('<p class="names">' + " · ".join(f'{EMPIRES[k]}: <b>{E(v)}</b>' for k, v in c["shop"].items()) + "</p>")
    p.append(f'<p class="intro">{E(c["intro"])}</p>')

    # tiers
    p.append(f'<h2>The four tiers of the {E(c["profession"].lower())}</h2>')
    p.append('<table><thead><tr><th>Tier</th><th>Imperium</th><th>Hellenoria</th><th>Acheaoria</th><th>Where</th><th>How to find one</th><th class="n">Hard sell / cap (daily)</th></tr></thead><tbody>')
    for t in TIERS:
        cap = f'{caps[0]*t["caps"]:,} / {caps[1]*t["caps"]:,} gp' if t["caps"] else "commission only"
        p.append(f'<tr><td><b>{t["n"]}. {E(t["name"])}</b></td><td>{E(t["local"]["invicta"])}</td><td>{E(t["local"]["hellenoria"])}</td>'
                 f'<td>{E(t["local"]["acheaoria"])}</td><td>{E(t["where"])}</td><td>{E(t["find"])}</td><td class="n">{cap}</td></tr>')
    p.append("</tbody></table>")
    p.append('<p class="legend"><b>Hard sell</b>: above this, the merchant haggles hard over anything you sell. <b>Cap</b>: the most the shop will pay out in a day. '
             '● available in that locale · ◆ sold only to clergy and proven devout members of the faith. '
             + " ".join(f"<b>{E(n)}</b>: {E(d)}." for n, d in LOCALES) + "</p>")

    # tier I stock
    p.append('<h2>Tier I · Standard stock</h2>')
    p.append(f'<p>{E(TIERS[0]["sells"])}</p>')
    p.append(stock_table(BASE[c["src"]]))
    for key, label in c.get("themes", []):
        p.append(f"<h3>{E(label)}</h3>" + stock_table(BASE[key]))
    if c["src"] == "temple":
        p.append(simple_table(TEMPLE_CASTERS))
    for t in c.get("tables", []):
        p.append(simple_table(TABLES[t]))

    # tier II
    p.append('<h2>Tier II · Commissions</h2>')
    p.append(f'<p>{E(TIERS[1]["sells"])}</p>')
    p.append('<table><thead><tr><th style="width:20%">Commission</th><th style="width:22%">Price · time</th><th>What you get</th></tr></thead><tbody>')
    for name, price, text in c["commissions"]:
        p.append(f"<tr><td><b>{E(name)}</b></td><td>{E(price)}</td><td>{E(text)}</td></tr>")
    p.append("</tbody></table>")

    # tier III
    p.append('<h2>Tier III · House exclusives</h2>')
    p.append(f'<p>{E(TIERS[2]["sells"])} {E(TIERS[2]["find"])}</p>')
    for h in c["exclusives"]:
        p.append(f'<div class="card"><h3>{E(h["house"])}<span class="tag">{E(FOUND[h["found"]])}</span></h3>'
                 f'<p class="meta">{E(h["of"])} · {E(h["where"])}</p><p>{E(h["note"])}</p>{items_table(h["items"])}</div>')

    # tier IV
    p.append('<h2>Tier IV · Legendary</h2>')
    p.append(f'<p>{E(TIERS[3]["where"])} {E(TIERS[3]["find"])}</p>')
    n = len(c["legendary"])
    if dm:
        for a in c["legendary"]:
            p.append(f'<div class="card dm"><h3>{E(a["name"])}, {E(a["title"])}<span class="tag">{E(FOUND[a["found"]])}</span></h3>'
                     f'<p class="meta">{E(a["home"])}</p><p>{E(a["text"])}</p><p><b>Commission.</b> {E(a["commission"])}</p>'
                     f'<p class="rumour"><b>What the street says.</b> {E(a["rumour"])}</p></div>')
    else:
        p.append(f'<p>There are <b>{n}</b> {E(c["profession"].lower())}s of legend alive on the continent. Nobody sells their work; it is commissioned, and they choose the client. What the street says:</p><ul>')
        for a in c["legendary"]:
            p.append(f'<li class="rumour">{E(a["rumour"])} <span class="meta">({E(FOUND[a["found"]].lower())})</span></li>')
        p.append("</ul>")

    # empire-locked
    p.append('<h2>Empire-locked equipment</h2>')
    p.append("<p>Made and sold only inside its empire, by its own guilds, and often only to its own people. Outside it, only a shady dealer has one, at triple the price, if at all.</p>")
    for k, label in EMPIRES.items():
        p.append(f'<div class="empire"><h3>{E(label)}</h3>{items_table(c["locked"][k])}</div>')

    # services
    p.append('<h2>Services</h2>')
    p.append('<table><thead><tr><th>Service</th><th class="n">Price</th><th>Notes</th></tr></thead><tbody>')
    for name, cost, note in c["services"]:
        price, note2 = svc_price(cost, note)
        p.append(f'<tr><td>{E(name)}</td><td class="n">{E(price)}</td><td>{E(note2)}</td></tr>')
    p.append("</tbody></table>")
    p.append('<p class="legend">Tier II shops add 25% to a service and do it in half the time; Tier III shops do it the same day, for double.</p>')

    p.append(f'<p class="credit">{E(CREDIT)}</p></body></html>')
    return "".join(p)


for c in CATALOGUES:
    for dm in (False, True):
        open(os.path.join(OUT, "html", "dm" if dm else "player", c["slug"] + ".html"), "w", encoding="utf-8").write(page(c, dm))

# ------------------------------------------------------------------------------------ codex JSON
KNOWN = {"Ember & Anvil", "The Fire-Temple of Atarabad", "The Matriarch's Loom of Bonds", "The Gilded Crucible"}


def hlink(n):
    return f"[[{n}]]" if n in KNOWN else n


def md_items(items):
    rows = ["| Item | Cost | Rules |", "|---|---|---|"]
    rows += [f"| **{it['name']}** | {gp(it['cost'])} | {it['text'].replace('|', '/')} |" for it in items]
    return "\n".join(rows)


entries = [dict(
    slug="shop-catalogues-of-asetheria", kind="system", name="Shop Catalogues of Asetheria",
    summary="Twelve shop catalogues with four tiers of merchant, house exclusives, legendary artisans, empire-locked equipment and services.",
    body="\n\n".join([
        "Every trade in Asetheria has four tiers. The higher the tier, the harder the merchant is to find: a Tier III grandmaster works inside a noble house or a faction, and a Tier IV legend is counted by name, kept by a family, held by a faction or living secluded.",
        "| Tier | Common | Imperium | Hellenoria | Acheaoria | Where | How to find one |\n|---|---|---|---|---|---|---|\n" + "\n".join(
            f"| {t['n']} | {t['name']} | {t['local']['invicta']} | {t['local']['hellenoria']} | {t['local']['acheaoria']} | {t['where']} | {t['find']} |" for t in TIERS),
        "### The catalogues\n\n" + "\n".join(f"- [[{c['title']} (Shop Catalogue)|{c['title']}]] — [PDF]({PDF_PLAYER.format(slug=c['slug'])})" for c in CATALOGUES),
        "*" + CREDIT + "*",
    ]),
    dmNotes="Full DM editions, with every legendary artisan's home, commission and price:\n\n" + "\n".join(
        f"- {c['title']}: [DM PDF]({PDF_DM.format(slug=c['slug'])})" for c in CATALOGUES),
    fields={"category": "Economy", "source": "D&D Shop Catalog v1.1 by jrobharing (adapted)"},
    tags=["shop-catalogue", "economy"], visibility="public", parentSlug=None,
)]

for c in CATALOGUES:
    cname = f"{c['title']} (Shop Catalogue)"
    stock = BASE[c["src"]]
    body = [
        c["intro"],
        f"**Download:** [{c['title']} catalogue (PDF)]({PDF_PLAYER.format(slug=c['slug'])})",
        "**In each empire:** " + " · ".join(f"{EMPIRES[k]}: *{v}*" for k, v in c["shop"].items()),
        f"### Tier I · Standard stock\n\n{len(stock)} items at catalogue prices (full table in the PDF). Hard sell {c['caps'][0]:,} gp, daily cap {c['caps'][1]:,} gp; Tier II doubles both, Tier III quadruples them.",
        "### Tier II · Commissions\n\n| Commission | Price · time | What you get |\n|---|---|---|\n" + "\n".join(f"| **{n}** | {p} | {t} |" for n, p, t in c["commissions"]),
        "### Tier III · House exclusives\n\n" + "\n\n".join(
            f"#### {hlink(h['house'])} — {FOUND[h['found']].lower()}\n\n*{h['of']} · {h['where']}.* {h['note']}\n\n{md_items(h['items'])}" for h in c["exclusives"]),
        f"### Tier IV · Legendary\n\nThere are {len(c['legendary'])} on the continent. What the street says:\n\n" + "\n".join(f"- *{a['rumour']}*" for a in c["legendary"]),
        "### Empire-locked equipment\n\nSold only inside its empire. Outside it, only a shady dealer has one, at triple the price.\n\n" + "\n\n".join(
            f"#### {EMPIRES[k]}\n\n{md_items(c['locked'][k])}" for k in EMPIRES),
        "### Services\n\n| Service | Price | Notes |\n|---|---|---|\n" + "\n".join(
            "| {} | {} | {} |".format(n, *svc_price(cost, note)) for n, cost, note in c["services"]),
    ]
    dm = "\n\n".join(
        f"**{a['name']}, {a['title']}** ({FOUND[a['found']].lower()}; {a['home']}). {a['text']} *Commission:* {a['commission']}" for a in c["legendary"])
    dm += f"\n\n[DM edition PDF]({PDF_DM.format(slug=c['slug'])})"
    entries.append(dict(
        slug=f"{c['slug']}-catalogue", kind="system", name=cname,
        summary=f"The {c['profession'].lower()}'s catalogue: standard stock, commissions, house exclusives, legendary artisans, empire-locked equipment and services.",
        body="\n\n".join(body), dmNotes=dm,
        fields={"profession": c["profession"], "pdf": PDF_PLAYER.format(slug=c["slug"])},
        tags=["shop-catalogue", c["slug"]], visibility="public", parentSlug="shop-catalogues-of-asetheria",
    ))
    for k in EMPIRES:
        for it in c["locked"][k]:
            entries.append(dict(
                slug=re.sub(r"[^a-z0-9]+", "-", f"{it['name']}-{k}".lower()).strip("-"), kind="item", name=it["name"],
                summary=it["text"].split(". ")[0][:250], body=f"{it['text']}\n\n**Cost:** {gp(it['cost'])} · **Weight:** {it.get('wt') or '—'} lb\n\nEmpire-locked: sold only in the {EMPIRES[k]}, by the {c['profession'].lower()}s. See [[{cname}]].",
                dmNotes="", fields={"empire": EMPIRES[k], "profession": c["profession"], "cost": gp(it["cost"]), "availability": "empire-locked"},
                tags=["shop-catalogue", "empire-locked", k], visibility="public", parentSlug=f"{c['slug']}-catalogue"))
    for a in c["legendary"]:
        entries.append(dict(
            slug=re.sub(r"[^a-z0-9]+", "-", f"legendary-{c['profession']}-{a['name']}".lower()).strip("-"), kind="npc",
            name=f"{a['name']} (Legendary {c['profession']})",
            summary=f"{a['title']}. One of the {len(c['legendary'])} legendary {c['profession'].lower()}s of Asetheria.",
            body=f"*{FOUND[a['found']]}.* What the street says: *{a['rumour']}*\n\nSee [[{cname}]].",
            dmNotes=f"**Home:** {a['home']}\n\n{a['text']}\n\n**Commission.** {a['commission']}",
            fields={"profession": c["profession"], "tier": "IV · Legendary", "found": FOUND[a["found"]]},
            tags=["shop-catalogue", "legendary-artisan"], visibility="secret", parentSlug=f"{c['slug']}-catalogue"))

# de-duplicate slugs (an item can share a name across catalogues)
seen = {}
for e in entries:
    s = e["slug"]
    if s in seen:
        seen[s] += 1
        e["slug"] = f"{s}-{seen[s]}"
    else:
        seen[s] = 1
json.dump({"format": "asetheria-codex", "entries": entries}, open(os.path.join(OUT, "codex-shops.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ------------------------------------------------------------------------------------ Foundry JSON
BASE_NAMES = {"Plate Armor": "Plate Armor", "Splint Armor": "Splint Armor", "Studded Leather Armor": "Studded Leather Armor",
              "Half Plate Armor": "Half Plate Armor", "Hide Armor": "Hide Armor", "Padded Armor": "Padded Armor",
              "Leather Armor": "Leather Armor", "Scale Mail": "Scale Mail", "Shield": "Shield",
              "Crossbow, Heavy": "Heavy Crossbow", "Crossbow, Light": "Light Crossbow", "Darts": "Dart", "Arrows": "Arrow",
              "Rope, Silk (50 feet)": "Silk Rope", "Lantern, Hooded": "Hooded Lantern", "Clothes, Fine": "Fine Clothes",
              "Perfume (vial)": "Perfume", "Spell Scroll": "Spell Scroll 1st Level"}
OVERRIDES = {
    "Akinakes": {"damage": [1, 6]},
    "Parthian Horn Bow": {"damage": [1, 8], "range": [120, 480]},
    "Manuballista": {"damage": [1, 12], "range": [120, 400]},
    "Gastraphetes": {"damage": [1, 8], "range": [100, 400]},
    "Plumbata (5)": {"damage": [1, 6], "range": [30, 90], "quantity": 5},
    "Fallen-Yew Longbow": {"range": [200, 600]},
    "Linothorax": {"ac": 13, "stealth": False},
    "Ten-Thousand Scale": {"stealth": False},
    "Scutum": {},
}
ICONS = [
    (r"ring|seal|signet|torque|cameo|intaglio", "icons/equipment/finger/ring-band-gold.webp"),
    (r"amulet|pendant|bulla|bead", "icons/equipment/neck/amulet-carved-stone-eye.webp"),
    (r"token|tessera|pass|diploma|knot", "icons/commodities/currency/coin-embossed-crown-gold.webp"),
    (r"itinerar|periplus|tablet|letter|scroll|copy|primer|concordance|songbook|ostrakon|book", "icons/sundries/scrolls/scroll-rolled-white.webp"),
    (r"robe|kandys|toga|himation", "icons/equipment/chest/robe-layered-blue.webp"),
    (r"cloak|sagum|chlamys|stole|veil|sash|keffiyeh|mask|cord", "icons/equipment/back/cape-layered-brown-gold.webp"),
    (r"boot|caligae|sandal", "icons/equipment/feet/boots-leather-brown.webp"),
    (r"chess|nard|latrunculi|kottabos|board", "icons/sundries/gaming/chess-knight-white.webp"),
    (r"lamp|lantern|ember", "icons/sundries/lights/lantern-iron-yellow.webp"),
    (r"scale|measure|purse", "icons/tools/hand/scale-balances-merchant-brown.webp"),
    (r"focus|glass|lituus|staff|rod|barsom|gem|lapis", "icons/commodities/gems/gem-rough-cushion-blue.webp"),
]
KIND_ICON = {"consumable": "icons/consumables/potions/bottle-round-corked-green.webp", "gear": "icons/containers/bags/pack-leather-tan.webp",
             "tool": "icons/tools/hand/scale-balances-merchant-brown.webp", "trinket": "icons/commodities/currency/coin-embossed-crown-gold.webp",
             "clothing": "icons/equipment/back/cape-layered-brown-gold.webp", "jewelry": "icons/equipment/finger/ring-band-gold.webp",
             "focus": "icons/commodities/gems/gem-rough-cushion-blue.webp"}


def foundry_item(it, folder, flags):
    icon = next((p for rx, p in ICONS if re.search(rx, it["name"], re.I)), KIND_ICON.get(it["kind"], "icons/containers/bags/pack-leather-tan.webp"))
    return dict(name=it["name"], kind=it["kind"], base=BASE_NAMES.get(it.get("base"), it.get("base")), img=icon,
                cost=it["cost"], wt=it.get("wt") or 0, folder=folder, override=OVERRIDES.get(it["name"], {}),
                description=f"<p>{E(it['text'])}</p><p><em>{E(flags['line'])}</em></p>", flags=flags)




def foundry_html(c, dm):
    """The catalogue as journal HTML: the PDF's body without the page chrome, and without dash punctuation."""
    doc = page(c, dm)
    body = doc[doc.index("<body>") + 6: doc.index("</body>")]
    body = re.sub(r'<div class="kicker">.*?</div>', "", body, count=1)
    body = re.sub(r"<h1>(.*?)</h1>", r"<h2>\1</h2>", body, count=1)
    body = body.replace('<td class="n">—</td>', '<td class="n">none</td>').replace(">—<", ">none<")
    body = re.sub(r"(\d(?:st|nd|rd|th)?)–(\d)", r"\1 to \2", body)
    body = re.sub(r"\s+—\s+", ", ", body).replace("—", ", ")
    return body



def nodash(body):
    body = body.replace('<td class="n">—</td>', '<td class="n">none</td>').replace(">—<", ">none<")
    body = re.sub(r"(\d(?:st|nd|rd|th)?)–(\d)", r"\1 to \2", body)
    body = re.sub(r"\s+—\s+", ", ", body).replace("—", ", ")
    return body


def services_table(c, note):
    rows = "".join("<tr><td>{}</td><td class=\"n\">{}</td><td>{}</td></tr>".format(E(n), *map(E, svc_price(cost, nt))) for n, cost, nt in c["services"])
    return f'<h3>Services</h3><p class="legend">{E(note)}</p><table><thead><tr><th>Service</th><th class="n">Price</th><th>Notes</th></tr></thead><tbody>{rows}</tbody></table>'


def tier_pages(c):
    """One journal page per merchant tier, each showing only what that tier sells."""
    caps = c["caps"]
    t1, t2, t3, t4 = TIERS
    def head(t):
        names = " · ".join(EMPIRES[k] + ": <b>" + E(t["local"][k]) + "</b>" for k in EMPIRES)
        return '<h2>' + E(c["title"]) + ": " + E(t["name"]) + '</h2><p class="names">' + names + "</p><p><em>" + E(t["where"]) + "</em></p>"

    cap = lambda m: f'<p class="legend"><b>Hard sell</b> {caps[0]*m:,} gp · <b>daily cap</b> {caps[1]*m:,} gp. Above the hard sell the merchant haggles hard; the cap is the most the shop pays out in a day.</p>'
    extra = "".join(f"<h3>{E(label)}</h3>" + stock_table(BASE[key]) for key, label in c.get("themes", []))
    extra += simple_table(TEMPLE_CASTERS) if c["src"] == "temple" else ""
    extra += "".join(simple_table(TABLES[t]) for t in c.get("tables", []))
    legend = '<p class="legend">● available in that locale · ◆ sold only to clergy and proven devout members of the faith. Ltd: a waystation or hamlet · Rural: a village · Urban: a town or city · Prem.: a great market.</p>'

    journeyman = (head(t1) + f'<p>{E(c["intro"])}</p>' + cap(1) + "<h3>Stock</h3>" + legend + stock_table(BASE[c["src"]]) + extra
                  + services_table(c, "Done by the shop itself, at the posted price."))

    commissions = "".join(f"<tr><td><b>{E(n)}</b></td><td>{E(pr)}</td><td>{E(tx)}</td></tr>" for n, pr, tx in c["commissions"])
    locked = "".join(f'<h4>{E(EMPIRES[k])}</h4>{items_table(c["locked"][k])}' for k in EMPIRES)
    master = (head(t2) + cap(2) + f'<p>{E(t2["sells"])}</p>'
              + '<h3>Stock</h3><p>The whole standard stock below is on hand in any locale, always at the Normal price or above.</p>' + legend + stock_table(BASE[c["src"]]) + extra
              + f'<h3>Commissions</h3><table><thead><tr><th>Commission</th><th>Price · time</th><th>What you get</th></tr></thead><tbody>{commissions}</tbody></table>'
              + f'<h3>Empire-locked equipment</h3><p>A master sells the locked equipment of their own empire only. Outside it, only a shady dealer has one, at triple the price.</p>{locked}'
              + services_table(c, "A master adds 25% to a service and does it in half the time."))

    houses = "".join(
        f'<h3>{E(h["house"])}</h3><p><em>{E(FOUND[h["found"]])} · {E(h["of"])} · {E(h["where"])}</em></p><p>{E(h["note"])}</p>{items_table(h["items"])}'
        for h in c["exclusives"])
    grandmaster = (head(t3) + cap(4) + f'<p>{E(t3["find"])}</p>'
                   + "<h3>House exclusives</h3><p>Made by the house and sold to no one else.</p>" + houses
                   + '<h3>Commissions in special materials</h3><p>Every Master commission, plus work in the house\'s own materials and techniques, at the DM\'s price.</p>'
                   + "<h3>Standard stock</h3><p>Everything in the standard stock, always on hand, at the Expensive price and of the best quality.</p>"
                   + services_table(c, "A grandmaster's house does it the same day, for double the price."))

    artisans = "".join(
        f'<h3>{E(a["name"])}, {E(a["title"])}</h3><p><em>{E(FOUND[a["found"]])} · {E(a["home"])}</em></p><p>{E(a["text"])}</p>'
        f'<p><strong>Commission.</strong> {E(a["commission"])}</p><p><em>What the street says:</em> {E(a["rumour"])}</p>'
        for a in c["legendary"])
    legendary = (head(t4) + f'<p>{E(t4["find"])}</p><p>There are {len(c["legendary"])} on the continent.</p>' + artisans)

    return [dict(name=f"{n}. {t['name']}", tier=n, html=nodash(h)) for n, t, h in
            ((1, t1, journeyman), (2, t2, master), (3, t3, grandmaster), (4, t4, legendary))]



def handouts(c):
    """Four player-safe journals per profession. Grandmaster and Legendary have a page per house and per artisan."""
    t1, t2, t3, t4 = TIERS
    tiers = tier_pages(c)  # Journeyman and Master pages hold nothing secret
    def page(name, html):
        return dict(name=name, html=nodash(html))
    out = [
        dict(tier=1, name=f"{c['title']}: Journeyman", pages=[page("Journeyman catalogue", tiers[0]["html"])]),
        dict(tier=2, name=f"{c['title']}: Master", pages=[page("Master catalogue", tiers[1]["html"])]),
    ]
    gm = [page("What a grandmaster sells",
               f'<h2>{E(c["title"])}: Grandmaster</h2><p><em>{E(t3["local"]["invicta"])} · {E(t3["local"]["hellenoria"])} · {E(t3["local"]["acheaoria"])}</em></p>'
               f'<p>Grandmasters work inside a noble house or a faction, never on the street. They make exclusives sold to no one else, take commissions in their own materials, and keep the standard stock on hand at the Expensive price, always of the best quality.</p>'
               f'<p>Hard sell {c["caps"][0]*4:,} gp · daily cap {c["caps"][1]*4:,} gp. Services the same day, for double the price.</p>')]
    for h in c["exclusives"]:
        gm.append(page(h["house"], f'<h2>{E(h["house"])}</h2><p><em>{E(h["of"])} · {E(h["where"])}</em></p><p>{E(h["note"])}</p>'
                                   f'<h3>House exclusives</h3>{items_table(h["items"])}'))
    out.append(dict(tier=3, name=f"{c['title']}: Grandmaster", pages=gm))
    lg = [page("What the street says",
               f'<h2>{E(c["title"])}: Legendary</h2><p>There are {len(c["legendary"])} {E(c["profession"].lower())}s of legend alive on the continent. '
               f'Nobody sells their work; it is commissioned, and they choose the client. What the street says:</p><ul>'
               + "".join(f"<li><em>{E(a['rumour'])}</em></li>" for a in c["legendary"]) + "</ul>")]
    for a in c["legendary"]:
        lg.append(page(a["name"], f'<h2>{E(a["name"])}</h2><p><em>{E(a["title"])}</em></p>'
                                  f'<h3>What they will make</h3><p>{E(a["commission"])}</p><p><em>What the street says:</em> {E(a["rumour"])}</p>'))
    out.append(dict(tier=4, name=f"{c['title']}: Legendary", pages=lg))
    return out

fitems, fjournals = [], []
for c in CATALOGUES:
    for k in EMPIRES:
        for it in c["locked"][k]:
            fitems.append(foundry_item(it, ["Empire-Locked Equipment", EMPIRES[k]],
                                       dict(empire=k, profession=c["profession"], tier="locked", line=f"Empire-locked: {EMPIRES[k]} only · {c['title']}")))
    for h in c["exclusives"]:
        for it in h["items"]:
            fitems.append(foundry_item(it, ["House Exclusives", c["title"]],
                                       dict(profession=c["profession"], tier="III", house=h["house"], line=f"Tier III exclusive of {h['house']} ({h['where']})")))
    fjournals.append(dict(
        name=f"{c['title']}: Catalogue", html=foundry_html(c, False), dmHtml=foundry_html(c, True), tiers=tier_pages(c), handouts=handouts(c), profession=c['title'], pdf=f"{FOUNDRY_DIR}/{c['slug']}.pdf", dmPdf=f"{FOUNDRY_DIR}/dm/{c['slug']}.pdf",
        services="<table><tr><th>Service</th><th>Price</th><th>Notes</th></tr>" + "".join(
            "<tr><td>{}</td><td>{}</td><td>{}</td></tr>".format(E(n), *map(E, svc_price(cost, note))) for n, cost, note in c["services"]) + "</table>",
        legendary="".join(f"<h3>{E(a['name'])}, {E(a['title'])}</h3><p><em>{E(FOUND[a['found']])} · {E(a['home'])}</em></p><p>{E(a['text'])}</p>"
                          f"<p><strong>Commission.</strong> {E(a['commission'])}</p><p><em>Rumour:</em> {E(a['rumour'])}</p>" for a in c["legendary"]),
    ))
json.dump({"items": fitems, "journals": fjournals, "tiers": TIERS}, open(os.path.join(OUT, "foundry-shops.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("catalogues", len(CATALOGUES), "codex entries", len(entries), "foundry items", len(fitems), "journals", len(fjournals))
