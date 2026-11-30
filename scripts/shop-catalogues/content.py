"""Asetheria shop catalogues: tiers, commissions, house exclusives, legendary artisans,
empire-locked equipment and services. Base stock comes from base.json (parsed from the
D&D Shop Catalog v1.1 by jrobharing, r/DnD); everything here is written for Asetheria.

Item tuple fields (dicts): name, kind, base (SRD item to copy in Foundry, or None),
cost (gp, number), wt (lb), text (rules + one line of flavour).
kind: weapon | armor | shield | gear | tool | consumable | focus | clothing | jewelry | ammo | trinket
"""

EMPIRES = {
    "invicta": "Imperium Invicta",
    "hellenoria": "Hellenoria",
    "acheaoria": "Acheaoria",
}

LOCALES = [
    ("Limited", "a waystation, hamlet or caravan halt"),
    ("Rural", "a village or market town"),
    ("Urban", "a town or city"),
    ("Premium", "a great market: Aeterna, Romulo, Duneforged, Hellarchon, Corinth, Persemenid, Atarabad or Deiperduem"),
]

TIERS = [
    dict(n=1, name="Journeyman", local={"invicta": "Faber", "hellenoria": "Ergatēs", "acheaoria": "Kurtash"},
         where="Anywhere with a market: a sign over the door and a price board.",
         find="Ask anyone in the street.",
         sells="The standard stock below, at the posted price. Cheap and Expensive prices follow the merchant's mood and the town's luck.",
         caps=1),
    dict(n=2, name="Master", local={"invicta": "Magister (sealed)", "hellenoria": "Technitēs", "acheaoria": "Ustad"},
         where="Towns and cities. Sealed by a guild, collegium or bazaar warden; answers for the work in court.",
         find="The guild hall, the collegium register or the bazaar warden: a day of asking, or Intelligence (Investigation) DC 10.",
         sells="The full standard stock in any locale, never at the Cheap price, and commissions: custom work made to your order.",
         caps=2),
    dict(n=3, name="Grandmaster", local={"invicta": "Magister Collegii", "hellenoria": "Dēmiourgos", "acheaoria": "Mehtar"},
         where="Major cities only, and never on the street: inside a noble house, a faction, or behind a door you must be shown.",
         find="An introduction: a patron's letter, standing with the house or faction, or a favour done. Charisma (Persuasion) DC 15 with the right contact.",
         sells="House exclusives, custom-made by them and sold to no one else, and commissions in special materials. Standard stock at the Expensive price, always of the best quality.",
         caps=4),
    dict(n=4, name="Legendary", local={"invicta": "Opifex Maximus", "hellenoria": "Theios Technitēs", "acheaoria": "Hunar-Shah"},
         where="A handful alive on the continent, each one known by name. Kept by a great family, held by a faction, or living secluded.",
         find="A quest, not a question. They choose the client, take one commission at a time, and the price is never only gold.",
         sells="One commission at a time: a masterwork or a true magic item, to order.",
         caps=0),
]

FOUND = {"family": "Kept by a family", "faction": "Held by a faction", "secluded": "Living secluded"}

CATALOGUES = []


def cat(**kw):
    CATALOGUES.append(kw)


# ---------------------------------------------------------------------------- 1. SMITH
cat(
    slug="blacksmith-and-armoury", src="smith", title="Blacksmith & Armoury", profession="Smith",
    shop={"invicta": "fabrica", "hellenoria": "chalkeion", "acheaoria": "āhangar-khāneh"},
    intro="Iron is the Imperium's export, Hellenoria's grievance and Acheaoria's import. Since the peace, the legions are selling their kit to eat, so plain arms are cheap in the west and good ones are dear everywhere.",
    caps=(1000, 2000),
    commissions=[
        ("Fitted", "+20% of the base price · 1 week", "Armour made to your measure: donning and doffing take half the time. Anyone else must pay 25 gp to have it refitted."),
        ("Balanced", "+150 gp · 2 weeks", "A weapon balanced to your hand. Once per short rest, reroll an attack roll of 1 with it."),
        ("Lightened", "+50% of the base price · 2 weeks", "Half the weight. Armour keeps its Strength requirement."),
        ("Silvered", "+100 gp · 3 days", "Counts as silvered for overcoming resistance (one weapon, or 10 pieces of ammunition)."),
        ("Crested", "10 gp · 2 days", "Your device engraved or enamelled. Members of a house you are sworn to accept it as proof of who you are."),
    ],
    exclusives=[
        dict(house="Ember & Anvil", of="House Vulkrim", found="family", where="Duneforged Citadel, Middle District",
             note="The Vulkrim foundry arms the Duke's guard and sells to outsiders only on a guardsman's word.",
             items=[
                 dict(name="Vulkrim Guard-Plate", kind="armor", base="Plate Armor", cost=2400, wt=60,
                      text="Plate (AC 18). Geomantic-quenched: you have resistance to nonmagical fire damage while wearing it. The molten-hammer crest is on the gorget; removing it voids the guarantee."),
                 dict(name="Anvil-Struck Warhammer", kind="weapon", base="Warhammer", cost=450, wt=2,
                      text="Warhammer. On a critical hit, a creature in nonmagical metal armour has its AC reduced by 1 until the armour is repaired (a smith, 1 hour, 10 gp)."),
             ]),
        dict(house="The Bronze Brothers' Chalkeion", of="the Sacred Band of Thebesieas", found="faction", where="Thebesieas, beside the Cadmeia gate",
             note="Smiths who work only for the Sacred Band and its friends. Their iron is suspiciously cheap and nobody says why.",
             items=[
                 dict(name="Sacred Band Hoplon", kind="shield", base="Shield", cost=300, wt=8,
                      text="Shield (+2 AC). While an ally within 5 feet also carries a shield, you gain +1 AC."),
                 dict(name="Thebesieas Kopis", kind="weapon", base="Scimitar", cost=180, wt=3,
                      text="Scimitar, forward-curved. Against a creature that is mounted or prone, it deals an extra 1d4 slashing damage once per turn."),
             ]),
        dict(house="The Lane of Watered Steel", of="the arashshara of Atarabad's Steel Lane", found="faction", where="Atarabad, the Bazaar, Steel Lane gate",
             note="Forty families, one warden: Arashshara Bahar Fuladi, who decides which foreigner may buy a blade and at what price.",
             items=[
                 dict(name="Fuladh Shamshir", kind="weapon", base="Scimitar", cost=500, wt=3,
                      text="Scimitar of watered steel. It never dulls or breaks except by magic; you gain +1 to damage rolls with it against creatures in nonmagical metal armour."),
                 dict(name="Ten-Thousand Scale", kind="armor", base="Scale Mail", cost=900, wt=35,
                      text="Scale mail (AC 14 + Dex, max 2) with no Stealth disadvantage: the scales are sewn under silk. Worn by the royal guard; wearing it at court unbidden is a crime."),
             ]),
    ],
    legendary=[
        dict(name="Ferratus Vulkrim", title="Keeper of the Black Anvil", found="family", home="Duneforged Citadel, the Geomantic Foundries",
             text="The patrician who left politics for the forge. He works only at the Black Anvil and only for a cause he believes in; he has refused the Duke twice.",
             commission="Any +1 or +2 weapon or armour, or adamantine armour, made in a month. Price: the material cost plus a deed the Vulkrim name can be proud of.",
             rumour="They say the Black Anvil remembers every blade struck on it, and that Ferratus can hear them."),
        dict(name="Old Hephaistion of the Petrel Stacks", title="the Smith Who Was Thrown Down", found="secluded", home="the Petrel Stacks, Aeolus Reach",
             text="A lame Hellenorian bronze-master who left the Emberforge Collective forty years ago and lives on a sea-stack with a forge fed by a fumarole.",
             commission="Bronze that holds an enchantment: any uncommon or rare magic weapon or shield. He asks for a story of the gods that he has not heard.",
             rumour="Fishermen leave scrap at the foot of the stack. In a week it comes down as fish-hooks no shark can straighten."),
        dict(name="Ustad Mardonios Kaveh", title="Smith of the Immortals", found="faction", home="Persemenid, inside the Ten Thousand's barracks",
             text="Forges for the King of Kings' guard and no one else; legally he does not exist outside the walls.",
             commission="Armour of the Immortals (+1 scale or half plate that never rusts or tears). The price is a service to the Ten Thousand, and silence.",
             rumour="He works at night, they say, and the men he arms do not need to sleep."),
    ],
    locked={
        "invicta": [
            dict(name="Lorica Segmentata", kind="armor", base="Splint Armor", cost=300, wt=50,
                 text="Banded legionary armour, AC 17, Strength 15, Stealth disadvantage. It can be donned in 5 minutes with a second legionary's help. Sold only to men with a discharge diploma or a Legate's chit."),
            dict(name="Gladius", kind="weapon", base="Shortsword", cost=15, wt=2,
                 text="Shortsword. While you carry a scutum or another tower shield in your other hand, you have +1 to attack rolls with it."),
            dict(name="Scutum", kind="shield", base="Shield", cost=40, wt=15,
                 text="Tower shield (+2 AC). As a reaction when a ranged attack targets you, gain +2 AC against it (+4 total) until the start of your next turn; your speed is halved until then."),
            dict(name="Pilum", kind="weapon", base="Javelin", cost=3, wt=3,
                 text="Javelin. If it hits a creature carrying a shield, the shield gives no AC until the target uses an action to wrench the pilum free."),
        ],
        "hellenoria": [
            dict(name="Linothorax", kind="armor", base="Hide Armor", cost=60, wt=10,
                 text="Glued-linen cuirass, medium armour AC 13 + Dex (max 2), no Stealth disadvantage; it does not sink you when you swim."),
            dict(name="Dory", kind="weapon", base="Spear", cost=3, wt=4,
                 text="Spear with a butt-spike (sauroter): if you drop to 0 hit points, a dory planted in the ground keeps you standing upright and does not fall."),
            dict(name="Xiphos", kind="weapon", base="Shortsword", cost=12, wt=2,
                 text="Leaf-bladed shortsword. When you use your shield to take the Dodge action, you can still make one attack with the xiphos as a bonus action."),
            dict(name="Hoplon", kind="shield", base="Shield", cost=25, wt=12,
                 text="Bronze-faced shield (+2 AC). When a creature within 5 feet of you is hit, you can use your reaction to give it +1 AC against that attack."),
        ],
        "acheaoria": [
            dict(name="Akinakes", kind="weapon", base="Dagger", cost=6, wt=1,
                 text="Short straight sword worn on the right thigh. Finesse, light, 1d6 piercing (it counts as a dagger for every other purpose)."),
            dict(name="Sagaris", kind="weapon", base="Battleaxe", cost=14, wt=3,
                 text="Steppe battle-axe with a spike. Versatile (1d10); against a mounted creature, you have advantage on the first attack each turn."),
            dict(name="Spara", kind="shield", base="Shield", cost=6, wt=4,
                 text="Wicker shield (+1 AC) that can be planted as half cover for you and one ally as an action; archers fight behind a wall of them."),
            dict(name="Cataphract Scale", kind="armor", base="Half Plate Armor", cost=900, wt=45,
                 text="Half plate (AC 15 + Dex, max 2) with a matching horse trapper: a mount in the trapper gains +2 AC. Sold only to a zarate's riders."),
        ],
    },
    services=[
        ("Repair armour or a damaged weapon", 5, "per item, by evening"),
        ("Sharpen and oil (+1 to the next damage roll)", 1, "per weapon, while you wait"),
        ("Resize armour for a new wearer", 25, "2 days"),
        ("Shoe a horse", 2, "per horse"),
        ("Melt down and recast (your metal, our labour)", 10, "per pound of finished work"),
        ("Strongbox with a lock (Thieves' tools DC 15)", 30, "3 days"),
        ("Store arms under seal (no weapons in the city line)", 1, "per item per week"),
    ],
)

