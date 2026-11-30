"""Data for the Asetheria Tools Foundry module.

usage: python scripts/foundry-tools/build_tools_data.py <shop-catalogues dir> <dnd5e pack index.json> <spell index.json> <dm-codex.html> <out dir>

Writes:
  merchants.json      stock for every catalogue, matched to dnd5e compendium items, with locale availability
  automation.json     effects, activities and uses that make the shop items' rules work (dnd5e 5.x, midi-qol friendly)
  routes.json         the named roads and sea lanes with days per stage and their encounter tables
  bestiary/NNN.json   the Bestiary of Asetheria as dnd5e NPC actors (in chunks)
"""
import hashlib, html, json, os, re, sys

SHOPS, PACK_INDEX, SPELL_INDEX, BOOK, OUT = sys.argv[1:6]
sys.path.insert(0, SHOPS)
from content import CATALOGUES  # noqa: E402

os.makedirs(os.path.join(OUT, "bestiary"), exist_ok=True)
base = json.load(open(os.path.join(SHOPS, "base.json"), encoding="utf-8"))
pack = json.load(open(PACK_INDEX, encoding="utf-8"))
spells = json.load(open(SPELL_INDEX, encoding="utf-8"))
by_name = {}
for it in pack:
    by_name.setdefault(it["name"].lower(), it)
spell_by_name = {s["name"].lower(): s for s in spells}


def fid(*parts):
    """A stable 16-character Foundry id."""
    h = hashlib.sha1("|".join(parts).encode()).hexdigest()
    alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    n = int(h, 16)
    out = ""
    for _ in range(16):
        n, r = divmod(n, len(alphabet))
        out += alphabet[r]
    return out


def gp(price):
    m = re.match(r"^\s*([\d,.]+)\s*(gp|sp|cp)?", price or "")
    if not m:
        return None
    v = float(m.group(1).replace(",", ""))
    return round(v * {"gp": 1, "sp": 0.1, "cp": 0.01}[m.group(2) or "gp"], 2)


# ------------------------------------------------------------------------------------ shop stock
ALIAS = {
    "studded leather": "Studded Leather Armor", "leather": "Leather Armor", "padded": "Padded Armor", "hide": "Hide Armor",
    "plate": "Plate Armor", "splint": "Splint Armor", "half plate": "Half Plate Armor", "ring mail": "Ring Mail",
    "arrows (20)": ("Arrow", 20), "crossbow bolts (20)": ("Crossbow Bolt", 20), "sling bullets (20)": ("Sling Bullet", 20),
    "blowgun needles (50)": ("Blowgun Needle", 50), "ball bearings (bag of 1,000)": "Ball Bearings", "caltrops (bag of 20)": "Caltrops",
    "rope, hempen (50 feet)": "Hempen Rope (50 ft.)", "rope, silk (50 feet)": "Silk Rope (50 ft.)", "lantern, bullseye": "Bullseye Lantern",
    "lantern, hooded": "Hooded Lantern", "clothes, common": "Common Clothes", "clothes, fine": "Fine Clothes", "clothes, costume": "Costume Clothes",
    "clothes, traveler's": "Traveler's Clothes", "pick, miner's": "Miner's Pick", "pot, iron": "Iron Pot", "mirror, steel": "Steel Mirror",
    "case, map or scroll": "Map or Scroll Case", "case, crossbow bolt": "Crossbow Bolt Case", "tent, two-person": "Two-Person Tent",
    "hammer, sledge": "Sledgehammer", "spikes, iron": "Iron Spikes", "spikes, iron (10)": "Iron Spikes", "oil (flask)": "Oil Flask",
    "holy water (flask)": "Flask of Holy Water", "acid (vial)": "Acid", "antitoxin (vial)": "Antitoxin", "perfume (vial)": "Perfume",
    "poison, basic (vial)": "Basic Poison", "alchemist's fire (flask)": "Alchemist's Fire", "book, scripture": "Book",
    "bottle, glass": "Glass Bottle", "flask or tankard": "Flask or Tankard", "jug or pitcher": "Jug or Pitcher", "jug": "Jug or Pitcher",
    "flask": "Flask or Tankard", "chalk (1 piece)": "Chalk", "ink (1 ounce bottle)": "Ink (1 ounce bottle)", "incense (1 block)": "Incense",
    "rations (1 day)": "Rations", "paper (one sheet)": "Paper", "parchment (one sheet)": "Parchment", "scale, merchant's": "Merchant's Scale",
    "ram, portable": "Portable Ram", "playing card set": "Playing Cards Set", "lamp": "Lamp", "signal whistle": "Signal Whistle",
    "fishing tackle": "Fishing Tackle", "rowboat": "Rowboat", "crossbow, light": "Light Crossbow", "crossbow, heavy": "Heavy Crossbow",
    "crossbow, hand": "Hand Crossbow", "hourglass": "Hourglass", "spyglass": "Spyglass", "climber's kit": "Climber's Kit",
    "net": "Net", "component pouch": "Component Pouch", "alms box": "Alms Box", "censer": "Censer",
}
GROUPS = {"Arcane Focus": {"Crystal", "Orb", "Rod", "Staff", "Wand"}, "Druidic Focus": {"Sprig of Mistletoe", "Totem", "Wooden Staff", "Yew Wand"},
          "Holy Symbol": {"Amulet", "Emblem", "Reliquary"}}
