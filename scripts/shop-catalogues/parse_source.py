"""Parse the D&D Shop Catalog v1.1 text dump into structured base stock (Tier I tables)."""
import json, re, sys

SRC = sys.argv[1]
OUT = sys.argv[2]
text = open(SRC, encoding="utf-8").read()

SHOPS = {
    "Blacksmith/Armory": "smith", "Fletcher/Bowyer": "fletcher", "Leatherworker": "leather",
    "Temple/Faith Supplies": "temple", "General Store": "general", "Adventuring Supplies": "outfitter",
    "Water -side Theme": "outfitter:waterside", "Magical  Theme": "outfitter:magical",
    "Shady Dealer Theme": "shady", "Art and Games  Theme": "art", "Tailor/Textiles": "tailor",
    "Jeweler/Stonecutter": "jeweler", "Potion Shop": "potion", "Arcane Shop": "arcane",
}
CONT = {'continued from "Blacksmith/Armory" section...': "smith",
        'continued from "Adventuring Supplies" section...': "outfitter",
        'continued from "Tailor/Textiles" section...': "tailor",
        'continued from "Arcane Shop" section...': "arcane"}
RENAME = {
    "Dragonchess Set": "Strategion Board (war-game)", "Three-Dragon Ante Set": "Three Crowns Deck (wager game)",
    "Shawn": "Shawm", "Chain Mail": "Chain Mail", "Crossbow, hand": "Crossbow, Hand", "Crossbow, heavy": "Crossbow, Heavy",
}
COST = r"(?:\d[\d,]*(?: (?:gp|sp|cp))?|\+\d+ gp|x[\d.]+|\(n/a\)|\(x[\d.]+\)|See Spell)"
ROW = re.compile(rf"^(?P<name>.+?) (?P<c1>{COST}) (?P<c2>{COST}) (?P<c3>{COST})(?P<rest>(?: [XO]?)*)\s*$")

def fix_cost(c, ref):
    c = c.strip()
    if re.fullmatch(r"\d[\d,]*", c):  # unit dropped in the source ("113", "45")
        unit = re.search(r"(gp|sp|cp)", ref or "")
        c = f"{c} {unit.group(1) if unit else 'gp'}"
    return c

shops, cur, sec, sub = {}, None, None, None
lines = [l.rstrip() for l in text.splitlines()]
skipped = []
for raw in lines:
    l = raw.strip()
    if not l or l.startswith(("Item Name", "(Normal)", "(Cheap)", "(Expensive)", "Limited", "Stock", "Rural", "Urban", "Premium", "Cost", "Locale", "v.1.1", "<<PAGE>>")):
        continue
    if l in SHOPS:
        cur, sec, sub = SHOPS[l], None, None
        shops.setdefault(cur, [])
        continue
    if l in CONT:
        cur = CONT[l]
        continue
    if cur is None:
        continue
    m = re.match(r"^\[(.+)\]$", l)
    if m:
        sec, sub = m.group(1), None
        continue
    r = ROW.match(raw.strip("\n"))
    if r and sec:
        name = RENAME.get(r["name"].strip(), r["name"].strip())
        slots = r["rest"].split(" ")[1:] if r["rest"] else []
        slots = (slots + ["", "", "", ""])[:4]
        c1 = fix_cost(r["c1"], None)
        shops[cur].append(dict(section=sec, sub=sub, name=name, normal=c1,
                               cheap=fix_cost(r["c2"], c1), expensive=fix_cost(r["c3"], c1),
                               limited=slots[0], rural=slots[1], urban=slots[2], premium=slots[3]))
        continue
    if sec and not re.search(r"\d", l) and len(l) < 40 and not l.startswith(("Hard", "Selling", "Trade", "(", "An ", "Jewelry", "discretion", "are ", "Locale", "Selection", "Priest", "Spellcaster")):
        sub = l
        continue
    skipped.append(l)

json.dump(shops, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
for k, v in shops.items():
    print(k, len(v))
print("---- skipped (handled by hand) ----")
for s in skipped:
    print("  ", s[:110])