# ---------------------------------------------------------------------------- 2. FLETCHER
cat(
    slug="fletcher-and-bowyer", src="fletcher", title="Fletcher & Bowyer", profession="Bowyer",
    shop={"invicta": "arcuarius", "hellenoria": "toxopoios", "acheaoria": "kamāngar"},
    intro="The Imperium fights with the shield and despises the bow; Hellenoria hires Cretan-style archers by the season; Acheaoria rides and shoots, and its composite bows are the best on the continent.",
    caps=(500, 1000),
    commissions=[
        ("Draw-weighted", "+25 gp · 1 week", "A bow made to your strength: add your Strength modifier instead of Dexterity to damage (not to attack) if it is higher."),
        ("Matched arrows", "+5 gp per 20 · 2 days", "Arrows matched to one bow: +1 to the first ranged attack roll you make each combat with that bow."),
        ("Whistling heads", "+2 gp per 10 · 1 day", "The arrow screams in flight. Allies within 300 feet hear it; it is a signal, not a stealth weapon."),
        ("Silvered heads", "+10 gp per arrow · 2 days", "Counts as silvered."),
    ],
    exclusives=[
        dict(house="The Collegium of the Hunt at Nemibano", of="the grove-wardens of Nemibano", found="faction", where="Nemibano, below the grove",
             note="Bowyers to the Rex Nemorensis's wardens: yew from the sacred wood, cut only when a tree falls on its own.",
             items=[
                 dict(name="Fallen-Yew Longbow", kind="weapon", base="Longbow", cost=300, wt=2,
                      text="Longbow. Normal range 200 feet. Once per long rest, a beast you hit has disadvantage on its next attack roll: the grove remembers its own."),
                 dict(name="Stag-Horn Quiver", kind="gear", base=None, cost=60, wt=1,
                      text="Holds 30 arrows; you can draw and nock as part of moving, so you never need a free hand to draw."),
             ]),
        dict(house="The Archers' Stoa of Corinth", of="Nerissa Thalassine's trierarchs", found="faction", where="Corinth, the Lechaion harbour",
             note="Sea-archers who supply the marines on the Haulway corsairs; they sell to anyone who has sailed with the Queen.",
             items=[
                 dict(name="Marine's Recurve", kind="weapon", base="Shortbow", cost=180, wt=2,
                      text="Shortbow, oiled against salt: ignore disadvantage on ranged attacks from a pitching deck or in rain."),
                 dict(name="Fire-Arrows of the Haulway", kind="ammo", base="Arrows", cost=25, wt=1,
                      text="Ten pitch-headed arrows. On a hit, 1d4 fire damage and they set loose sail, thatch or dry rigging alight."),
             ]),
        dict(house="The Predator's Lodge", of="the Predator's Guild", found="faction", where="Xerastri, the Horse Fair",
             note="Kiga's hunters hold the culling rights on the plateau and make the bows that take them.",
             items=[
                 dict(name="Parthian Horn Bow", kind="weapon", base="Shortbow", cost=400, wt=2,
                      text="Composite bow, 1d8 piercing, range 120/480. You suffer no penalty for firing from a moving mount, and can fire behind you while riding away."),
                 dict(name="Kiga's Broadheads", kind="ammo", base="Arrows", cost=40, wt=1,
                      text="Twenty hunting heads: a beast hit by one loses 10 feet of speed until it rests."),
             ]),
    ],
    legendary=[
        dict(name="Roxana Surena's bowyer, Old Tiridat", title="the Bow-Mother of the Ravine", found="family", home="Xerastri, House Surena's horse-lines",
             text="Blind for twenty years; he still bends horn by touch. He makes one bow a year for House Surena.",
             commission="A +1 or +2 longbow or shortbow, or an oathbow. He asks for a horn from a beast the client killed alone.",
             rumour="The Warden of the Ravine draws a bow nobody else in the garrison can string."),
        dict(name="Ixion Keraunios", title="Wind-Seller of the Reach", found="secluded", home="the Wreckers' Beacon, Aeolus Reach",
             text="A storm sorcerer who sells winds to ships, and, to the right buyer, arrows that ride them.",
             commission="Arrows of slaying, or a bow that turns any arrow to lightning (a rare weapon). Paid in a favour on a day of his choosing.",
             rumour="Buy a fair wind from him and you have bought a foul one for someone else."),
    ],
    locked={
        "invicta": [
            dict(name="Manuballista", kind="weapon", base="Crossbow, Heavy", cost=75, wt=16,
                 text="Legion torsion crossbow, 1d12 piercing, range 120/400; loading, two-handed, heavy. Licensed to legion stores only."),
            dict(name="Plumbata (5)", kind="ammo", base="Darts", cost=3, wt=3,
                 text="Lead-weighted throwing darts carried inside a shield; 1d6 piercing, range 30/90."),
        ],
        "hellenoria": [
            dict(name="Toxon of the Reach", kind="weapon", base="Shortbow", cost=35, wt=2,
                 text="Recurved island bow: +20 feet to normal range when you shoot downwind or from height."),
            dict(name="Gastraphetes", kind="weapon", base="Crossbow, Light", cost=60, wt=6,
                 text="Belly-bow, 1d8 piercing, range 100/400; you can reload it while prone."),
        ],
        "acheaoria": [
            dict(name="Royal Composite Bow", kind="weapon", base="Longbow", cost=80, wt=3,
                 text="Horn-and-sinew bow, usable mounted without penalty; it can be strung and drawn in a cramped space."),
            dict(name="Kamān Thumb-Ring", kind="trinket", base=None, cost=15, wt=0,
                 text="Archer's ring of jade or bone: drawing an arrow does not use your free object interaction."),
        ],
    },
    services=[
        ("Restring a bow", 2, "while you wait"),
        ("Re-fletch 20 arrows", 5, "1 day"),
        ("Recover spent arrows (hire a boy)", 1, "per day"),
        ("Archery lessons (proficiency: 250 days)", 1, "per day"),
        ("Wax and case a bow against rain", 3, "per bow"),
    ],
)