SKIP = re.compile(r"^(Common|Uncommon|Rare)( \(|$)|Gemstones$|Jewelry Gem value|Stonecutting|Spell Components|^Set Gem|Appraisal|Resizing|Cure Wounds|Gentle Repose|Lesser Restoration|Remove Curse|Revivify|Raise Dead|Magic Appraisal|1 lb\. of Fishing Bait|Amulet/Necklace|Earrings|Ring, (Exquisite|Mundane)|Strategion|Three Crowns|Dulcimer|Pan Flute|Shawm|Lyre|Bagpipes|Viol$|Horn$|Drum$|Flute$|Lute$")


def resolve(r):
    raw = r["name"]
    name = raw
    if r.get("sub") in GROUPS and raw in GROUPS[r["sub"]]:
        name = raw
    key = name.lower()
    qty = 1
    target = ALIAS.get(key)
    if isinstance(target, tuple):
        target, qty = target
    cands = [target] if target else []
    if ", " in name:
        a, b = name.split(", ", 1)
        cands.append(f"{b} {a}")
    cands += [name, name + " Armor", re.sub(r"\s*\(.*\)$", "", name)]
    for c in cands:
        if c and c.lower() in by_name:
            return by_name[c.lower()], qty
    return None, qty


unresolved = set()
merchants = {}
for c in CATALOGUES:
    rows = list(base[c["src"]]) + [dict(r, theme=label) for key, label in c.get("themes", []) for r in base[key]]
    stock = []
    for r in rows:
        if r["section"] in ("Services",) or SKIP.search(r["name"]):
            continue
        hit, qty = resolve(r)
        price = gp(r["normal"])
        if not hit:
            unresolved.add(r["name"])
        stock.append(dict(
            name=r["name"], pack=hit["pack"] if hit else None, id=hit["id"] if hit else None, qty=qty, price=price,
            theme=r.get("theme"), devout=("O" in (r["limited"], r["rural"], r["urban"], r["premium"])),
            locales=[loc for loc, flag in (("limited", r["limited"]), ("rural", r["rural"]), ("urban", r["urban"]), ("premium", r["premium"])) if flag]))
    merchants[c["slug"]] = dict(
        title=c["title"], profession=c["profession"], caps=c["caps"], shop=c["shop"], stock=stock,
        locked={k: [i["name"] for i in v] for k, v in c["locked"].items()},
        houses=[dict(house=h["house"], of=h["of"], where=h["where"], found=h["found"], items=[i["name"] for i in h["items"]]) for h in c["exclusives"]],
    )

POTIONS = {  # by selection, as in the catalogue's availability table
    "poor": ["Potion of Healing", "Potion of Climbing", "Potion of Water Breathing", "Potion of Gaseous Form"],
    "fair": ["Potion of Greater Healing", "Potion of Fire Resistance", "Potion of Cold Resistance", "Elixir of Health", "Potion of Diminution"],
    "moderate": ["Potion of Animal Friendship", "Potion of Growth", "Potion of Poison", "Potion of Heroism", "Potion of Superior Healing",
                 "Potion of Frost Giant Strength", "Potion of Stone Giant Strength", "Potion of Clairvoyance"],
    "wide": ["Oil of Slipperiness", "Philter of Love", "Potion of Fire Breath", "Oil of Etherealness", "Potion of Fire Giant Strength",
             "Potion of Invulnerability", "Potion of Mind Reading"],
}
SCROLLS = {
    "poor": ["Shocking Grasp", "Burning Hands", "Acid Arrow", "Lightning Bolt", "Ice Storm", "Hold Monster", "Mending", "Alarm", "Magic Weapon", "Haste", "Faithful Hound", "Arcane Hand"],
    "fair": ["Fire Bolt", "Magic Missile", "Flaming Sphere", "Fireball", "Wall of Fire", "Cone of Cold", "Mage Hand", "Floating Disk", "Invisibility", "Fly", "Stoneskin", "Teleportation Circle"],
    "moderate": ["Acid Splash", "Chill Touch", "Chromatic Orb", "Sleep", "Hold Person", "Scorching Ray", "Bestow Curse", "Slow", "Phantasmal Killer", "Confusion", "Cloudkill",
                 "Conjure Elemental", "Light", "Message", "Detect Magic", "Jump", "Darkness", "Levitate", "Dispel Magic", "Water Breathing", "Arcane Eye", "Greater Invisibility", "Scrying", "Telekinesis"],
    "wide": ["Friends", "Minor Illusion", "Poison Spray", "Color Spray", "Ray of Sickness", "Hideous Laughter", "Blindness/Deafness", "Ray of Enfeeblement", "Hypnotic Pattern",
             "Sleet Storm", "Vampiric Touch", "Conjure Minor Elementals", "Fire Shield", "Resilient Sphere", "Dominate Person", "Geas", "Planar Binding", "Blade Ward",
             "Dancing Lights", "Prestidigitation", "Feather Fall", "Identify", "Mage Armor", "See Invisibility", "Arcane Lock", "Knock", "Tiny Hut", "Magic Circle",
             "Tongues", "Dimension Door", "Secret Chest", "Polymorph", "Legend Lore", "Telepathic Bond", "Wall of Stone"],
}
SPELL_ALIAS = {"acid arrow": "Melf's Acid Arrow", "faithful hound": "Mordenkainen's Faithful Hound", "arcane hand": "Bigby's Hand",
               "floating disk": "Tenser's Floating Disk", "hideous laughter": "Tasha's Hideous Laughter", "resilient sphere": "Otiluke's Resilient Sphere",
               "tiny hut": "Leomund's Tiny Hut", "secret chest": "Leomund's Secret Chest", "telepathic bond": "Rary's Telepathic Bond"}
