// Asetheria shop catalogues -> Foundry (any world, dnd5e 5.x). Run as the Gamemaster. Safe to run twice.
// Creates: Journal folder "Shop Catalogues" (one journal per catalogue: PDF, services, DM-only artisans + DM PDF,
// plus "How the Shop Tiers Work"), and Item folders "Empire-Locked Equipment/<empire>" and "House Exclusives/<catalogue>".
(async () => {
  if (!game.user.isGM) return ui.notifications.error("Run this as the Gamemaster.");
  const BASE = "asetheria-shared/catalogues";
  const data = await (await fetch(`${BASE}/foundry-shops.json`, { cache: "no-store" })).json();
  const NONE = CONST.DOCUMENT_OWNERSHIP_LEVELS.NONE;
  const OBSERVER = CONST.DOCUMENT_OWNERSHIP_LEVELS.OBSERVER;

  const folderCache = new Map();
  async function folderPath(type, names) {
    let parent = null;
    for (const name of names) {
      const key = `${type}|${parent}|${name}`;
      let f = folderCache.get(key) ?? game.folders.find((x) => x.type === type && x.name === name && (x.folder?.id ?? null) === parent);
      if (!f) f = await Folder.create({ type, name, folder: parent });
      folderCache.set(key, f);
      parent = f.id;
    }
    return parent;
  }

  // ---------------------------------------------------------------- journals
  const jFolder = await folderPath("JournalEntry", ["Shop Catalogues"]);
  let made = 0;
  if (!game.journal.find((j) => j.name === "How the Shop Tiers Work" && j.folder?.id === jFolder)) {
    const rows = data.tiers.map((t) => `<tr><td><strong>${t.n}. ${t.name}</strong></td><td>${t.local.invicta}</td><td>${t.local.hellenoria}</td><td>${t.local.acheaoria}</td><td>${t.where}</td><td>${t.find}</td><td>${t.sells}</td></tr>`).join("");
    await JournalEntry.create({
      name: "How the Shop Tiers Work", folder: jFolder, ownership: { default: OBSERVER },
      pages: [{ name: "The four tiers", type: "text", text: { content:
        `<p>Every trade has four tiers. The higher the tier, the harder the merchant is to find: a Tier III grandmaster works inside a noble house or a faction, and a Tier IV legend is counted by name — kept by a family, held by a faction, or living secluded.</p>
         <table><tr><th>Tier</th><th>Imperium</th><th>Hellenoria</th><th>Acheaoria</th><th>Where</th><th>How to find one</th><th>Sells</th></tr>${rows}</table>
         <p><em>Empire-locked equipment is made and sold only inside its empire; outside it, only a shady dealer has one, at triple the price.</em></p>` } }],
    });
    made++;
  }
  for (const j of data.journals) {
    if (game.journal.find((x) => x.name === j.name && x.folder?.id === jFolder)) continue;
    await JournalEntry.create({
      name: j.name, folder: jFolder, ownership: { default: OBSERVER },
      pages: [
        { name: "Catalogue", type: "pdf", src: j.pdf, sort: 100 },
        { name: "Services", type: "text", text: { content: j.services }, sort: 200 },
        { name: "Legendary artisans (DM)", type: "text", text: { content: j.legendary }, ownership: { default: NONE }, sort: 300 },
        { name: "DM edition (PDF)", type: "pdf", src: j.dmPdf, ownership: { default: NONE }, sort: 400 },
      ],
    });
    made++;
  }

  // ---------------------------------------------------------------- items
  const pack = game.packs.get("dnd5e.items");
  const index = pack ? await pack.getIndex() : [];
  const baseCache = new Map();
  async function baseItem(name) {
    if (!name || !pack) return null;
    if (baseCache.has(name)) return baseCache.get(name);
    const e = index.find((i) => i.name === name);
    const obj = e ? (await pack.getDocument(e._id)).toObject() : null;
    baseCache.set(name, obj);
    return obj;
  }
  const TYPE = {
    gear: ["loot", "gear"], trinket: ["equipment", "trinket"], jewelry: ["equipment", "trinket"], focus: ["equipment", "trinket"],
    clothing: ["equipment", "clothing"], consumable: ["consumable", "potion"], tool: ["tool", ""], ammo: ["consumable", "ammo"],
  };
  const COPY_BASE = new Set(["weapon", "armor", "shield", "tool", "ammo"]);
  const set = foundry.utils.setProperty;
  let items = 0, skipped = 0;
  for (const it of data.items) {
    const folder = await folderPath("Item", it.folder);
    if (game.items.find((i) => i.name === it.name && i.folder?.id === folder)) { skipped++; continue; }
    const src = COPY_BASE.has(it.kind) ? await baseItem(it.base) : null;
    let doc;
    if (src) {
      doc = foundry.utils.deepClone(src);
      for (const k of ["_id", "_stats", "folder", "sort", "ownership"]) delete doc[k];
      if (doc.flags) delete doc.flags.core;
    } else {
      const [type, sub] = TYPE[it.kind] ?? ["loot", "gear"];
      doc = { type, img: it.img, system: {} };
      if (sub) set(doc, "system.type.value", sub);
    }
    doc.name = it.name;
    if (!src) doc.img = it.img;
    doc.folder = folder;
    set(doc, "system.description.value", it.description);
    set(doc, "system.price", { value: it.cost, denomination: "gp" });
    set(doc, "system.weight.value", it.wt);
    set(doc, "system.source.custom", "Asetheria Shop Catalogues");
    const o = it.override ?? {};
    if (o.damage) { set(doc, "system.damage.base.number", o.damage[0]); set(doc, "system.damage.base.denomination", o.damage[1]); }
    if (o.range) { set(doc, "system.range.value", o.range[0]); set(doc, "system.range.long", o.range[1]); set(doc, "system.range.units", "ft"); }
    if (o.ac) set(doc, "system.armor.value", o.ac);
    if (o.stealth === false) set(doc, "system.properties", (doc.system.properties ?? []).filter((p) => p !== "stealthDisadvantage"));
    if (o.quantity) set(doc, "system.quantity", o.quantity);
    set(doc, "flags.asetheria", it.flags);
    await Item.create(doc);
    items++;
  }
  ui.notifications.info(`Shop catalogues: ${made} journals and ${items} items created (${skipped} already there).`);
  console.log("Asetheria shop catalogues done", { journals: made, items, skipped, basePack: !!pack });
})();