# ---------------------------------------------------------------------------- 3. LEATHER
cat(
    slug="leatherworker", src="leather", title="Leatherworker", profession="Leatherworker",
    shop={"invicta": "coriarius", "hellenoria": "skytotomeion", "acheaoria": "charm-dooz"},
    intro="Tanneries stand downwind of every city wall. The Imperium buys leather by the legion; the Acheaorian saddle-makers buy it by the caravan; Hellenoria wears it as a sandal and a shield-strap.",
    caps=(500, 1000),
    commissions=[
        ("Waterproofed", "+5 gp · 2 days", "Bags, armour and boots keep their contents dry through rain, river and a dunking."),
        ("Hidden pocket", "+10 gp · 1 day", "A pocket a searcher misses unless they beat your Sleight of Hand (or a DC 15) with Investigation."),
        ("Tooled", "+15 gp · 3 days", "Patterned and dyed to your design; worth 25 gp more to a buyer."),
        ("Beast-hide armour", "the hide + 50 gp · 2 weeks", "Armour from the hide of a beast you killed: hide or leather armour that grants resistance to one damage type the beast resisted, against nonmagical sources."),
    ],
    exclusives=[
        dict(house="The Saddlers of the Via Ferraria", of="the Collegium of Saddlers, Mavelon", found="faction", where="Mavelon, the north road gate",
             note="They equip the legion's cavalry; their marks are stamped inside every saddle the army buys.",
             items=[
                 dict(name="Four-Horn Saddle", kind="gear", base=None, cost=120, wt=25,
                      text="Cavalry saddle without stirrups that grips the rider: you have advantage on checks and saves to stay mounted."),
                 dict(name="Legion Caligae", kind="clothing", base=None, cost=15, wt=2,
                      text="Hobnailed boots: a day's forced march adds no exhaustion if you pass the first save."),
             ]),
        dict(house="The Skytotomoi of the Argotiko Plain", of="the horse-clans of Argotiko", found="family", where="Argotiko, the summer horse-fair",
             note="Three families who make tack and armour for the League's cavalry and remember each customer's horse by name.",
             items=[
                 dict(name="Rider's Leather of Argotiko", kind="armor", base="Studded Leather Armor", cost=180, wt=13,
                      text="Studded leather (AC 12 + Dex) cut for the saddle: while mounted, you gain +1 AC."),
                 dict(name="Horse-Clan Halter", kind="gear", base=None, cost=40, wt=2,
                      text="A horse wearing it can be led by a stranger without a check, and will not bolt at fire or noise."),
             ]),
        dict(house="The Saddle-Lane of Persevalis", of="Arashshara Mahbanu Charmineh's workshop", found="family", where="Persevalis, the Bazaar",
             note="A workshop of women who stitch for the court: the arashshara reads each customer before she reads the hide.",
             items=[
                 dict(name="Wind-Tower Leathers", kind="armor", base="Leather Armor", cost=150, wt=8,
                      text="Leather armour (AC 11 + Dex), pierced and lined: you treat extreme heat as normal for exhaustion saves."),
                 dict(name="Courier's Satchel of Persevalis", kind="gear", base=None, cost=45, wt=2,
                      text="Holds what a backpack holds at half the weight; letters inside stay dry and sealed."),
             ]),
    ],
    legendary=[
        dict(name="Tomyra's hide-wife, Sauromat Ayana", title="the One Who Skins Dragons", found="secluded", home="the Malaunian Steppe, a moving camp",
             text="She has skinned a blue dragon and turned the hide into armour, and the steppe clans pay her in horses.",
             commission="Dragon-scale or other beast-hide armour (rare): bring the hide. Her price is a horse she approves of.",
             rumour="Follow the vultures east of Xerastri; when they land, she is there."),
        dict(name="Magister Cassius Scortea", title="Saddler to the Dominus Militum", found="family", home="Aeterna, the Palatine stables",
             text="Old Valerius Maximus will ride on no other saddle, and the Scortea family has made the general's tack for three generations.",
             commission="Saddle of the cavalier, boots of elvenkind or a cloak of protection in leather. The price is a letter from the Dominus Militum.",
             rumour="A Scortea saddle once carried a dead legate home across a battlefield, upright."),
    ],
    locked={
        "invicta": [
            dict(name="Subarmalis", kind="armor", base="Padded Armor", cost=12, wt=6,
                 text="Padded arming jacket worn under a lorica: wearing it under medium or heavy armour reduces bludgeoning damage from nonmagical attacks by 1."),
            dict(name="Legionary Sarcina", kind="gear", base=None, cost=8, wt=5,
                 text="Marching pole and pack: you can carry 50 lb more before you are encumbered when marching (not in combat)."),
        ],
        "hellenoria": [
            dict(name="Hoplite Greaves-Straps and Sandals", kind="clothing", base=None, cost=6, wt=2,
                 text="You ignore difficult terrain from loose stones and rocky slopes."),
            dict(name="Kalpis Waterskin of Goat Leather", kind="gear", base=None, cost=2, wt=4,
                 text="Holds a gallon; water inside stays cool for a day."),
        ],
        "acheaoria": [
            dict(name="Caravan Water-Bag (mashk)", kind="gear", base=None, cost=5, wt=5,
                 text="Holds 4 gallons; slung on a camel it counts as no load."),
            dict(name="Horse-Archer's Bow-Case (gorytos)", kind="gear", base=None, cost=20, wt=2,
                 text="Case for a strung bow and 30 arrows; drawing the bow from it is free."),
        ],
    },
    services=[
        ("Repair leather armour or a saddle", 3, "1 day"),
        ("Re-sole boots", 5, "sp, by evening"),
        ("Tan and cure a hide you bring", 2, "per hide, 1 week"),
        ("Make a scabbard or holster to measure", 4, "2 days"),
        ("Rush order (any job in half the time)", 0, "double the price"),
    ],
)

# ---------------------------------------------------------------------------- 4. TEMPLE
cat(
    slug="temple-and-faith-supplies", src="temple", title="Temple & Faith Supplies", profession="Priest",
    shop={"invicta": "aedes (temple shop)", "hellenoria": "hieron (sanctuary stall)", "acheaoria": "ātashkadeh (fire-temple)"},
    intro="Every god has a shop at the temple door. The Imperium's priests are magistrates and sell by the sacrifice; Hellenoria's sanctuaries sell by the vow; the Magi of Acheaoria keep the fire and sell nothing the fire has touched to an unbeliever.",
    caps=(375, 750),
    commissions=[
        ("Votive in your likeness", "5–50 gp · 1 week", "A clay, bronze or silver figure left at the altar. While it stands, once per long rest you can reroll a failed death saving throw."),
        ("Consecrated weapon", "+50 gp · 1 day and a vigil", "Counts as magical against fiends and undead for one month (renewable)."),
        ("Inscribed holy symbol", "+25 gp · 2 days", "Your god's words on your focus: +1 to spell save DC for one chosen cleric or paladin spell."),
    ],
    exclusives=[
        dict(house="The Temple of Juno Moneta's Assay", of="the priestesses of Juno, Aeterna", found="faction", where="Aeterna, the Arx",
             note="The quarterly Assay of the coin is held here; the priestesses also sell to those the goddess has seen keep an oath.",
             items=[
                 dict(name="Oath-Tablet of Juno", kind="trinket", base=None, cost=150, wt=1,
                      text="A wax tablet sealed before the goddess. A creature that breaks an oath sworn on it is cursed (disadvantage on Wisdom saves) for a month."),
                 dict(name="Moneta's Water", kind="consumable", base=None, cost=60, wt=1,
                      text="Holy water that also reveals debased coin: dipped silver that is short-weight turns black."),
             ]),
        dict(house="The Dream Dormitory of Delphara", of="the Hieromnemon's college", found="faction", where="Delphara, the Sacred Way",
             note="Pilgrims sleep in the dormitory and the priests read their dreams; the shop sells what the dreams prescribe.",
             items=[
                 dict(name="Incubation Ribbon", kind="trinket", base=None, cost=100, wt=0,
                      text="Sleep with it bound to your wrist: once, the DM answers one yes-or-no question about your own future in a dream."),
                 dict(name="Laurel of the Sacred Way", kind="consumable", base=None, cost=75, wt=0,
                      text="Chewed, it grants advantage on one Wisdom (Insight) check within the hour; three in a day cause a vision and the poisoned condition."),
             ]),
        dict(house="The Fire-Temple of Atarabad", of="the Magi under Mobad Atar-Farnbag", found="faction", where="Atarabad, the Fire-Temple",
             note="Only the faithful of the fire may buy; an outsider must first be washed and sworn, which takes three days.",
             items=[
                 dict(name="Ember of the Unextinguished Fire", kind="consumable", base=None, cost=200, wt=1,
                      text="A coal in a silver box that never goes out. As an action, touch it to a corpse: the corpse cannot rise as undead for a year."),
                 dict(name="Barsom Bundle", kind="focus", base=None, cost=50, wt=1,
                      text="Holy symbol of tamarisk twigs; once per long rest, add 1d4 to the healing of a spell you cast."),
             ]),
    ],
    legendary=[
        dict(name="Mobad Atar-Farnbag", title="First Flame of the Magi", found="faction", home="Atarabad, the Fire-Temple",
             text="The highest priest of the fire. He performs the Rite of Return himself, and only for those the fire judges.",
             commission="Resurrection, true resurrection or a restored soul. The price is the dead person's sins, confessed in full by someone who loved them, and a gift to the fire of 5,000 gp or more.",
             rumour="The fire has refused a satrap. It has never refused a beggar."),
        dict(name="The Exegete of Delphara", title="Lysandra Anthemis", found="faction", home="Delphara, the oracle's precinct",
             text="She interprets the oracle, and a few times a year she does more than interpret.",
             commission="Divination, commune, legend lore or a true answer from the oracle. The price is a service to the god, chosen by the god.",
             rumour="The Acheaorian treasury on the Sacred Way is the richest. The oracle is neutral. Both are true."),
        dict(name="Sylvia Nemorina", title="Mother of the Grove", found="secluded", home="Nemibano, the sacred wood",
             text="A druid who keeps the grove beside the Rex Nemorensis; she heals what the temples cannot and will not take coin.",
             commission="Reincarnate, greater restoration, or the curing of any disease or curse. The price is a year's service to the grove, or a branch from the golden bough.",
             rumour="Whoever breaks the bough must fight the king of the wood."),
    ],
    locked={
        "invicta": [
            dict(name="Lares Shrine (household gods)", kind="trinket", base=None, cost=25, wt=5,
                 text="A portable shrine. A household that keeps it lit gains advantage on saves against being frightened inside its own walls."),
            dict(name="Augur's Lituus", kind="focus", base=None, cost=40, wt=2,
                 text="Curved staff of the augurs: a holy symbol; while holding it you can cast augury once per long rest as a ritual only."),
        ],
        "hellenoria": [
            dict(name="Asklepian Snake-Staff", kind="focus", base=None, cost=45, wt=4,
                 text="A physician's staff and holy symbol; Wisdom (Medicine) checks you make while holding it have advantage."),
            dict(name="Orphic Gold Leaf", kind="trinket", base=None, cost=100, wt=0,
                 text="A gold tablet laid on the dead with instructions for the underworld: a creature buried with it cannot be questioned by speak with dead."),
        ],
        "acheaoria": [
            dict(name="Kusti Cord", kind="clothing", base=None, cost=10, wt=0,
                 text="Sacred cord of the faithful, tied three times daily. While you wear it, the Magi treat you as one of their own."),
            dict(name="Haoma Draught", kind="consumable", base=None, cost=75, wt=1,
                 text="Sacred drink: you gain 2d4 temporary hit points and advantage on saves against being charmed for 1 hour."),
        ],
    },
    services=[
        ("Cure wounds (1st level)", 10, "by an acolyte"),
        ("Lesser restoration (2nd)", 50, "by a priest"),
        ("Gentle repose (2nd)", 50, "per body"),
        ("Remove curse (3rd)", 100, "by a priest"),
        ("Revivify (3rd)", 400, "plus the 300 gp diamond"),
        ("Raise dead (5th)", 1000, "plus the 500 gp diamond; Tier III temples only"),
        ("Burial with rites", 5, "a common grave; 50 gp for a tomb niche"),
        ("Sanctuary (asylum at the altar)", 1, "per night, at the priests' discretion"),
        ("Sacrifice offered on your behalf", 2, "a dove; 10 gp a lamb; 100 gp an ox"),
    ],
)