SCROLL_PRICE = {0: 50, 1: 100, 2: 250, 3: 500, 4: 2500, 5: 5000}
RARITY_PRICE = {"common": 50, "uncommon": 250, "rare": 2500}


def potion_entry(n):
    hit = by_name.get(n.lower())
    if not hit:
        unresolved.add(n)
    return dict(name=n, pack=hit["pack"] if hit else None, id=hit["id"] if hit else None)


def scroll_entry(n):
    s = spell_by_name.get(n.lower()) or spell_by_name.get(SPELL_ALIAS.get(n.lower(), "").lower())
    if not s:
        unresolved.add("spell: " + n)
        return None
    return dict(name=n, spellId=s["id"], level=s["level"], price=SCROLL_PRICE.get(s["level"], 5000))


magic = dict(potions={k: [potion_entry(n) for n in v] for k, v in POTIONS.items()},
             scrolls={k: [e for e in (scroll_entry(n) for n in v) if e] for k, v in SCROLLS.items()},
             rarityPrice=RARITY_PRICE)
json.dump(dict(merchants=merchants, magic=magic), open(os.path.join(OUT, "merchants.json"), "w", encoding="utf-8"), ensure_ascii=False)

# ------------------------------------------------------------------------------------ item automation
def eff(name, changes, *, transfer=True, disabled=False, seconds=None, rounds=None, statuses=None, img="icons/svg/aura.svg"):
    e = dict(_id=fid("eff", name), name=name, img=img, transfer=transfer, disabled=disabled,
             changes=[dict(key=k, mode=m, value=str(v), priority=20) for k, m, v in changes], statuses=statuses or [], duration={})
    if seconds:
        e["duration"]["seconds"] = seconds
    if rounds:
        e["duration"]["rounds"] = rounds
    return e


ADD, MULT, OVERRIDE = 2, 1, 5
CONSUME = dict(targets=[dict(type="itemUses", target="", value="1")], scaling=dict(allowed=False))


def act(item, kind, name, **kw):
    a = dict(_id=fid("act", item, name), type=kind, name=name, activation=dict(type=kw.pop("activation", "action"), value=1, condition=kw.pop("condition", "")))
    if kw.pop("consume", False):
        a["consumption"] = CONSUME
    a.update(kw)
    return a


def heal(item, name, number, die, bonus="", temp=False, activation="action", consume=True):
    return act(item, "heal", name, activation=activation, consume=consume,
               healing=dict(number=number, denomination=die, bonus=str(bonus), types=["temphp" if temp else "healing"]),
               target=dict(affects=dict(type="creature", count="1"), prompt=False), range=dict(units="touch"))