# ---------------------------------------------------------------------------- 5. GENERAL STORE
cat(
    slug="general-store", src="general", title="General Store", profession="Merchant",
    shop={"invicta": "taberna", "hellenoria": "kapēleion", "acheaoria": "dokkān"},
    intro="Everything a household needs and something it does not. Prices are posted in three coinages wherever the Treaty Road runs.",
    caps=(375, 750),
    commissions=[
        ("Special order", "+10% · 1d4 weeks", "Anything from the standard catalogues of the other shops, brought in by the next caravan."),
        ("Bulk contract", "−10% · by arrangement", "Supplies for a company of 10 or more for a month, delivered."),
    ],
    exclusives=[
        dict(house="The Chyrsus Syndicate counting-store", of="the Chyrsus Syndicate", found="faction", where="Deiperduem, the Treaty Road gate",
             note="The cartel's own store sells to members and to anyone they owe; everyone else pays the toll first.",
             items=[
                 dict(name="Syndicate Toll-Token", kind="trinket", base=None, cost=50, wt=0,
                      text="Bronze token: pass any Chyrsus toll on the Treaty Road free for a year."),
                 dict(name="Three-Coin Purse", kind="gear", base=None, cost=25, wt=0,
                      text="Purse with three pockets and a scale-pin: you always know a coin's true weight; you cannot be short-changed."),
             ]),
        dict(house="The Gilded Horizon Factory", of="the Caravan of the Gilded Horizon", found="faction", where="Romulo, the guild square",
             note="Mercury's caravan company sells what it carries before it reaches the market, to those who ride with it.",
             items=[
                 dict(name="Caravan Pass of the Gilded Horizon", kind="trinket", base=None, cost=100, wt=0,
                      text="A seat on the Treaty Road caravan (three times a week) and its guards' protection, for a year."),
                 dict(name="Mercury's Measure", kind="tool", base=None, cost=40, wt=2,
                      text="Folding merchant's scale: advantage on checks to appraise trade goods and detect false weights."),
             ]),
        dict(house="The Wheelwalkers' Wagon", of="the Wheelwalkers", found="family", where="wherever the wagon has stopped (Royal Road)",
             note="Road-folk related to everyone; the wagon's owner changes, the stock does not.",
             items=[
                 dict(name="Wheelwalker's Road-Kit", kind="gear", base=None, cost=30, wt=15,
                      text="Axle grease, spare spokes, a jack and a blessing of Jauhar: repair a broken wagon wheel in 10 minutes."),
                 dict(name="Kinship Knot", kind="trinket", base=None, cost=20, wt=0,
                      text="Wear it and any Wheelwalker will feed you for a night and tell you the road ahead."),
             ]),
    ],
    legendary=[
        dict(name="Lady Isolde Merca", title="of the Mithril Reserve", found="family", home="Duneforged Citadel, the Duke's household",
             text="The banking house's eyes in the Duke's palace; she does not keep a shop, but every Reserve branch obeys her letters.",
             commission="A Mithril Reserve letter of credit for any sum, honoured in every major city; or a sealed vault for anything. The price is a share in what the money buys.",
             rumour="The Reserve is discounting debased Invictian silver. Ask her why."),
        dict(name="Arashshara Shahdokht Abrisham", title="Keeper of the City Weights", found="faction", home="Atarabad, the weigh-house",
             text="The woman who keeps Atarabad's weights decides what anything on the Royal Road is worth.",
             commission="Anything that has ever crossed the Royal Road, found and bought for you within a season. The price is a debt she may call.",
             rumour="The weights in her house are the ones the King of Kings' treasury is checked against."),
    ],
    locked={
        "invicta": [
            dict(name="Annona Tessera", kind="trinket", base=None, cost=0, wt=0,
                 text="Grain-dole token of a citizen of Aeterna: 1 day's rations a day from the public granaries. Not for sale; traded illegally at 5 gp."),
            dict(name="Amphora of Posca", kind="consumable", base=None, cost=1, wt=10,
                 text="Soldiers' sour wine and water, 10 days' drink; drinking it counts as water and wards off camp fever (advantage on saves against disease from bad water)."),
        ],
        "hellenoria": [
            dict(name="Ostrakon Board", kind="gear", base=None, cost=1, wt=1,
                 text="A whitened board and a bag of potsherds: the League's way to vote, list a debt or post a notice."),
            dict(name="Olive Oil of the Theoric Fund", kind="consumable", base=None, cost=2, wt=4,
                 text="Festival oil (a gallon) distributed to citizens; lamp fuel for a month, or a slick 10 feet square."),
        ],
        "acheaoria": [
            dict(name="Royal Road Post-Token", kind="trinket", base=None, cost=25, wt=0,
                 text="Clay token sealed by a satrap: a fresh horse and a meal at every post-station on the Royal Road."),
            dict(name="Qanat-Cooled Jar", kind="gear", base=None, cost=3, wt=6,
                 text="Porous clay jar that keeps water cold and sweet for a week, even in the Dasht-a Khaliq."),
        ],
    },
    services=[
        ("Delivery within the city", 1, "sp per load; 1 gp to the next town"),
        ("Store goods in the back room", 1, "sp per crate per week"),
        ("Write a letter for you", 2, "sp; 1 gp in three scripts"),
        ("Exchange coin (denarii, drachmas, darics)", 0, "5% of the sum"),
        ("Mithril Reserve note cashed", 0, "2% of the sum, Tier II stores only"),
        ("Hire a porter", 2, "sp per day"),
    ],
)

# ---------------------------------------------------------------------------- 6. OUTFITTER
cat(
    slug="adventuring-supplies", src="outfitter", title="Adventuring Supplies", profession="Outfitter",
    shop={"invicta": "mercator viae", "hellenoria": "emporos", "acheaoria": "kārvānsarā store"},
    intro="Sold at caravanserais, harbour gates and the last town before the mountains. Two specialist counters follow the main stock: the harbour counter (waterside) and the magical counter.",
    themes=[("outfitter:waterside", "The harbour counter (waterside)"), ("outfitter:magical", "The magical counter")],
    caps=(750, 1500),
    commissions=[
        ("Expedition kit", "+15% · 3 days", "Everything for a party of up to 6 for a named journey, packed and loaded, with a list of what was packed."),
        ("Copied route map", "5–50 gp · 1 day", "A map of a known route copied from the house book; advantage on navigation along it."),
    ],
    exclusives=[
        dict(house="The Via Ferraria Waystation Store", of="the Duneforged mule-guild", found="faction", where="the foot of the Cloudspine Ridge",
             note="The last store before the Citadel; the mule-guild sells to anyone, but its guides only to those vouched for.",
             items=[
                 dict(name="Cloudspine Rope", kind="gear", base="Rope, Silk (50 feet)", cost=40, wt=4,
                      text="50 feet of mule-hair and silk that does not freeze: +2 to checks to climb using it."),
                 dict(name="Snow-Ghost Lantern", kind="gear", base="Lantern, Hooded", cost=60, wt=2,
                      text="Hooded lantern whose glass is ground against glare; its light cannot be seen beyond its dim radius."),
             ]),
        dict(house="The Helionyx Shipchandlery", of="the Prytanis's licensed chandlers", found="faction", where="Helionyx, the lime-white harbour",
             note="Opens only on trading days the College permits.",
             items=[
                 dict(name="Nereid's Veil Fog-Horn", kind="gear", base="Horn", cost=30, wt=2,
                      text="Heard 2 miles over water; ships in the Veil answer it by custom."),
                 dict(name="Cork Life-Vest", kind="gear", base=None, cost=15, wt=4,
                      text="You cannot sink while wearing it; your swimming speed is halved."),
             ]),
        dict(house="The Caravanserai of Suren-Pahlav", of="House Suren-Pahlav", found="family", where="Atarabad, the Wind-Tower Quarter",
             note="The caravan zarate sells to its own drivers first, and to strangers at the second bell.",
             items=[
                 dict(name="Dasht Desert Kit", kind="gear", base=None, cost=50, wt=20,
                      text="Veils, a sun-tent, salt and two water-bags: advantage on saves against heat exhaustion in the desert."),
                 dict(name="Star-Compass of the Caravans", kind="tool", base="Navigator's Tools", cost=150, wt=2,
                      text="Navigator's tools: you cannot become lost at night under open sky."),
             ]),
    ],
    legendary=[
        dict(name="Ixion Keraunios", title="Wind-Seller of the Reach", found="secluded", home="the Wreckers' Beacon, Aeolus Reach",
             text="He sells winds knotted in a cord: untie one knot for a breeze, two for a gale, three for a storm.",
             commission="A wind-knot cord (one use each: favourable winds for a voyage, or control weather for an hour). From 500 gp a knot, and a favour.",
             rumour="He has sold the same wind to two fleets."),
        dict(name="The Last Guide of the Kaspiran", title="Old Dariush Namaki", found="secluded", home="a salt-house on the shrinking Kaspiran Seas",
             text="The only man alive who has crossed the dry bed of the Kaspiran and come back.",
             commission="A guided crossing of any desert or salt-waste, or the route to a lost place. The price is to carry his son's ashes to wherever you are going.",
             rumour="The salt keeps what it takes."),
    ],
    locked={
        "invicta": [
            dict(name="Dolabra", kind="tool", base=None, cost=8, wt=5,
                 text="Legion pick-axe: dig a 5-foot trench or fortify a camp in half the time."),
            dict(name="Itinerarium of the Via Septentrionalis", kind="gear", base=None, cost=15, wt=1,
                 text="Road list of every station, distance and inn: advantage on checks to plan or forage along Invictian roads."),
        ],
        "hellenoria": [
            dict(name="Periplus of the Long Lane", kind="gear", base=None, cost=25, wt=1,
                 text="Pilot's book of the sea lanes: +2 to navigation and to finding harbour along Hellenorian coasts."),
            dict(name="Diving Stone of the Sponge-Divers", kind="gear", base=None, cost=10, wt=15,
                 text="Hold it and dive: you descend 60 feet per round and can hold your breath for 1 minute longer."),
        ],
        "acheaoria": [
            dict(name="Qanat Rope-Ladder", kind="gear", base=None, cost=12, wt=8,
                 text="60-foot ladder of palm-fibre with a cross-bar for qanat shafts; climbing it costs no extra movement."),
            dict(name="Royal Road Itinerary", kind="gear", base=None, cost=20, wt=1,
                 text="Clay tablets listing post-stations and wells: you always know the nearest water within a day on the Royal Road."),
        ],
    },
    services=[
        ("Hire a local guide", 2, "per day (5 gp in the wilds)"),
        ("Hire a mule and driver", 5, "sp per day"),
        ("Pack and load an expedition", 5, "per party"),
        ("Recover gear left at a waystation", 1, "per item per week held"),
        ("Passage on a coaster (waterside)", 5, "sp per day of sailing"),
        ("Recharge a common arcane focus (magical)", 10, "the magical counter only"),
    ],
)

# ---------------------------------------------------------------------------- 7. SHADY DEALER
cat(
    slug="shady-dealer", src="shady", title="Shady Dealer", profession="Fence",
    shop={"invicta": "the back room of a popina", "hellenoria": "a stall in the night agora", "acheaoria": "the second door of a teahouse"},
    intro="Not a shop: a person who knows a person. Ask the wrong one and the Vigiles, the Scythian archers or the King's Eyes and Ears hear about it.",
    caps=(750, 1500),
    commissions=[
        ("Forged document", "25–500 gp · 1d6 days", "A pass, diploma or seal; the forger's Forgery check is +5 (Tier II) or +8 (Tier III) against an Investigation check to spot it."),
        ("Lock or trap made to order", "50 gp · 1 week", "Thieves' tools DC 20 to pick, or a needle trap (1 piercing + basic poison)."),
        ("Poison to order", "100–1,000 gp · 1d4 days", "Any poison in the SRD by its price, Tier III only, and only to a vouched buyer."),
    ],
    exclusives=[
        dict(house="The Tenebral Covenant", of="the Tenebral Covenant", found="faction", where="Aeterna, the Subura (ask the undertakers)",
             note="The thieves' guild sells only to members and to people who have done it a favour.",
             items=[
                 dict(name="Covenant Picks", kind="tool", base="Thieves' Tools", cost=150, wt=1,
                      text="Thieves' tools of meteor-iron: +2 to checks to pick locks."),
                 dict(name="Shadow-Ink Letter", kind="consumable", base=None, cost=60, wt=0,
                      text="Ink visible only by candle-smoke; the letter reads as blank parchment to anyone else."),
             ]),
        dict(house="The Prismatic Shroud", of="the Prismatic Shroud", found="faction", where="Corinth, the night side of the Haulway",
             note="Illusionists and con artists; their shop has a different face every time.",
             items=[
                 dict(name="Mask of a Hundred Neighbours", kind="clothing", base=None, cost=250, wt=1,
                      text="Disguise kit and mask: you have advantage on checks to pass as a local of any Hellenorian city."),
                 dict(name="Smoke-Eggs (3)", kind="consumable", base=None, cost=45, wt=1,
                      text="Thrown, each fills a 10-foot cube with smoke (heavily obscured) for 1 minute."),
             ]),
        dict(house="The Veilborn Syndicate", of="the Veilborn Syndicate", found="faction", where="Persemenid, the Sleeve Bazaar (the robe-lenders know)",
             note="The tolerated guild never sells anything worth suppressing it for. That is the joke; their best goods are very good.",
             items=[
                 dict(name="Lotha's Veil", kind="clothing", base=None, cost=200, wt=1,
                      text="A grey head-veil: while you stand still in dim light, you have advantage on Dexterity (Stealth) checks."),
                 dict(name="Satrap's Seal (blank)", kind="trinket", base=None, cost=300, wt=0,
                      text="A genuine blank satrapal seal. Anything sealed with it passes every gate in one satrapy for a month, until the theft is noticed."),
             ]),
    ],
    legendary=[
        dict(name="Bagoas the Nameless", title="of the creed", found="faction", home="Persemenid, the Court of Vipers",
             text="The creed's master does not sell. He accepts commissions, and only through a sealed letter left at a shrine of Lotha.",
             commission="An assassination, a disappearance or a stolen secret from any court. The price is a name the creed may call on later.",
             rumour="Nobody has seen his face twice."),
        dict(name="Tertia Vespillo", title="the Undertaker of the Subura", found="faction", home="Aeterna, the Subura, a funeral-guild yard",
             text="She buries the Subura's poor for the Tenebral Covenant's burial club, and moves what the dead are carried out with. The most patient fence in the capital.",
             commission="Anything stolen in the Imperium, found and bought back within a month; or any document, forged to perfection. The price is a quarter of its worth and a funeral paid for in advance.",
             rumour="The Vigiles buy their stolen evidence back from her."),
    ],
    locked={
        "invicta": [
            dict(name="Forged Discharge Diploma", kind="trinket", base=None, cost=80, wt=0,
                 text="A bronze diploma of honourable discharge: buy legion equipment and claim veterans' privileges, until someone checks the legion's register."),
        ],
        "hellenoria": [
            dict(name="Hellenic Fire (stolen, one flask)", kind="consumable", base="Alchemist's Fire", cost=500, wt=1,
                 text="State secret: as alchemist's fire, but 3d6 fire, and water does not put it out. Possession is death in Hellenoria."),
        ],
        "acheaoria": [
            dict(name="Viper-Court Poison Ring", kind="jewelry", base=None, cost=150, wt=0,
                 text="Hollow ring with a single dose of basic poison; tip it into a cup as a bonus action (Sleight of Hand contested by Perception)."),
        ],
    },
    services=[
        ("Fence stolen goods", 0, "they pay a quarter to half the value"),
        ("Safehouse for a night, no questions", 5, "per person"),
        ("Find out who is asking about you", 25, "1 day"),
        ("Smuggle a person out of the city", 50, "through Zandar Isle: 200 gp"),
        ("Forge a travel pass", 25, "1 day; +25 gp per seal"),
    ],
)

# ---------------------------------------------------------------------------- 8. ART AND GAMES
cat(
    slug="art-and-games", src="art", title="Art, Music & Games", profession="Artist",
    shop={"invicta": "officina of the collegium", "hellenoria": "workshop by the theatre", "acheaoria": "the musicians' lane"},
    intro="Instruments, paints and gaming sets. In Acheaoria a Melodic Circle poet may sing what a courtier may not say; in Hellenoria the theatre is a civic duty; in the Imperium the games are politics.",
    caps=(375, 750),
    commissions=[
        ("Instrument made to your hand", "+50% · 2 weeks", "+1 to Performance checks made with it."),
        ("Portrait or bust", "25–500 gp · 1d4 weeks", "A likeness for a patron, a shrine or a lover. Bards and nobles judge your standing by who made it."),
        ("Marked deck or loaded dice", "+20 gp · 1 day", "Advantage on gaming-set checks to cheat; a DC 15 Investigation reveals it."),
    ],
    exclusives=[
        dict(house="The College of the Starlit Lute", of="the College of the Starlit Lute", found="faction", where="Falecosa, in the orchards",
             note="Pomona's bards keep the countryside's memory in song; they sell their lutes only to members and their students.",
             items=[
                 dict(name="Orchard Lute", kind="tool", base="Lute", cost=250, wt=2,
                      text="Lute: once per long rest, a performance of an hour gives a group of up to 6 the benefit of a short rest's hit dice spent at +1 each."),
                 dict(name="Harvest Songbook", kind="gear", base=None, cost=40, wt=1,
                      text="Learn the songs (a week) and gain advantage on checks to win the trust of Invictian farmers."),
             ]),
        dict(house="The Theatre Workshop of Hellarchon", of="the chorēgoi of the Dionysia", found="faction", where="Hellarchon, behind the theatre",
             note="The workshop that builds masks and machines for the festival plays.",
             items=[
                 dict(name="Tragic Mask", kind="clothing", base=None, cost=120, wt=1,
                      text="Wearing it, your voice carries to 300 feet and you have advantage on Performance checks to move an audience to tears."),
                 dict(name="Theatre Crane-Harness", kind="gear", base=None, cost=200, wt=30,
                      text="The deus ex machina: with a crew of two, lift a creature 30 feet and swing it 20."),
             ]),
        dict(house="The Melodic Circle's Instrument-House", of="the Melodic Circle", found="faction", where="Persevalis, the musicians' lane",
             note="Shirin Navaz's Circle: court musicians with the licence to criticise a satrap in verse.",
             items=[
                 dict(name="Barbat of the Circle", kind="tool", base="Lute", cost=300, wt=2,
                      text="Short-necked lute: once per long rest, a satire sung with it gives you advantage on a Charisma check against a noble and immunity to arrest for it until dawn."),
                 dict(name="Chess Set of the King's Garden", kind="tool", base=None, cost=150, wt=4,
                      text="Shatranj in ivory and lapis: advantage on checks to win a game, and nobles of Acheaoria will receive a player who brings one."),
             ]),
    ],
    legendary=[
        dict(name="Shirin Navaz", title="First Voice of the Melodic Circle", found="faction", home="Persevalis",
             text="The greatest singer in Acheaoria; her instruments are made by her own hand and given, never sold.",
             commission="An instrument of the bards (rare) or a song that will move a court. The price: a true story she can sing.",
             rumour="A satrap once tried to have her silenced. He is now remembered only in her verse."),
        dict(name="Pheidiades the Younger", title="Sculptor of the Unseen Emperor", found="secluded", home="a quarry on Olympus's lower slopes",
             text="He carved the last public statue of Emperor Thalorion IV and has not come down since.",
             commission="A statue that moves (a figurine of wondrous power or a guardian). The price is the truth about the Emperor, if you know it.",
             rumour="He says the face he carved does not match the voice."),
    ],
    locked={
        "invicta": [
            dict(name="Latrunculi Board", kind="tool", base="Dice Set", cost=3, wt=2,
                 text="The legions' war-game: proficiency with it gives advantage on one check per week to win a soldier's trust."),
            dict(name="Cornu", kind="tool", base="Horn", cost=15, wt=6,
                 text="Legion horn: heard 1 mile in battle; soldiers within hearing have advantage on saves against being frightened."),
        ],
        "hellenoria": [
            dict(name="Aulos", kind="tool", base="Flute", cost=8, wt=1,
                 text="Double pipe of the festivals and the battle-march: allies who march to it move 10% further in a day."),
            dict(name="Kottabos Stand", kind="gear", base=None, cost=5, wt=6,
                 text="Symposium game of flicked wine. Win a round (Dexterity DC 12) and the host owes you a toast and a favour."),
        ],
        "acheaoria": [
            dict(name="Nard Set (backgammon)", kind="tool", base="Dice Set", cost=5, wt=2,
                 text="Gaming set of the caravanserais: wagers made on it are binding under bazaar law."),
            dict(name="Kamancheh", kind="tool", base="Viol", cost=30, wt=3,
                 text="Spike fiddle: a performance with it in a court counts as a petition the satrap must hear."),
        ],
    },
    services=[
        ("Musician for an evening", 2, "per player; 10 gp for a Circle singer"),
        ("Lessons (instrument proficiency: 250 days)", 1, "per day"),
        ("Paint a shield, sign or banner", 5, "per piece"),
        ("Tune and repair an instrument", 1, "while you wait"),
        ("Copy a song or play", 5, "per scroll"),
    ],
)