def selfbuff(item, name, effect_id, activation="action", consume=True, seconds=None):
    return act(item, "utility", name, activation=activation, consume=consume, effects=[dict(_id=effect_id)],
               target=dict(affects=dict(type="self")), duration=dict(value=str(seconds // 60) if seconds else "", units="minute" if seconds else "inst"))


ONE_USE = dict(max="1", spent=0, recovery=[], autoDestroy=True)
DAILY = dict(max="1", spent=0, recovery=[dict(period="lr", type="recoverAll")])
A = {}


def auto(name, effects=(), activities=(), system=None):
    A[name] = dict(effects=list(effects), activities=list(activities), system=system or {})


# Armour and shields
auto("Vulkrim Guard-Plate", [eff("Geomantic-quenched (fire resistance)", [("system.traits.dr.value", ADD, "fire")])])
auto("Subarmalis", [eff("Arming jacket (bludgeoning -1)", [("system.traits.dm.amount.bludgeoning", ADD, "-1")])])
auto("Rider's Leather of Argotiko", [eff("Mounted (+1 AC)", [("system.attributes.ac.bonus", ADD, "+1")], disabled=True)])
auto("Sacred Band Hoplon", [eff("Shield wall: an ally with a shield beside you (+1 AC)", [("system.attributes.ac.bonus", ADD, "+1")], disabled=True)])
e_scutum = eff("Scutum raised (+2 AC, half speed)", [("system.attributes.ac.bonus", ADD, "+2"), ("system.attributes.movement.walk", MULT, "0.5")], transfer=False, rounds=1)
auto("Scutum", [e_scutum], [act("Scutum", "utility", "Raise against missiles", activation="reaction", condition="A ranged attack targets you",
                                effects=[dict(_id=e_scutum["_id"])], target=dict(affects=dict(type="self")), duration=dict(value="1", units="round"))])
e_hoplon = eff("Covered by a hoplon (+1 AC)", [("system.attributes.ac.bonus", ADD, "+1")], transfer=False, rounds=1)
auto("Hoplon", [e_hoplon], [act("Hoplon", "utility", "Cover an ally", activation="reaction", condition="A creature within 5 feet of you is hit",
                                effects=[dict(_id=e_hoplon["_id"])], target=dict(affects=dict(type="ally", count="1"), prompt=True), range=dict(value="5", units="ft"))])
e_spara = eff("Behind a planted spara (half cover, +2 AC)", [("system.attributes.ac.bonus", ADD, "+2")], transfer=False)
auto("Spara", [e_spara], [act("Spara", "utility", "Plant the spara", effects=[dict(_id=e_spara["_id"])],
                              target=dict(affects=dict(type="ally", count="2"), prompt=True), range=dict(value="5", units="ft"))])
auto("Chlamys of the Ephebes", [eff("Cloak on the arm, no shield (+1 AC)", [("system.attributes.ac.bonus", ADD, "+1")], disabled=True)])

# Weapons
auto("Gladius", [eff("With a scutum in the other hand (+1 to hit)", [("system.bonuses.mwak.attack", ADD, "+1")], disabled=True)])
auto("Thebesieas Kopis", [], [act("Thebesieas Kopis", "damage", "Against a mounted or prone foe (+1d4)", activation="special",
                                  condition="Once per turn, when you hit a mounted or prone creature",
                                  damage=dict(parts=[dict(number=1, denomination=4, bonus="", types=["slashing"])]))])
auto("Fuladh Shamshir", [], [act("Fuladh Shamshir", "damage", "Against metal armour (+1)", activation="special",
                                 condition="When you hit a creature in nonmagical metal armour",
                                 damage=dict(parts=[dict(number=0, denomination=0, bonus="1", types=["slashing"])]))])
auto("Fire-Arrows of the Haulway", [], [], system={"damage": {"base": {"number": 1, "denomination": 4, "bonus": "", "types": ["fire"]}}})
auto("Hellenic Fire (stolen, one flask)", [], [act("Hellenic Fire (stolen, one flask)", "attack", "Throw the flask", consume=True,
     attack=dict(ability="dex", bonus="", flat=False, type=dict(value="ranged", classification="weapon")),
     damage=dict(includeBase=False, parts=[dict(number=3, denomination=6, bonus="", types=["fire"])]),
     range=dict(value="20", units="ft"), target=dict(affects=dict(type="creature", count="1")))], system={"uses": ONE_USE})

# Tools and focuses
auto("Covenant Picks", [], [], system={"bonus": "2"})
auto("Asklepian Snake-Staff", [eff("Physician's staff (advantage on Medicine)", [("system.skills.med.roll.mode", ADD, "1")])])
auto("Violet-Dusk Glass", [eff("At dusk (+1 spell save DC)", [("system.bonuses.spell.dc", ADD, "1")], disabled=True)])
auto("Tragic Mask", [eff("Tragic mask (advantage on Performance)", [("system.skills.prf.roll.mode", ADD, "1")])])
auto("Mask of a Hundred Neighbours", [eff("Passing as a local (advantage on Deception)", [("system.skills.dec.roll.mode", ADD, "1")], disabled=True)])
auto("Lotha's Veil", [eff("Standing still in dim light (advantage on Stealth)", [("system.skills.ste.roll.mode", ADD, "1")], disabled=True)])
auto("Military Sagum", [eff("In extreme cold (advantage on Constitution saves)", [("system.abilities.con.save.roll.mode", ADD, "1")], disabled=True)])
auto("Desert Keffiyeh and Veil", [eff("In a sandstorm (advantage on Constitution saves)", [("system.abilities.con.save.roll.mode", ADD, "1")], disabled=True)])
e_barbat = eff("A licensed satire (advantage on Charisma checks)", [("system.abilities.cha.check.roll.mode", ADD, "1")], transfer=False, seconds=3600)
auto("Barbat of the Circle", [e_barbat], [selfbuff("Barbat of the Circle", "Sing a satire", e_barbat["_id"], consume=True, seconds=3600)], system={"uses": DAILY})
auto("Kin-Woven Cloak", [], [act("Kin-Woven Cloak", "utility", "Swap places with kin", activation="reaction", consume=True,
                                 condition="A creature of the weaving family within 30 feet is hit", range=dict(value="30", units="ft"))], system={"uses": DAILY})
auto("Orchard Lute", [], [act("Orchard Lute", "utility", "An hour of orchard songs", consume=True, duration=dict(value="1", units="hour"))], system={"uses": DAILY})
auto("Arcanaite Focus", [], [act("Arcanaite Focus", "utility", "Shift a spell's element", activation="special", consume=True,
                                 condition="When you cast a damaging spell: fire, cold, lightning or thunder")], system={"uses": DAILY})

# Consumables
for n, args in {
    "Gladiator's Patch": (2, 4, 2, False, "bonus"),
    "Apollo's Two-Edged Draught": (4, 4, 4, False, "action"),
    "Dawnfire Burn Salve": (2, 6, "", False, "action"),
    "Asklepian Snake-Oil (genuine)": (0, 0, 1, False, "action"),
    "Haoma Draught": (2, 4, "", True, "action"),
}.items():
    num, die, bonus, temp, actv = args
    auto(n, [], [heal(n, "Drink" if n not in ("Dawnfire Burn Salve", "Asklepian Snake-Oil (genuine)", "Gladiator's Patch") else "Apply", num, die, bonus, temp, actv)],
         system={"uses": ONE_USE})
for n, (label, key, secs) in {
    "Crucible Elixir of Clarity": ("Clarity (advantage on concentration)", "system.attributes.concentration.roll.mode", 3600),
    "Attar of the Thousand Roses": ("Attar (advantage on Persuasion)", "system.skills.per.roll.mode", 28800),
    "Laurel of the Sacred Way": ("Laurel (advantage on Insight)", "system.skills.ins.roll.mode", 3600),
    "Kykeon of the Mysteries": ("Kykeon (advantage on Wisdom saves, for fear)", "system.abilities.wis.save.roll.mode", 3600),
    "Theriac of the Legions": ("Theriac (advantage on Constitution saves, for poison)", "system.abilities.con.save.roll.mode", 86400),
}.items():
    e = eff(label, [(key, ADD, "1")], transfer=False, seconds=secs)
    auto(n, [e], [selfbuff(n, "Drink" if "Attar" not in n else "Wear", e["_id"], consume=True, seconds=secs)], system={"uses": ONE_USE})
e_sleep = eff("Poppy sleep (unconscious)", [], transfer=False, seconds=3600, statuses=["unconscious"], img="icons/svg/sleep.svg")
auto("Sleep-Poppy Syrup", [e_sleep], [act("Sleep-Poppy Syrup", "save", "Drugged drink", consume=True, effects=[dict(_id=e_sleep["_id"], onSave=False)],
                                         save=dict(ability=["con"], dc=dict(calculation="", formula="13")), target=dict(affects=dict(type="creature", count="1")))],
     system={"uses": ONE_USE})
e_smoke = eff("In the smoke (heavily obscured)", [], transfer=False, seconds=60)
auto("Smoke-Eggs (3)", [], [act("Smoke-Eggs (3)", "utility", "Throw a smoke-egg", consume=True,
                                target=dict(template=dict(type="cube", size="10", units="ft")), range=dict(value="30", units="ft"),
                                duration=dict(value="1", units="minute"))], system={"uses": dict(max="3", spent=0, recovery=[], autoDestroy=True)})
json.dump(A, open(os.path.join(OUT, "automation.json"), "w", encoding="utf-8"), ensure_ascii=False)

# ------------------------------------------------------------------------------------ routes
R = lambda a, b, foot, mounted, kind, route, tables: dict(a=a, b=b, foot=foot, mounted=mounted, kind=kind, route=route, tables=tables)
INV = ["Road: the Invictian viae"]
HEL = ["Road: the Hellenorian lanes and the Sacred Way"]
ROY = ["Road: the Royal Road"]
TRE = ["Road: the Treaty Road"]
SEA = ["Open sea, CR 0 to 4", "Complications at sea"]
COAST = ["Coast and the Aeolus Reach, CR 0 to 4"]
routes = [
    R("Aeterna City", "Romulo City", 0.5, 0.25, "road", "Via Sacra Aeterna", INV),
    R("Aeterna City", "Anticata", 1, 0.7, "road", "Via Septentrionalis", INV),
    R("Anticata", "Aepistra City", 5, 3.5, "road", "Via Septentrionalis", INV),
    R("Aepistra City", "Ephelanum City", 5, 3.5, "road", "Aepistra to Ephelanum road", INV),
    R("Aeterna City", "Fucostia", 1, 1, "river", "River Tiberius", INV),
    R("Aeterna City", "the Ferraria fork", 4, 3, "road", "Via Ferraria", INV),
    R("the Ferraria fork", "the Iron Landing", 2, 1.5, "road", "Via Ferraria", INV + ["Forest: Foloicauria, CR 0 to 4"]),
    R("the Iron Landing", "Mavelon City", 0.5, 0.5, "river", "the strait barge", COAST),
    R("the Ferraria fork", "Duneforged Citadel", 17, 12, "road", "Via Ferraria (ore road)", INV + ["Mountains: Oros, Klynin and the Cloudspine, CR 5 to 10"]),
    R("Duneforged Citadel", "Kaelen's Pass", 4, 3, "road", "the Cloudspine ridge road", ["Mountains: Oros, Klynin and the Cloudspine, CR 5 to 10"]),
    R("Fucostia", "Napplesia", 3, 2, "road", "Via Litoranea", COAST),
    R("Fucostia", "Napplesia", 1, 1, "sea", "the Imperial sea lane", SEA),
    R("Napplesia", "the Iron Landing", 4, 3, "road", "Via Litoranea", COAST),
    R("Napplesia", "Mavelon City", 2, 2, "sea", "the Imperial sea lane", SEA),
    R("Mavelon City", "Corinth City", 3, 3, "sea", "the open lane", SEA),
    R("Mavelon City", "Zandar Isle", 2, 2, "sea", "the smugglers' lane", SEA),
    R("Zandar Isle", "Corinth City", 2, 2, "sea", "the smugglers' lane", SEA),
    R("Aepistra City", "Deiperduem City", 9.5, 7, "road", "the Treaty Road (west)", TRE),
    R("Hellarchon City", "Carianea", 1, 1, "sea", "the Long Lane", SEA),
    R("Carianea", "Corinth City", 1, 1, "sea", "the Long Lane", SEA),
    R("Corinth City", "Thessalonika City", 3, 3, "sea", "the Long Lane, through the Aeolus Reach", SEA + COAST),
    R("Hellarchon City", "Thessalonika City", 4, 4, "sea", "the Long Lane (direct)", SEA),
    R("Hellarchon City", "Helionyx", 2, 2, "sea", "the Southern Run", SEA),
    R("Hellarchon City", "Helionyx", 5, 3.5, "road", "the coast road", COAST),
    R("Helionyx", "Ephelanum City", 2, 2, "sea", "the Southern Run", SEA),
    R("Helionyx", "Ephelanum City", 4, 3, "road", "the salt country road", COAST),
    R("Corinth City", "Delphara", 3, 2, "road", "the Sacred Way", HEL),
    R("Corinth City", "Delphara", 1.5, 1.5, "sea", "the pilgrim landing", SEA),
    R("Corinth City", "Thebesieas", 2, 1.5, "road", "the Inland Road", HEL),
    R("Thebesieas", "Argotiko", 1.5, 1, "road", "the Inland Road", HEL),
    R("Argotiko", "Deiperduem City", 7, 5, "road", "the Inland Road", ["Plateau and qanat country, CR 0 to 4"] + TRE),
    R("Persemenid City", "Persevalis City", 1.5, 1, "road", "the Garden Road", ROY),
    R("Persemenid City", "Atarabad City", 5, 4, "road", "the Royal Road", ROY),
    R("Atarabad City", "Mithratal City", 3.75, 3, "road", "the Royal Road", ROY),
    R("Mithratal City", "Xerastri City", 11.25, 9, "road", "the Royal Road", ROY + ["Steppe: the Malaunian grass, CR 0 to 4"]),
    R("Atarabad City", "Deiperduem City", 12, 8, "road", "the Treaty Road (east)", TRE + ["Desert: Dasht-a Khaliq, CR 0 to 4"]),
]
json.dump(dict(routes=routes, relay=dict(note="Royal Road relay couriers cover a stage in about half a day."),
               modes={"foot": "On foot or with wagons", "mounted": "Mounted", "sea": "By sea and river (fixed)"}),
          open(os.path.join(OUT, "routes.json"), "w", encoding="utf-8"), ensure_ascii=False)

# ------------------------------------------------------------------------------------ bestiary
book = open(BOOK, encoding="utf-8").read()


def blob(i):
    m = re.search(r'<script type="application/json" id="%s">' % i, book)
    return json.loads(book[m.end():book.find("</script>", m.end())])


best = blob("bestiary-data")
adapt = blob("adapt-data")
SIZE = {"tiny": "tiny", "small": "sm", "medium": "med", "large": "lg", "huge": "huge", "gargantuan": "grg"}
ABL = ["str", "dex", "con", "int", "wis", "cha"]
SKILLS = {"acrobatics": "acr", "animal handling": "ani", "arcana": "arc", "athletics": "ath", "deception": "dec", "history": "his", "insight": "ins",
          "intimidation": "itm", "investigation": "inv", "medicine": "med", "nature": "nat", "perception": "prc", "performance": "prf",
          "persuasion": "per", "religion": "rel", "sleight of hand": "slt", "stealth": "ste", "survival": "sur"}
DMG = ["acid", "bludgeoning", "cold", "fire", "force", "lightning", "necrotic", "piercing", "poison", "psychic", "radiant", "slashing", "thunder"]
CONDS = ["blinded", "charmed", "deafened", "exhaustion", "frightened", "grappled", "incapacitated", "invisible", "paralyzed", "petrified", "poisoned", "prone", "restrained", "stunned", "unconscious"]


def cr_num(cr):
    cr = str(cr).strip()
    if "/" in cr:
        a, b = cr.split("/")
        return round(int(a) / int(b), 3)
    try:
        return float(cr)
    except ValueError:
        return 0


def prof(cr):
    return 2 if cr < 5 else 3 if cr < 9 else 4 if cr < 13 else 5 if cr < 17 else 6 if cr < 21 else 7 if cr < 25 else 8 if cr < 29 else 9


def md_html(t):
    t = html.escape(str(t or ""))
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![*\w])_(.+?)_(?!\w)", r"<em>\1</em>", t)
    return "<p>" + "</p><p>".join(p.replace("\n", "<br>") for p in re.split(r"\n{2,}", t)) + "</p>"


def movement(sp):
    out = {"walk": 0, "units": "ft", "hover": "hover" in (sp or "")}
    for part in (sp or "").split(","):
        m = re.search(r"(?:(burrow|climb|fly|swim)\s+)?(\d+)\s*ft", part.strip())
        if m:
            out[m.group(1) or "walk"] = int(m.group(2))
    return out


def senses(se):
    ranges = {}
    for k in ("darkvision", "blindsight", "tremorsense", "truesight"):
        m = re.search(k + r"\s+(\d+)", se or "")
        if m:
            ranges[k] = int(m.group(1))
    special = re.sub(r"(darkvision|blindsight|tremorsense|truesight)\s+\d+\s*ft\.?,?\s*|passive Perception \d+,?\s*", "", se or "").strip(" ,")
    return dict(ranges=ranges, units="ft", special=special)


def trait_set(text, vocab):
    words = re.findall(r"[a-z]+", (text or "").lower())
    vals = [w for w in vocab if w in words]
    custom = "" if all(w in vocab or w in ("and", "from", "nonmagical", "attacks", "that", "aren", "t", "silvered", "adamantine", "magical", "bludgeoning") for w in words) else text
    return dict(value=vals, custom=custom or "")


ATTACK = re.compile(r"(Melee|Ranged|Melee or Ranged) (Weapon|Spell) Attack:\s*\+(\d+) to hit,\s*(?:reach (\d+) ft\.)?(?:\s*or\s*)?(?:range (\d+)(?:/(\d+))? ft\.)?", re.I)
ATTACK24 = re.compile(r"(Melee|Ranged|Melee or Ranged) Attack Roll:\s*\+(\d+),\s*(?:reach (\d+) ft\.)?(?:\s*or\s*)?(?:range (\d+)(?:/(\d+))? ft\.)?", re.I)
DMG_PART = re.compile(r"\d+\s*\((\d+)d(\d+)\s*(?:([+\-])\s*(\d+))?\)\s*([a-z]+)\s+damage", re.I)
SAVE = re.compile(r"DC (\d+) (Strength|Dexterity|Constitution|Intelligence|Wisdom|Charisma) saving throw", re.I)


def damage_parts(text):
    parts = []
    for m in DMG_PART.finditer(text):
        typ = m.group(5).lower()
        if typ not in DMG:
            continue
        bonus = (("" if m.group(3) == "+" else "-") + m.group(4)) if m.group(4) else ""
        parts.append(dict(number=int(m.group(1)), denomination=int(m.group(2)), bonus=bonus, types=[typ]))
    return parts


def feature(actor_id, name, text, activation):
    item_id = fid("feat", actor_id, name, activation)
    system = dict(description=dict(value=md_html(text)), type=dict(value="monster", subtype=""), activities={})
    m = ATTACK.search(text) or ATTACK24.search(text)
    if m and activation != "passive":
        g = m.groups()
        if len(g) == 6:
            kind, _, bonus, reach, rng, long_ = g
        else:
            kind, bonus, reach, rng, long_ = g
        ranged = kind.lower().startswith("ranged")
        dmg = damage_parts(text.split("Hit:", 1)[-1])
        a = dict(_id=fid("act", item_id), type="attack", activation=dict(type=activation, value=1),
                 attack=dict(ability="none", bonus=str(bonus), flat=True, type=dict(value="ranged" if ranged else "melee", classification="weapon")),
                 damage=dict(includeBase=False, parts=dmg),
                 range=dict(value=str(rng or reach or 5), units="ft", special=f"long range {long_} ft" if long_ else ""),
                 target=dict(affects=dict(type="creature", count="1")))
        system["activities"][a["_id"]] = a
    else:
        s = SAVE.search(text)
        if s and activation != "passive":
            a = dict(_id=fid("act", item_id), type="save", activation=dict(type=activation, value=1),
                     save=dict(ability=[s.group(2)[:3].lower()], dc=dict(calculation="", formula=s.group(1))),
                     damage=dict(onSave="half" if "half as much" in text else "none", parts=damage_parts(text)))
            system["activities"][a["_id"]] = a
        elif activation != "passive":
            a = dict(_id=fid("act", item_id), type="utility", activation=dict(type=activation, value=1))
            system["activities"][a["_id"]] = a
    return dict(_id=item_id, name=name, type="feat", img="icons/svg/book.svg", system=system)


def actor(group, v, a):
    cr = cr_num(v.get("cr", 0))
    pb = prof(cr)
    aid = fid("actor", group["id"])
    abil = {k: dict(value=int(v["ab"][i]) if len(v.get("ab", [])) == 6 else 10, proficient=0) for i, k in enumerate(ABL)}
    for part in (v.get("sv") or "").split(","):
        m = re.match(r"\s*(Str|Dex|Con|Int|Wis|Cha)", part)
        if m:
            abil[m.group(1).lower()]["proficient"] = 1
    skills = {}
    for part in (v.get("sk") or "").split(","):
        m = re.match(r"\s*([A-Za-z ]+?)\s*\+(\d+)", part)
        if m and m.group(1).strip().lower() in SKILLS:
            key = SKILLS[m.group(1).strip().lower()]
            skills[key] = dict(value=1)
    items = []
    for key, act_type in (("tr", "passive"), ("A", "action"), ("B", "bonus"), ("R", "reaction"), ("L", "legendary")):
        for f in v.get(key) or []:
            if isinstance(f, list) and len(f) >= 2:
                items.append(feature(aid, str(f[0])[:120], str(f[1]), act_type))
    bio = []
    if a.get("as"):
        bio.append(f"<p><strong>In Asetheria:</strong> {html.escape(a['as'])}</p>")
    if a.get("local"):
        bio.append("<p><strong>Local names:</strong> " + "; ".join(f"{html.escape(k.title())}: <em>{html.escape(x)}</em>" for k, x in a["local"].items()) + "</p>")
    where = a.get("where") or group.get("home")
    if where:
        bio.append(f"<p><strong>Where:</strong> {html.escape(where)}</p>")
    for k in ("tagline", "reskin", "lore"):
        if a.get(k):
            bio.append(f"<p>{html.escape(a[k])}</p>")
    if a.get("hook"):
        bio.append(f"<p><strong>Hook (DM).</strong> {html.escape(a['hook'])}</p>")
    src = best["books"].get(v.get("b"), [v.get("b"), ""])
    bio.append(f"<p><em>Source: {html.escape(src[0])}{', ' + html.escape(src[1]) if len(src) > 1 and src[1] else ''}.</em></p>")
    t = str(v.get("t", "")).lower()
    return dict(
        _id=aid, name=group["n"], type="npc", img="icons/svg/mystery-man.svg",
        system=dict(
            abilities=abil,
            attributes=dict(ac=dict(flat=int(v.get("ac") or 10), calc="flat"),
                            hp=dict(value=int(v.get("hp") or 1), max=int(v.get("hp") or 1), formula=str(v.get("hd") or "")),
                            movement=movement(v.get("sp")), senses=senses(v.get("se"))),
            details=dict(cr=cr, alignment=str(v.get("al", "")), type=dict(value=t if t in ("aberration", "beast", "celestial", "construct", "dragon", "elemental", "fey", "fiend", "giant", "humanoid", "monstrosity", "ooze", "plant", "undead") else "custom", subtype="", custom="" if t else ""),
                         biography=dict(value="".join(bio))),
            traits=dict(size=SIZE.get(str(v.get("z", "medium")).lower(), "med"), languages=dict(value=[], custom=str(v.get("la") or "")),
                        di=trait_set(v.get("di"), DMG), dr=trait_set(v.get("dr"), DMG), dv=trait_set(v.get("dv"), DMG),
                        ci=dict(value=[c for c in CONDS if c in (v.get("ci") or "").lower()], custom="")),
            skills=skills,
            resources=dict(legact=dict(max=3, spent=0)) if v.get("L") else {},
        ),
        items=items,
        flags={"asetheria": {"bestiary": group["id"], "empires": group.get("emp", []), "home": group.get("home", ""), "cr": str(v.get("cr", ""))}},
        prototypeToken=dict(name=group["n"], actorLink=False, disposition=-1),
    )


actors = []
for g in best["groups"]:
    if not g["v"]:
        continue
    v = best["variants"][g["v"][0]]
    a = adapt["core"].get(g["id"]) or adapt["wikidot"].get(g["id"].replace("wiki-", "")) or adapt["unique"].get(g["id"]) or {}
    actors.append(actor(g, v, a))
CHUNK = 250
for i in range(0, len(actors), CHUNK):
    json.dump(actors[i:i + CHUNK], open(os.path.join(OUT, "bestiary", f"{i // CHUNK:03d}.json"), "w", encoding="utf-8"), ensure_ascii=False)
json.dump(dict(files=[f"{i // CHUNK:03d}.json" for i in range(0, len(actors), CHUNK)], count=len(actors)),
          open(os.path.join(OUT, "bestiary", "index.json"), "w", encoding="utf-8"))

print("merchants", len(merchants), "stock lines", sum(len(m["stock"]) for m in merchants.values()),
      "matched", sum(1 for m in merchants.values() for s in m["stock"] if s["id"]))
print("automated items", len(A), "routes", len(routes), "bestiary actors", len(actors),
      "with attacks", sum(1 for x in actors for it in x["items"] if any(a["type"] == "attack" for a in it["system"]["activities"].values())))
print("unresolved:", sorted(unresolved))