# ---------------------------------------------------------------------------- 9. TAILOR
cat(
    slug="tailor-and-textiles", src="tailor", title="Tailor & Textiles", profession="Tailor",
    shop={"invicta": "vestiarius", "hellenoria": "hyphantēs", "acheaoria": "the weavers' workshop"},
    intro="What you wear says who you are and who may arrest you. Purple is the Imperium's, saffron the Hellenorian bride's, and Acheaorian patterns record more than designs.",
    caps=(375, 750),
    commissions=[
        ("Made to measure", "+50% · 1 week", "Fine clothes cut for you: advantage on your first Persuasion check at a formal occasion."),
        ("Hidden lining", "+15 gp · 2 days", "A garment with a concealed pocket or a blade-sheath: hidden as a hidden pocket (Investigation DC 15)."),
        ("Livery", "10 gp per suit · 1 week", "Servants' or soldiers' livery in your colours."),
    ],
    exclusives=[
        dict(house="The Matriarch's Loom of Bonds", of="the Matriarch's Loom", found="family", where="Thessalonika, a house without a sign",
             note="A family society of weavers whose matriarchs weave kinship into cloth.",
             items=[
                 dict(name="Kin-Woven Cloak", kind="clothing", base=None, cost=300, wt=3,
                      text="Woven with a family's thread: once per long rest, when a creature of that family within 30 feet is hit, you can swap places with it as a reaction."),
                 dict(name="Bridal Saffron Veil", kind="clothing", base=None, cost=90, wt=0,
                      text="A wearer cannot be lawfully refused hospitality in any Hellenorian house for the three days of a wedding."),
             ]),
        dict(house="The Robe-Lenders of the Sleeve Bazaar", of="Arashshara Gordiyeh Jamehdar", found="family", where="Persemenid, the Sleeve Bazaar",
             note="She lends robes of honour to men going to court, and remembers who returned them stained.",
             items=[
                 dict(name="Robe of Honour (lent)", kind="clothing", base=None, cost=50, wt=4,
                      text="Hire per day. Admitted to any satrapal audience in it; return it unworn by blood or forfeit 500 gp."),
                 dict(name="Coded-Pattern Sash", kind="clothing", base=None, cost=120, wt=0,
                      text="A sash whose weave carries a message only an arashshara workshop can read."),
             ]),
        dict(house="The Dyers of the Murex", of="House Calpurnia's dye-works", found="family", where="Fucostia, the river mouth",
             note="The patrician remnant still owns the purple, by right older than the Imperium.",
             items=[
                 dict(name="Tyrian Stole", kind="clothing", base=None, cost=500, wt=1,
                      text="True purple: worn by a senator, it grants advantage on Persuasion with Invictian officials. Worn by anyone else, it is a crime."),
                 dict(name="Fuller's Whitened Toga", kind="clothing", base=None, cost=30, wt=6,
                      text="A candidate's toga: advantage on Persuasion with voters in an Invictian election."),
             ]),
    ],
    legendary=[
        dict(name="The Weaver of Persevalis", title="Arashshara Roudabeh", found="faction", home="Persevalis, the garden workshops",
             text="She weaves the coded patterns that record the satrapy's secrets. Her carpets have been known to fly.",
             commission="A carpet of flying, a cloak of displacement or a robe of useful items. The price: a secret worth weaving into a carpet.",
             rumour="Every carpet in the King of Kings' audience hall was woven in her workshop, and every one is a report."),
        dict(name="Lady Helena Caesar's seamstress", title="Mother Tessaly", found="family", home="Duneforged Citadel, the Helm",
             text="She dresses House Caerthain for every state occasion, and a Caesar has never been assassinated in her cloth.",
             commission="A cloak of protection, a mantle of spell resistance or clothes that turn a blade (+1 AC as armour). The price is her family's freedom from the Duke's levy.",
             rumour="She sews a word into each hem. Nobody knows which."),
    ],
    locked={
        "invicta": [
            dict(name="Toga Praetexta", kind="clothing", base="Clothes, Fine", cost=40, wt=6,
                 text="Purple-bordered magistrate's toga. Only a sitting magistrate may wear it; it grants the right to be heard in any Invictian court."),
            dict(name="Military Sagum", kind="clothing", base=None, cost=3, wt=4,
                 text="Heavy wool cloak, also a blanket; you have advantage on saves against extreme cold."),
        ],
        "hellenoria": [
            dict(name="Chlamys of the Ephebes", kind="clothing", base=None, cost=5, wt=2,
                 text="Short cloak: wrapped on the arm, it gives +1 AC when you fight with no shield."),
            dict(name="Himation of the Assembly", kind="clothing", base="Clothes, Fine", cost=20, wt=4,
                 text="Citizen's mantle: worn properly, it marks you as a citizen; anyone may challenge you to prove it."),
        ],
        "acheaoria": [
            dict(name="Kandys", kind="clothing", base="Clothes, Fine", cost=35, wt=4,
                 text="Sleeved court coat worn over the shoulders. At court, wearing the sleeves empty shows you carry no weapon."),
            dict(name="Desert Keffiyeh and Veil", kind="clothing", base=None, cost=2, wt=1,
                 text="Advantage on saves against sandstorms and blinding sand."),
        ],
    },
    services=[
        ("Mend and clean clothes", 1, "sp per garment"),
        ("Dye a garment", 2, "sp; 50 gp for purple, where lawful"),
        ("Alter clothing to a new wearer", 1, "per garment"),
        ("Fit a disguise to a description", 10, "1 day"),
        ("Weave a cloth to a pattern", 5, "per yard"),
    ],
)

# ---------------------------------------------------------------------------- 10. JEWELLER
cat(
    slug="jeweller-and-stonecutter", src="jeweler", title="Jeweller & Stonecutter", profession="Jeweller",
    shop={"invicta": "aurifex", "hellenoria": "lithourgeion", "acheaoria": "zargar-khāneh"},
    intro="Portable wealth: the only fortune a satrapy in revolt cannot seize. Jewellers also cut the gems that spells consume, and arcanaite, the stone that will not settle on one colour.",
    caps=(1000, 2000),
    commissions=[
        ("Signet carved to your device", "25 gp · 1 week", "A seal that is legal proof of your hand in any court."),
        ("Gem cut for a spell", "the gem's value + 10% · 3 days", "A diamond, ruby or pearl cut to the size a spell consumes."),
        ("Hidden compartment", "+30 gp · 2 days", "A ring or pendant that holds a dose, a note or a key."),
    ],
    exclusives=[
        dict(house="The Gilded Vault", of="the Gilded Vault guild", found="faction", where="Atarabad, the weigh-house",
             note="The gem merchants' guild that even the Veilborn Syndicate will not touch.",
             items=[
                 dict(name="Vault-Sealed Gem Purse", kind="gear", base=None, cost=200, wt=0,
                      text="A purse of 10 gems sealed by the guild: any branch of the Gilded Vault buys them back at full value, no questions."),
                 dict(name="Lapis of the King's Garden", kind="jewelry", base=None, cost=250, wt=0,
                      text="Ring with royal lapis: an Acheaorian noble treats the wearer as a guest of rank."),
             ]),
        dict(house="The Arcanaite Cutters of the Mithril Reserve", of="Clan Ironhand", found="family", where="Duneforged Citadel, the vault levels",
             note="The Ironhand dwarves cut what the Reserve holds. They do not sell to people; they sell to accounts.",
             items=[
                 dict(name="Arcanaite Focus", kind="focus", base="Crystal", cost=600, wt=1,
                      text="Arcane focus of colour-shifting arcanaite: once per long rest, change the damage type of a spell you cast to fire, cold, lightning or thunder."),
                 dict(name="Ironhand Bar-Seal", kind="trinket", base=None, cost=100, wt=0,
                      text="A silver bar stamped 'Fides in Metallo': legal tender for 100 gp at any Mithril Reserve branch, whatever the coin's debasement."),
             ]),
        dict(house="The Lithourgoi of the Cameo Street", of="the stonecutters of Corinth", found="faction", where="Corinth, beside the money market",
             note="Cameo-carvers to the oligarchs; their seals forge nothing and are forged by no one.",
             items=[
                 dict(name="Unforgeable Cameo Seal", kind="jewelry", base=None, cost=350, wt=0,
                      text="A seal-ring in layered sardonyx: any forgery of its impression is automatically detected by a Corinth notary."),
                 dict(name="Intaglio of the Hegemon's Fleet", kind="jewelry", base=None, cost=150, wt=0,
                      text="A ring the common fleet recognises: passage on any League warship, if there is room."),
             ]),
    ],
    legendary=[
        dict(name="Dominus Argentar Hildra Ironhand", title="of the Deiperduem branch", found="family", home="Deiperduem, the great branch, Counting Ward",
             text="The dwarf who runs the Mithril Reserve's largest branch outside Duneforged. Few know she is also its finest gem-cutter, and cuts only for the house's own accounts.",
             commission="A gem of power (an ioun stone, a gem of seeing, or a meteor gem set to a purpose). The price is a deposit the Reserve may hold for ten years.",
             rumour="She can tell a gem's mine by its taste."),
        dict(name="The Old Lapidary of Mycairos", title="Khrysothemis", found="secluded", home="the ruins of Mycairos",
             text="A stonecutter who lives in the ruined bronze kingdom and cuts what was dug from 'the gift beneath stone'.",
             commission="An anchoring gem, a gem of brightness or a stone of good luck. The price is to rebury what you take.",
             rumour="Her eyes are the colour of the stones she cuts."),
    ],
    locked={
        "invicta": [
            dict(name="Bulla Aurea", kind="jewelry", base=None, cost=25, wt=0,
                 text="A freeborn child's golden amulet: proves citizenship by birth; worn by an adult it is an omen of great luck (advantage on one save, once)."),
            dict(name="Equestrian Gold Ring", kind="jewelry", base=None, cost=100, wt=0,
                 text="The ring of the equestrian order: the right to sit in the front rows and to be addressed as vir egregius."),
        ],
        "hellenoria": [
            dict(name="Owl-Drachma Pendant", kind="jewelry", base=None, cost=15, wt=0,
                 text="A full-weight owl of Hellarchon set as a pendant: any League money-changer accepts you as honest."),
            dict(name="Sardonyx Gorgon Amulet", kind="jewelry", base=None, cost=60, wt=0,
                 text="Gorgoneion amulet: advantage on the first save against being petrified."),
        ],
        "acheaoria": [
            dict(name="Royal Torque", kind="jewelry", base=None, cost=300, wt=1,
                 text="A gold torque given by the King of Kings: no satrap may imprison the wearer without the throne's word."),
            dict(name="Carnelian Eye-Bead", kind="jewelry", base=None, cost=10, wt=0,
                 text="Against the evil eye: advantage on saves against the charmed condition from a creature's gaze."),
        ],
    },
    services=[
        ("Gemstone appraisal (3 gems)", 5, "while you wait"),
        ("Resize jewellery", 10, "1 day"),
        ("Set a gem (under 100 gp)", 45, "2 days"),
        ("Set a gem (100–1,000 gp)", 75, "3 days"),
        ("Set a gem (over 1,000 gp)", 150, "1 week"),
        ("Cut a rough stone", 0, "a quarter of its value"),
        ("Hold valuables in the vault", 1, "per item per month; Tier III only"),
    ],
    tables=["gems"],
)

# ---------------------------------------------------------------------------- 11. POTIONS
cat(
    slug="apothecary-and-potion-shop", src="potion", title="Apothecary & Potion Shop", profession="Alchemist",
    shop={"invicta": "pharmacopola", "hellenoria": "pharmakopōleion", "acheaoria": "attāri"},
    intro="Apothecaries are licensed in Hellenoria, tolerated in the Imperium and inherited in Acheaoria. The Luminastra train with poisons first; the Dawnfire make the best burn salves; the attar-sellers of Persevalis sell scent, medicine and the line between.",
    caps=(750, 1500),
    commissions=[
        ("Brewed to order", "+25% · 1d4 days", "Any common or uncommon potion on the availability list, ready when promised."),
        ("Doubled strength", "+100% · 1 week", "A potion of healing that heals 4d4+4; the drinker has disadvantage on Con saves for an hour after."),
        ("Disguised", "+20 gp · 1 day", "Any potion made to look and smell like another (Medicine DC 15 to tell)."),
    ],
    exclusives=[
        dict(house="The Gilded Crucible", of="House Virellarion", found="family", where="Duneforged Citadel, the Crucible Spire",
             note="The Virellarion atelier brews for archmages, nobles and divine emissaries.",
             items=[
                 dict(name="Crucible Elixir of Clarity", kind="consumable", base="Potion of Healing", cost=400, wt=0,
                      text="For 1 hour: advantage on Concentration saves and you regain one expended 1st-level spell slot."),
                 dict(name="Gladiator's Patch", kind="consumable", base="Potion of Healing", cost=120, wt=0,
                      text="Salve: as a bonus action, regain 2d4+2 hit points and end one effect causing you to bleed."),
             ]),
        dict(house="The Luminastra Dispensary", of="the Luminastra Alchemists", found="faction", where="Hellarchon, by the Asklepieion",
             note="Every batch is marked and recorded; the guild's poison catalogue is not for sale.",
             items=[
                 dict(name="Marked Antitoxin", kind="consumable", base="Antitoxin", cost=80, wt=0,
                      text="As antitoxin, and it also ends the poisoned condition immediately when drunk."),
                 dict(name="Apollo's Two-Edged Draught", kind="consumable", base="Potion of Healing", cost=250, wt=0,
                      text="Regain 4d4+4 hit points, or, if the drinker is a plague-carrier, cure the disease outright. Pour on a blade: one hit inflicts the poisoned condition."),
             ]),
        dict(house="The Attar-House of Persevalis", of="the garden satrap's perfumers", found="family", where="Persevalis, the garden walls",
             note="Rose, oud and medicine in the same bottle; the satrap's perfumers sell to the court first.",
             items=[
                 dict(name="Attar of the Thousand Roses", kind="consumable", base="Perfume (vial)", cost=150, wt=0,
                      text="For 8 hours, advantage on Charisma (Persuasion) checks with anyone who can smell it."),
                 dict(name="Sleep-Poppy Syrup", kind="consumable", base=None, cost=90, wt=0,
                      text="In a drink: Con DC 13 or fall asleep for 1 hour (as the sleep spell; awakens if damaged)."),
             ]),
    ],
    legendary=[
        dict(name="Countess Aurelie Virellarion", title="Mistress of the Crucible Spire", found="family", home="Duneforged Citadel",
             text="The youngest head of House Virellarion in two centuries; she patches gladiators for free and is trying to open a vault her ancestors sealed.",
             commission="Any potion up to very rare (giant strength, supreme healing, longevity), or an elixir no book records. The price: help with the sealed vault.",
             rumour="She drinks her own experiments first."),
        dict(name="Archiatros Iasonides Phoibammon", title="of the Luminastra", found="faction", home="Hellarchon",
             text="Head of the Luminastra Alchemists: he holds the poison catalogue and the cure for most of it.",
             commission="A cure for any poison or disease, or a poison with no antidote. The price is a sample of something the catalogue does not have.",
             rumour="Every intelligence service on the continent has asked him for the catalogue. One got it."),
    ],
    locked={
        "invicta": [
            dict(name="Dawnfire Burn Salve", kind="consumable", base=None, cost=40, wt=0,
                 text="Aurora's salve: as an action, regain 2d6 hit points if the damage taken was fire; scars do not form."),
            dict(name="Theriac of the Legions", kind="consumable", base="Antitoxin", cost=60, wt=0,
                 text="A legion physician's antidote: advantage on saves against poison for 24 hours."),
        ],
        "hellenoria": [
            dict(name="Asklepian Snake-Oil (genuine)", kind="consumable", base=None, cost=35, wt=0,
                 text="Rubbed on a wound: stabilises a dying creature and it regains 1 hit point."),
            dict(name="Kykeon of the Mysteries", kind="consumable", base=None, cost=50, wt=0,
                 text="Barley-and-mint draught of the initiates: for 1 hour, advantage on saves against fear."),
        ],
        "acheaoria": [
            dict(name="Mumia of the Mountains", kind="consumable", base=None, cost=100, wt=0,
                 text="Black mountain resin: as an action, end one level of exhaustion."),
            dict(name="Theriac of Persemenid", kind="consumable", base="Antitoxin", cost=150, wt=0,
                 text="The court's antidote, taken daily: immunity to basic poison while you keep taking it (1 dose per day)."),
        ],
    },
    services=[
        ("Identify a potion by taste and smell", 10, "Tier II and up"),
        ("Treat a disease", 25, "per patient, 1d4 days"),
        ("Brew from your ingredients", 0, "half the potion's price"),
        ("Distil perfume or oil to order", 10, "per vial"),
        ("Physician's visit", 5, "sp in a town; 5 gp in a great market"),
    ],
    tables=["potions"],
)

# ---------------------------------------------------------------------------- 12. ARCANE
cat(
    slug="arcane-shop", src="arcane", title="Arcane Shop", profession="Mage",
    shop={"invicta": "statio of the Luminous Arcanists", "hellenoria": "Academy bookshop", "acheaoria": "the Magi's scriptorium"},
    intro="Magic is licensed in all three empires and differently in each: by collegium seal in the Imperium, by Academy examination in Hellenoria, by the Magi's leave in Acheaoria. A shop that sells to the unlicensed is a shady dealer with better lighting.",
    caps=(750, 1500),
    commissions=[
        ("Scroll scribed to order", "the scroll price · 1 day per spell level", "Any spell on the availability list, by a scribe who knows it."),
        ("Spellbook copied", "50 gp per spell level · 2 hours per level", "A spell from your book copied into a fair copy, or a lost book recopied."),
        ("Focus attuned", "+100 gp · 1 week", "A focus carved for you: once per long rest, +1 to the attack roll of one spell."),
    ],
    exclusives=[
        dict(house="The Statio of the Luminous Arcanists", of="the Luminous Arcanists", found="faction", where="Aeterna, by the Lexicon",
             note="The collegium that writes magic in notation a stranger can cast; they sell to anyone with a seal ring.",
             items=[
                 dict(name="Notation Scroll", kind="consumable", base="Spell Scroll", cost=180, wt=0,
                      text="A spell scroll of a 1st-level spell written in Invictian notation: anyone with proficiency in Arcana can cast it, even a non-caster (Arcana DC 13)."),
                 dict(name="Collegium Seal Ring", kind="jewelry", base=None, cost=25, wt=0,
                      text="Licence to cast in any Invictian city without a magistrate's question. Not sold; granted after examination (25 gp and a sponsor)."),
             ]),
        dict(house="The Academy Grove Bookshop", of="the Arcane Academy", found="faction", where="Hellarchon, the Academy Grove",
             note="The Academy keeps its best books behind three doors and sells the rest by inventory number.",
             items=[
                 dict(name="Academy Primer of Evocation", kind="gear", base="Spellbook", cost=750, wt=3,
                      text="A spellbook holding burning hands, magic missile, shield and thunderwave; a wizard can copy them at half cost."),
                 dict(name="Ship-Wizard's Ward-Chalk", kind="consumable", base=None, cost=100, wt=0,
                      text="Draw a 10-foot circle: for 1 hour, the circle's interior has resistance to fire (a fireproofed deck)."),
             ]),
        dict(house="The Sage's Archive Scriptorium", of="the Illuminated Scholars", found="faction", where="Persemenid, the Sage's Archive",
             note="Copies everything and lends almost nothing; a petition costs 5 gp and a wait.",
             items=[
                 dict(name="Archive Copy (one ritual)", kind="consumable", base="Spell Scroll", cost=300, wt=0,
                      text="A ritual spell of 1st to 3rd level, copied for a petitioner; it may be cast only as a ritual, but by anyone who can read the script."),
                 dict(name="Magi's Fire-Lamp", kind="focus", base=None, cost=200, wt=2,
                      text="Arcane focus and a lamp: spells you cast while it burns cannot be counterspelled by a caster who cannot see the flame."),
             ]),
    ],
    legendary=[
        dict(name="Kallisto Pyrphoros", title="Scholarch of the Arcane Academy", found="faction", home="Hellarchon, the Academy Grove",
             text="She burned three fleets for Hellarchon; now she runs the Academy like a ship and holds the violet sky together with her own wards.",
             commission="A staff of fire, a wand of fireballs or a spell scroll of 6th–7th level. The price: an Academy contract (a ward to keep, a ship to fireproof, an expedition to escort).",
             rumour="The Academy has a second cellar. It does not exist."),
        dict(name="Magus Rashnu-Vahram", title="Keeper of the Rite of Return", found="faction", home="Persemenid",
             text="The necromancer who keeps the rite that makes the Immortals; he sells nothing, but trades.",
             commission="Any necromantic item (a cloak of the bat, a staff of withering, a ring of regeneration). The price is a body, or a promise about your own.",
             rumour="The Immortals do not need to sleep. Ask him why."),
        dict(name="Vesperine Ilaro", title="the Last Dreamwalker", found="secluded", home="hunted; last seen near the Quays of Irelas",
             text="The last Nethranan dream-walker, hunted by three powers. She trades dreams for protection.",
             commission="A tome of illusion, a robe of eyes, or a dream sent to anyone on the continent. The price: hide her for a season.",
             rumour="Three powers are hunting her; whoever finds her first owns the most dangerous secret on the continent."),
    ],
    locked={
        "invicta": [
            dict(name="Castra Ward-Stakes (4)", kind="gear", base=None, cost=200, wt=8,
                 text="Legion battle-magic stakes: planted at a camp's corners, they cast alarm (audible) over it each night."),
            dict(name="Lexicon Concordance", kind="gear", base=None, cost=120, wt=5,
                 text="Cross-index of the Aeterna Lexicon: advantage on Intelligence (History or Arcana) checks given an hour with it."),
        ],
        "hellenoria": [
            dict(name="Academy Seal", kind="jewelry", base=None, cost=300, wt=0,
                 text="Proof of certification: a mage may lodge with any proxenos by right. Granted after the second examination, never sold."),
            dict(name="Violet-Dusk Glass", kind="focus", base="Crystal", cost=150, wt=1,
                 text="Arcane focus from the Gallery of the Violet Dusk: while you hold it at dusk, your spells' save DC is +1."),
        ],
        "acheaoria": [
            dict(name="Magus's Barsom-Rod", kind="focus", base="Rod", cost=120, wt=2,
                 text="Arcane focus of tamarisk bound in gold: cast detect magic as a ritual in half the time."),
            dict(name="Dream-Reader's Pillow", kind="trinket", base=None, cost=250, wt=2,
                 text="Of the Enchanted Muse: sleep on it to cast dream once (as the spell) and never again."),
        ],
    },
    services=[
        ("Identify a magic item", 100, "Tier II and up"),
        ("Cast a 1st-level spell for you", 25, "plus components"),
        ("Cast a 2nd-level spell for you", 75, "plus components"),
        ("Cast a 3rd-level spell for you", 200, "plus components; Tier III"),
        ("Copy a spell into your book", 50, "per spell level, plus ink"),
        ("Dispel a magical effect (dispel magic)", 250, "Tier III"),
        ("Collegium licence examination", 25, "and a sponsor (Imperium only)"),
    ],
    tables=["scrolls"],
)

# ---------------------------------------------------------------------------- availability tables
TABLES = {
    "gems": dict(title="Gemstone availability (d%)", cols=["Selection", "Gemstones on hand", "d%"], rows=[
        ["Poor", "Fewer than ten 10 gp stones and a single 50 gp stone", "01–40"],
        ["Fair", "Fewer than twenty 10 gp stones, fewer than ten 50 gp stones, two 100 gp stones", "41–80"],
        ["Moderate", "Six of every 10 gp stone, fewer than twenty 50 gp, fewer than ten 100 gp, three 500 gp and one finer", "81–90"],
        ["Wide", "Twelve of every 10 gp stone, six of every 50 gp, fewer than twenty 100 gp, fewer than ten 500 gp and four finer", "91–100"],
    ]),
    "potions": dict(title="Potion availability (d%)", cols=["Selection", "Potions on hand (C common · U uncommon · R rare)", "d%"], rows=[
        ["Poor", "(C) healing, climbing · (U) water breathing · (R) gaseous form", "01–25"],
        ["Fair", "(U) greater healing, resistance · (R) elixir of health, diminution", "26–50"],
        ["Moderate", "(U) animal friendship, growth, poison (disguised) · (R) heroism, superior healing, frost or stone giant strength, clairvoyance", "51–80"],
        ["Wide", "(U) oil of slipperiness, philter of love, fire breath · (R) oil of etherealness, fire giant strength, invulnerability, mind reading", "81–100"],
    ]),
    "scrolls": dict(title="Spell scroll availability (d%; each list includes the ones above it)", cols=["Selection", "Offensive", "Support", "d%"], rows=[
        ["Poor", "shocking grasp · burning hands · acid arrow · lightning bolt · ice storm · hold monster", "mending · alarm · magic weapon · haste · faithful hound · arcane hand", "01–25"],
        ["Fair", "fire bolt · magic missile · flaming sphere · fireball · wall of fire · cone of cold", "mage hand · floating disk · invisibility · fly · stoneskin · teleportation circle", "26–60"],
        ["Moderate", "acid splash, chill touch · chromatic orb, sleep · hold person, scorching ray · bestow curse, slow · phantasmal killer, confusion · cloudkill, conjure elemental", "light, message · detect magic, jump · darkness, levitate · dispel magic, water breathing · arcane eye, greater invisibility · scrying, telekinesis", "61–80"],
        ["Wide", "friends, minor illusion, poison spray · color spray, ray of sickness, hideous laughter · blindness/deafness, cloud of daggers, ray of enfeeblement · hypnotic pattern, sleet storm, vampiric touch · conjure minor elementals, fire shield, resilient sphere · dominate person, geas, planar binding", "blade ward, dancing lights, prestidigitation · feather fall, identify, mage armor · see invisibility, arcane lock, knock · tiny hut, magic circle, tongues · dimension door, secret chest, polymorph · legend lore, telepathic bond, wall of stone", "81–95"],
        ["Full", "every wizard spell of 1st–5th level, and cantrips", "every wizard spell of 1st–5th level, and cantrips", "96–100"],
    ]),
}

TEMPLE_CASTERS = dict(title="Who is in the temple", cols=["Locale", "Casters"], rows=[
    ["Limited", "One acolyte; no costly components on hand. d%: 01–15 a pious merchant or a charlatan instead; 80–00 a priest (caster level 1d4−1 higher)."],
    ["Rural", "1d4 acolytes and a priest (caster level 1d4−1 higher); components on hand 25% of the time."],
    ["Urban", "2d8+3 acolytes and 1d2 priests (caster level 1d6−1 higher); components 55% of the time."],
    ["Premium", "3d10+2 acolytes and 1d4 priests (caster level 1d6−1 higher); components 75% of the time."],
])

CREDIT = ("Base stock and availability adapted from the D&D Shop Catalog v1.1 by jrobharing, "
          "made for r/DnD, used with credit as its author asked. Item prices follow the 5e SRD. "
          "Tiers, exclusives, artisans, empire-locked equipment and services are written for Asetheria.")
