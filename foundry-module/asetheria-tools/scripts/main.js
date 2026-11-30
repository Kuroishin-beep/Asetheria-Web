// Asetheria Tools — Foundry VTT v13/v14, dnd5e 5.x.
//  1. Shops players can buy from: Item Piles merchants built from the shop catalogues (tier, empire, house, locale, mood).
//  2. Working rules for the shop items (effects, activities, uses) for dnd5e and midi-qol.
//  3. Heist and faction tracker (the Lantern Clock, Prep, standings), shared with players.
//  4. Session-log drafts from chat, combats and trades, ready for the codex sync to push.
//  5. The Bestiary of Asetheria imported as NPC actors into a world compendium.
//  6. The Asetheria calendar (mirrored from the codex website) and travel on the named roads.
// Data lives in <FoundryData>/asetheria-shared/tools/. The codex website is reached through the asetheria-codex-sync module.

const MOD = "asetheria-tools";
const SYNC = "asetheria-codex-sync";
const DATA = "asetheria-shared/tools";
const MERCHANT_FOLDER = "Asetheria Merchants";
const SESSION_FOLDER = "Session Logs";
const MOOD = { cheap: 0.75, normal: 1, expensive: 1.5 };
const LOCALES = { limited: "Waystation or hamlet", rural: "Village", urban: "Town or city", premium: "Great market" };
const EMPIRES = { invicta: "Imperium Invicta", hellenoria: "Hellenoria", acheaoria: "Acheaoria" };
const TIER_NAMES = { 1: "Journeyman", 2: "Master", 3: "Grandmaster" };
const STANDING = { "-3": "Hostile", "-2": "Unfriendly", "-1": "Wary", "0": "Neutral", "1": "Friendly", "2": "Trusted", "3": "Allied" };
const HEAT_LADDER = [
  "All quiet.",
  "Dexios does an extra round; lanterns are relit in dark rooms.",
  "The phylakes pair up; one watches the rotunda balcony.",
  "The four bronze hoplites step off their plinths and patrol. (Heat can no longer drop below 3.)",
  "Vireon emerges with her templars, lights the rotunda and interviews. She wants arrests, not corpses.",
  "A runner goes out; the city phylakes reach the portico in 10 minutes.",
  "Full lockdown: doors barred (DC 17), Academy custodians arrive.",
];
const COMPLICATIONS = [
  "A conservator working late recognises one of you from this afternoon's visit, and wants to know why you are back.",
  "A hoplite's head turns to follow the crew. Only one of you sees it.",
  "Eupraxia catches you. She will stay silent if you steal Selenarion's true labels from the Annex for her, tonight.",
  "A caterer's cart jams the stair you need. Moving it is loud (+1 Heat) or slow (one bell passes).",
  "A templar demands the night's password. Somebody at the Agora sold it, for 10 gp, to whoever asked.",
  "The Lysikleis hums louder near the vault, as if it wants to go there. It is audible within 10 feet.",
  "Phalaina is in the building. A grey moth on a lamp is the only sign; she is waiting for the key to come out.",
  "Melaina's crew is in the same room, for the same exit. Negotiate in whispers.",
];
const HEIST_TABLE = "Aletheion Heist: Complications";

const esc = (s) => foundry.utils.escapeHTML(String(s ?? ""));
const getS = (k) => game.settings.get(MOD, k);
const setS = (k, v) => game.settings.set(MOD, k, v);
const DialogV2 = () => foundry.applications.api.DialogV2;
const formData = (form) => new foundry.applications.ux.FormDataExtended(form).object;
const cache = new Map();
async function load(path) {
  if (!cache.has(path)) {
    const res = await fetch(`${DATA}/${path}`, { cache: "no-store" });
    if (!res.ok) throw new Error(`Missing data file ${DATA}/${path}. Copy the asetheria-shared folder into your Foundry data folder.`);
    cache.set(path, await res.json());
  }
  return cache.get(path);
}
const isActiveGM = () => game.user.isGM && (game.users.activeGM?.id ?? game.user.id) === game.user.id;
const rand = (lo, hi) => lo + Math.floor(Math.random() * (hi - lo + 1));
function notifyError(err) {
  console.error(MOD, err);
  ui.notifications.error(`Asetheria Tools: ${err.message ?? err}`);
}

// ======================================================================================= setup
Hooks.once("init", () => {
  const world = (key, data) => game.settings.register(MOD, key, { scope: "world", config: false, ...data });
  world("tracker", { type: Object, default: { clocks: [], factions: [], heist: {} }, onChange: () => TrackerApp.refresh() });
  world("calendar", { type: Object, default: {}, onChange: () => CalendarApp.refresh() });
  world("session", { type: Object, default: { start: "", events: [] } });
  world("encounterChance", { type: Number, default: 6 });
  game.settings.registerMenu(MOD, "panel", {
    name: "Asetheria Tools", label: "Open Asetheria Tools", icon: "fa-solid fa-toolbox", restricted: true,
    hint: "Shops, item rules, heist and factions, session logs, bestiary, calendar and travel.",
    type: class extends foundry.applications.api.ApplicationV2 { async render() { openPanel(); return this; } },
  });
});

Hooks.once("ready", () => {
  game.modules.get(MOD).api = {
    openPanel, openTracker: () => TrackerApp.open(), openCalendar: () => CalendarApp.open(),
    clock, openShopDialog, createMerchant, automateItems, importBestiary, startSession, draftSessionLog, travel, resetMerchantCaps,
  };
  globalThis.AsetheriaTools = game.modules.get(MOD).api;
});

for (const hook of ["renderJournalDirectory", "renderActorDirectory"]) {
  Hooks.on(hook, (app, html) => {
    const root = html instanceof HTMLElement ? html : html?.[0];
    if (!root || root.querySelector(".asetheria-tools-button")) return;
    const host = root.querySelector(".header-actions") ?? root.querySelector(".directory-header");
    if (!host) return;
    const b = document.createElement("button");
    b.type = "button";
    b.className = "asetheria-tools-button";
    b.innerHTML = game.user.isGM ? '<i class="fa-solid fa-toolbox"></i> Asetheria Tools' : '<i class="fa-solid fa-fire"></i> Heist & Calendar';
    b.addEventListener("click", () => (game.user.isGM ? openPanel() : (TrackerApp.open(), CalendarApp.open())));
    host.append(b);
  });
}

// ======================================================================================= the panel
async function openPanel() {
  if (!game.user.isGM) return TrackerApp.open();
  const s = getS("session");
  const content = `<div class="ase-tools">
    <fieldset><legend>Shops</legend><div class="btns">
      <button type="button" data-a="shop"><i class="fa-solid fa-store"></i> Open a shop</button>
      <button type="button" data-a="automate"><i class="fa-solid fa-wand-magic-sparkles"></i> Make shop items work</button>
      <button type="button" data-a="caps"><i class="fa-solid fa-rotate"></i> Reset daily caps</button></div>
      <p class="hint">Run "Make shop items work" once before opening shops, so the shops sell the automated versions.</p></fieldset>
    <fieldset><legend>Heist and factions</legend><div class="btns">
      <button type="button" data-a="tracker"><i class="fa-solid fa-fire"></i> Open the tracker</button></div></fieldset>
    <fieldset><legend>Session log</legend><div class="btns">
      <button type="button" data-a="start"><i class="fa-solid fa-play"></i> Start a session</button>
      <button type="button" data-a="draft"><i class="fa-solid fa-feather"></i> Draft the session log</button></div>
      <p class="hint">${s.start ? `Recording since ${esc(new Date(s.start).toLocaleString())}.` : "Not recording."} The draft goes to the "${SESSION_FOLDER}" folder; push it with Asetheria Codex Sync.</p></fieldset>
    <fieldset><legend>Codex content</legend><div class="btns">
      <button type="button" data-a="bestiary"><i class="fa-solid fa-dragon"></i> Import the bestiary</button>
      <button type="button" data-a="tables"><i class="fa-solid fa-table-list"></i> Import codex roll tables</button></div></fieldset>
    <fieldset><legend>Calendar and travel</legend><div class="btns">
      <button type="button" data-a="calendar"><i class="fa-solid fa-calendar-days"></i> Calendar and travel</button></div></fieldset>
  </div>`;
  let dialog;
  const run = async (a) => {
    try {
      if (a === "shop") await openShopDialog();
      else if (a === "automate") await automateItems();
      else if (a === "caps") await resetMerchantCaps(true);
      else if (a === "tracker") TrackerApp.open();
      else if (a === "start") await startSession();
      else if (a === "draft") await draftSessionLog();
      else if (a === "bestiary") await importBestiary();
      else if (a === "tables") {
        const api = game.modules.get(SYNC)?.api;
        if (!api?.importRollTables) throw new Error("Enable Asetheria Codex Sync (version with roll-table import) and set its token.");
        await api.importRollTables();
      } else if (a === "calendar") CalendarApp.open();
    } catch (err) { notifyError(err); }
  };
  await DialogV2().wait({
    window: { title: "Asetheria Tools", icon: "fa-solid fa-toolbox" }, position: { width: 520 }, content, rejectClose: false,
    buttons: [{ action: "close", label: "Close", default: true }],
    render: (event, d) => {
      dialog = d;
      d.element.querySelectorAll("[data-a]").forEach((b) => b.addEventListener("click", (e) => { e.preventDefault(); run(b.dataset.a); }));
    },
  });
  return dialog;
}

// ======================================================================================= 1. shops
async function openShopDialog() {
  if (!game.itempiles?.API) throw new Error("Enable Item Piles to open shops.");
  const { merchants } = await load("merchants.json");
  const tracker = getS("tracker");
  const profOptions = Object.entries(merchants).map(([slug, m]) => `<option value="${slug}">${esc(m.title)}</option>`).join("");
  const houseOptions = (slug) => merchants[slug].houses.map((h, i) => `<option value="${i}">${esc(h.house)} (${esc(h.where)})</option>`).join("");
  const first = Object.keys(merchants)[0];
  const content = `<div class="ase-tools">
    <label>Profession <select name="slug">${profOptions}</select></label>
    <div class="row">
      <label>Tier <select name="tier"><option value="1">I · Journeyman</option><option value="2">II · Master</option><option value="3">III · Grandmaster</option></select></label>
      <label>Locale <select name="locale">${Object.entries(LOCALES).map(([k, v]) => `<option value="${k}"${k === "urban" ? " selected" : ""}>${v}</option>`).join("")}</select></label>
    </div>
    <div class="row">
      <label>Empire (Tier II) <select name="empire">${Object.entries(EMPIRES).map(([k, v]) => `<option value="${k}">${v}</option>`).join("")}</select></label>
      <label>Mood <select name="mood"><option value="normal">Normal prices</option><option value="cheap">Cheap (x0.75)</option><option value="expensive">Expensive (x1.5)</option></select></label>
    </div>
    <label>House (Tier III) <select name="house">${houseOptions(first)}</select></label>
    <label class="inline"><input type="checkbox" name="place" checked> Put the shop on the current scene</label>
    <label class="inline"><input type="checkbox" name="show"> Open it on every player's screen</label>
    <p class="hint">Tier I never sells below the posted Cheap price; Tier II never at Cheap; Tier III defaults to Expensive. The shop pays half price for what players sell, up to the catalogue's daily cap.</p>
  </div>`;
  const result = await DialogV2().wait({
    window: { title: "Open a shop", icon: "fa-solid fa-store" }, position: { width: 520 }, content, rejectClose: false,
    render: (event, d) => {
      const f = d.element.querySelector("form") ?? d.element;
      f.querySelector('[name="slug"]').addEventListener("change", (e) => { f.querySelector('[name="house"]').innerHTML = houseOptions(e.target.value); });
    },
    buttons: [{ action: "open", label: "Open the shop", icon: "fa-solid fa-store", default: true, callback: (e, b) => formData(b.form) }, { action: "cancel", label: "Cancel" }],
  });
  if (!result || result === "cancel") return;
  const opts = { slug: result.slug, tier: Number(result.tier), locale: result.locale, empire: result.empire, mood: result.mood, house: Number(result.house), place: !!result.place, show: !!result.show };
  if (opts.tier === 3) {
    const h = merchants[opts.slug].houses[opts.house];
    const f = tracker.factions?.find((x) => x.name === h.of || x.name === h.house);
    if (f && !f.introduced) ui.notifications.warn(`${h.house}: the party has not been introduced to ${h.of} yet (Heist & Factions tracker).`);
  }
  return createMerchant(opts);
}

function stockQuantity(locale, tier) {
  if (tier >= 3) return rand(2, 6);
  if (tier === 2) return rand(2, 5);
  return { limited: 1, rural: rand(1, 2), urban: rand(1, 4), premium: rand(2, 6) }[locale] ?? 1;
}

async function itemFromStock(line, qty) {
  const packs = { "dnd5e.items": game.packs.get("dnd5e.items") };
  let data = null;
  if (line.pack && line.id && packs[line.pack]) {
    const doc = await packs[line.pack].getDocument(line.id);
    if (doc) data = doc.toObject();
  }
  if (!data) data = { name: line.name, type: "loot", img: "icons/containers/bags/pack-leather-tan.webp", system: { price: { value: line.price ?? 0, denomination: "gp" } } };
  delete data._id;
  foundry.utils.setProperty(data, "system.quantity", (line.qty ?? 1) * qty);
  return data;
}

function worldItem(name, folderPath) {
  const folder = folderPath.reduce((parent, n) => game.folders.find((f) => f.type === "Item" && f.name === n && (f.folder?.id ?? null) === (parent?.id ?? null)) ?? null, null);
  const item = game.items.find((i) => i.name === name && (!folder || i.folder?.id === folder.id)) ?? game.items.find((i) => i.name === name && i.flags?.asetheria);
  if (!item) return null;
  const data = item.toObject();
  delete data._id;
  delete data.folder;
  return data;
}

async function magicStock(slug, tier) {
  const { magic } = await load("merchants.json");
  const levels = tier === 1 ? ["poor"] : tier === 2 ? ["poor", "fair", "moderate"] : ["poor", "fair", "moderate", "wide"];
  const out = [];
  if (slug === "apothecary-and-potion-shop") {
    const pack = game.packs.get("dnd5e.items");
    for (const lvl of levels) for (const p of magic.potions[lvl]) {
      if (!p.id || !pack) continue;
      const doc = await pack.getDocument(p.id);
      if (!doc) continue;
      const d = doc.toObject();
      delete d._id;
      d.system.quantity = rand(1, tier + 1);
      out.push(d);
    }
  }
  if (slug === "arcane-shop") {
    const spells = game.packs.get("dnd5e.spells");
    const Item5e = CONFIG.Item.documentClass;
    const maxLevel = tier === 1 ? 1 : tier === 2 ? 3 : 5;
    for (const lvl of levels) for (const s of magic.scrolls[lvl]) {
      if (!spells || s.level > maxLevel) continue;
      const spell = await spells.getDocument(s.spellId);
      if (!spell || typeof Item5e.createScrollFromSpell !== "function") continue;
      try {
        const scroll = await Item5e.createScrollFromSpell(spell);
        const d = scroll.toObject ? scroll.toObject() : scroll;
        delete d._id;
        foundry.utils.setProperty(d, "system.price", { value: s.price, denomination: "gp" });
        d.system.quantity = 1;
        out.push(d);
      } catch (err) { console.warn(MOD, "scroll", s.name, err); }
    }
  }
  return out;
}

async function createMerchant({ slug, tier = 1, locale = "urban", empire = "invicta", mood = "normal", house = 0, place = true, show = false }) {
  const API = game.itempiles?.API;
  if (!API) throw new Error("Enable Item Piles to open shops.");
  const { merchants } = await load("merchants.json");
  const m = merchants[slug];
  if (!m) throw new Error(`No catalogue "${slug}".`);
  if (tier === 2 && mood === "cheap") mood = "normal";
  if (tier === 3 && mood === "normal") mood = "expensive";
  const h = tier === 3 ? m.houses[house] : null;
  ui.notifications.info(`Stocking ${m.title}…`);

  const items = [];
  const lines = tier === 1 ? m.stock.filter((l) => l.locales.includes(locale)) : m.stock;
  for (const line of lines) items.push(await itemFromStock(line, stockQuantity(locale, tier)));
  items.push(...(await magicStock(slug, tier)));
  if (tier === 2) for (const n of m.locked[empire] ?? []) {
    const d = worldItem(n, ["Empire-Locked Equipment", EMPIRES[empire]]);
    if (d) { d.system.quantity = rand(1, 3); items.push(d); }
  }
  if (tier === 3) for (const n of h.items) {
    const d = worldItem(n, ["House Exclusives", m.title]);
    if (d) { d.system.quantity = rand(1, 2); items.push(d); }
  }
  const missing = tier === 3 ? h.items.filter((n) => !game.items.find((i) => i.name === n)).length + (tier === 2 ? 0 : 0) : 0;
  if (missing) ui.notifications.warn(`${missing} house exclusives are missing from the world; run the shop catalogue macro first.`);

  const label = tier === 3 ? `${h.house}` : tier === 2 ? `${m.title}: Master (${EMPIRES[empire]})` : `${m.title}: Journeyman (${LOCALES[locale]})`;
  const description = `<p><strong>${esc(label)}</strong>. ${tier === 3 ? `${esc(h.of)} · ${esc(h.where)}. ` : ""}Prices ${mood === "normal" ? "as posted" : mood === "cheap" ? "cheap (x0.75)" : "expensive (x1.5)"}. Buys at half price, up to ${Number(m.caps[1] * (tier === 3 ? 4 : tier)).toLocaleString()} gp a day; above ${Number(m.caps[0] * (tier === 3 ? 4 : tier)).toLocaleString()} gp the merchant haggles hard.</p>`;
  let position = false;
  if (place && canvas?.scene) {
    const c = canvas.stage.pivot;
    position = canvas.grid.getSnappedPoint ? canvas.grid.getSnappedPoint({ x: c.x, y: c.y }, { mode: CONST.GRID_SNAPPING_MODES.TOP_LEFT_VERTEX }) : { x: c.x, y: c.y };
  }
  const result = await API.createItemPile({
    position, sceneId: canvas?.scene?.id, createActor: true, actor: label, items, folders: [MERCHANT_FOLDER, m.title],
    itemPileFlags: {
      type: "merchant", buyPriceModifier: MOOD[mood], sellPriceModifier: 0.5, infiniteQuantity: false, infiniteCurrencies: true,
      keepZeroQuantity: false, purchaseOnly: false, description, merchantImage: "icons/environment/settlement/market-stall.webp",
    },
    actorOverrides: {
      img: "icons/environment/settlement/market-stall.webp",
      flags: { [MOD]: { merchant: { slug, tier, empire, house: h?.house ?? null, locale, mood, cap: m.caps[1] * (tier === 3 ? 4 : tier), paid: 0 } } },
    },
    tokenOverrides: { name: label, displayName: CONST.TOKEN_DISPLAY_MODES.HOVER },
  });
  const actor = result?.actorUuid ? await fromUuid(result.actorUuid) : game.actors.getName(label);
  ui.notifications.info(`${label} is open with ${items.length} lines of stock.`);
  if (show && actor) {
    const userIds = game.users.filter((u) => u.active && !u.isGM && u.character).map((u) => u.id);
    if (userIds.length) API.renderItemPileInterface(actor, { userIds, useDefaultCharacter: true });
  }
  return actor;
}

// Daily cap: when a shop has paid out its cap for the day it stops buying until the day changes.
Hooks.on("item-piles-tradeItems", async (sellerUuid, buyerUuid, itemPrices) => {
  if (!isActiveGM()) return;
  try {
    const seller = await fromUuid(sellerUuid);
    const buyer = await fromUuid(buyerUuid);
    const sellerActor = seller?.actor ?? seller;
    const buyerActor = buyer?.actor ?? buyer;
    const cost = Number(itemPrices?.totalCurrencyCost) || 0;
    const items = (itemPrices?.buyerReceive ?? []).filter((r) => r.type === "item").map((r) => `${r.quantity} x ${r.name}`).join(", ");
    logSession("trade", `${buyerActor?.name ?? "Someone"} bought ${items || "goods"} from ${sellerActor?.name ?? "someone"} for ${cost} gp`);
    const merchant = buyerActor?.getFlag(MOD, "merchant");
    if (!merchant) return;
    const paid = (merchant.paid ?? 0) + cost;
    await buyerActor.setFlag(MOD, "merchant.paid", paid);
    if (paid >= merchant.cap) {
      await game.itempiles.API.updateItemPile(buyerActor, { purchaseOnly: true });
      ChatMessage.create({ content: `<p><strong>${esc(buyerActor.name)}</strong> has paid out its daily cap (${merchant.cap} gp) and buys nothing more today.</p>`, whisper: ChatMessage.getWhisperRecipients("GM") });
    }
  } catch (err) { console.warn(MOD, "trade hook", err); }
});

async function resetMerchantCaps(announce = false) {
  let n = 0;
  for (const a of game.actors.filter((x) => x.getFlag(MOD, "merchant"))) {
    await a.setFlag(MOD, "merchant.paid", 0);
    if (game.itempiles?.API) await game.itempiles.API.updateItemPile(a, { purchaseOnly: false });
    n++;
  }
  if (announce) ui.notifications.info(`Daily caps reset for ${n} shops.`);
}

// ======================================================================================= 2. item rules
async function automateItems() {
  const map = await load("automation.json");
  const targets = [...game.items.contents, ...game.actors.contents.flatMap((a) => a.items.contents)].filter((i) => map[i.name] && i.flags?.asetheria);
  let done = 0;
  for (const item of targets) {
    const spec = map[item.name];
    const update = {};
    for (const a of spec.activities) update[`system.activities.${a._id}`] = a;
    Object.assign(update, foundry.utils.flattenObject({ system: spec.system ?? {} }));
    if (Object.keys(update).length) await item.update(update);
    const toCreate = [];
    for (const e of spec.effects) {
      const have = item.effects.get(e._id);
      if (have) await have.update({ name: e.name, changes: e.changes, transfer: e.transfer, duration: e.duration, statuses: e.statuses });
      else toCreate.push(e);
    }
    if (toCreate.length) await item.createEmbeddedDocuments("ActiveEffect", toCreate, { keepId: true });
    done++;
  }
  ui.notifications.info(`Shop item rules applied to ${done} items (world items and copies characters own). Situational bonuses are effects you toggle on the character.`);
  return done;
}

// ======================================================================================= 3. heist and factions
function trackerState() {
  return foundry.utils.mergeObject({ clocks: [], factions: [], heist: {} }, foundry.utils.deepClone(getS("tracker") ?? {}), { inplace: false });
}

async function saveTracker(state) {
  if (!game.user.isGM) return ui.notifications.warn("Only the GM changes the tracker.");
  await setS("tracker", state);
}

async function ensureHeistTable() {
  let table = game.tables.getName(HEIST_TABLE);
  if (table) return table;
  table = await RollTable.create({
    name: HEIST_TABLE, formula: "1d8", replacement: true, displayRoll: true,
    results: COMPLICATIONS.map((text, i) => ({ type: "text", name: text, description: text, text, range: [i + 1, i + 1], weight: 1 })),
  });
  return table;
}

async function heistPreset() {
  const s = trackerState();
  if (!s.clocks.find((c) => c.id === "heat")) s.clocks.push({ id: "heat", name: "Heat (the Lantern Clock)", value: 0, max: 6, visible: true, heat: true, table: HEIST_TABLE });
  if (!s.clocks.find((c) => c.id === "prep")) s.clocks.push({ id: "prep", name: "Prep", value: 2, max: 8, visible: true, counter: true });
  s.heist = { dexiosPaid: false, dexiosUsed: false, hoplitesMoved: false, ...(s.heist ?? {}) };
  await ensureHeistTable();
  await saveTracker(s);
}

/** Move a clock: clock("heat", 1). Applies the heist's rules to the Lantern Clock. Usable from Monk's Active Tiles (Run Code). */
async function clock(idOrName, delta = 1) {
  if (!game.user.isGM) return;
  const s = trackerState();
  const c = s.clocks.find((x) => x.id === idOrName || x.name === idOrName);
  if (!c) return ui.notifications.warn(`No clock called ${idOrName}.`);
  let d = Number(delta) || 0;
  const notes = [];
  if (c.heat && d > 0 && s.heist.dexiosPaid && !s.heist.dexiosUsed) {
    s.heist.dexiosUsed = true;
    d -= 1;
    notes.push("The first +1 Heat is ignored: Dexios was paid.");
  }
  const floor = c.heat && s.heist.hoplitesMoved ? 3 : 0;
  const before = c.value;
  c.value = Math.max(floor, Math.min(c.max, c.value + d));
  if (c.heat && c.value >= 3) s.heist.hoplitesMoved = true;
  await saveTracker(s);
  if (c.value === before && !notes.length) return;
  if (c.heat) {
    const rose = c.value > before;
    const content = `<p><strong>${esc(c.name)}: ${c.value} of ${c.max}</strong></p>${rose ? `<p>${esc(HEAT_LADDER[c.value] ?? "")}</p>` : ""}${notes.map((n) => `<p><em>${esc(n)}</em></p>`).join("")}`;
    ChatMessage.create({ content, whisper: c.visible ? [] : ChatMessage.getWhisperRecipients("GM") });
    if (rose) {
      const table = game.tables.getName(c.table ?? HEIST_TABLE) ?? (await ensureHeistTable());
      const draw = await table.draw({ displayChat: false });
      const text = draw.results.map((r) => r.description || r.name || r.text).join(" ");
      ChatMessage.create({ content: `<p><strong>Complication</strong> (Heat rose): ${text}</p>`, whisper: ChatMessage.getWhisperRecipients("GM") });
    }
    logSession("heat", `${c.name} ${before} to ${c.value}`);
  }
}

class TrackerApp extends foundry.applications.api.ApplicationV2 {
  static DEFAULT_OPTIONS = { id: "asetheria-tracker", classes: ["ase-tools-window"], window: { title: "Heist & Factions", icon: "fa-solid fa-fire", resizable: true }, position: { width: 520, height: "auto" } };
  static open() { (TrackerApp.instance ??= new TrackerApp()).render({ force: true }); }
  static refresh() { if (TrackerApp.instance?.rendered) TrackerApp.instance.render(); }

  async _renderHTML() {
    const s = trackerState();
    const gm = game.user.isGM;
    const clocks = s.clocks.filter((c) => gm || c.visible).map((c) => `
      <div class="ase-clock" data-id="${c.id}">
        <strong>${esc(c.name)}</strong>
        <div class="btns">${gm ? `<button type="button" data-a="dec" data-id="${c.id}">-1</button><button type="button" data-a="inc" data-id="${c.id}">+1</button><button type="button" data-a="vis" data-id="${c.id}" title="Show to players">${c.visible ? '<i class="fa-solid fa-eye"></i>' : '<i class="fa-solid fa-eye-slash"></i>'}</button><button type="button" data-a="delclock" data-id="${c.id}" title="Remove">x</button>` : ""}</div>
        <div class="pips">${Array.from({ length: c.max }, (_, i) => `<span class="pip${i < c.value ? " on" : ""}"></span>`).join("")} <span>${c.value} / ${c.max}</span></div>
        ${c.heat ? `<div class="now">${esc(HEAT_LADDER[c.value] ?? "")}</div>` : ""}
      </div>`).join("") || "<p class=\"hint\">No clocks yet.</p>";
    const heist = gm && s.clocks.some((c) => c.heat) ? `<div class="row">
      <label class="inline"><input type="checkbox" data-h="dexiosPaid" ${s.heist.dexiosPaid ? "checked" : ""}> Dexios paid (ignore the first +1 Heat)</label>
      <label class="inline"><input type="checkbox" data-h="hoplitesMoved" ${s.heist.hoplitesMoved ? "checked" : ""}> Hoplites have moved (Heat floor 3)</label></div>` : "";
    const factions = s.factions.filter((f) => gm || f.visible).map((f) => `<tr>
      <td>${esc(f.name)}</td><td class="ase-standing">${STANDING[String(f.standing)] ?? f.standing}</td>
      <td>${gm ? `<label class="inline"><input type="checkbox" data-a="intro" data-id="${f.id}" ${f.introduced ? "checked" : ""}> introduced</label>` : f.introduced ? "introduced" : ""}</td>
      <td class="btns">${gm ? `<button type="button" data-a="fdec" data-id="${f.id}">-</button><button type="button" data-a="finc" data-id="${f.id}">+</button><button type="button" data-a="fvis" data-id="${f.id}">${f.visible ? '<i class="fa-solid fa-eye"></i>' : '<i class="fa-solid fa-eye-slash"></i>'}</button><button type="button" data-a="fdel" data-id="${f.id}">x</button>` : ""}</td></tr>`).join("");
    const div = document.createElement("div");
    div.className = "ase-tools";
    div.innerHTML = `<fieldset><legend>Clocks</legend>${clocks}${heist}
      ${gm ? `<div class="row"><input type="text" name="clockName" placeholder="New clock name"><input type="number" name="clockMax" value="6" min="1" max="20" style="max-width:60px">
      <button type="button" data-a="addclock">Add clock</button><button type="button" data-a="heist">Aletheion Heist preset</button></div>` : ""}</fieldset>
      <fieldset><legend>Factions and houses</legend><table>${factions || '<tr><td class="hint">No standings yet.</td></tr>'}</table>
      ${gm ? `<div class="row"><input type="text" name="factionName" placeholder="House or faction"><button type="button" data-a="addfaction">Add</button><button type="button" data-a="houses">Add all shop houses</button></div>
      <p class="hint">"Introduced" unlocks that house's Grandmaster shop. Standings run Hostile, Unfriendly, Wary, Neutral, Friendly, Trusted, Allied.</p>` : ""}</fieldset>`;
    return div;
  }

  _replaceHTML(result, content) {
    content.replaceChildren(result);
    content.onclick = (e) => this.#onClick(e);
    content.onchange = (e) => this.#onChange(e);
  }

  async #onClick(e) {
    const b = e.target.closest("[data-a]");
    if (!b || !game.user.isGM || b.type === "checkbox") return;
    const a = b.dataset.a;
    const id = b.dataset.id;
    const s = trackerState();
    const root = this.element;
    try {
      if (a === "inc" || a === "dec") return clock(id, a === "inc" ? 1 : -1);
      if (a === "vis") { const c = s.clocks.find((x) => x.id === id); c.visible = !c.visible; }
      if (a === "delclock") s.clocks = s.clocks.filter((x) => x.id !== id);
      if (a === "addclock") {
        const name = root.querySelector('[name="clockName"]').value.trim();
        if (!name) return;
        s.clocks.push({ id: foundry.utils.randomID(), name, value: 0, max: Math.max(1, Number(root.querySelector('[name="clockMax"]').value) || 6), visible: true });
      }
      if (a === "heist") return heistPreset();
      const f = s.factions.find((x) => x.id === id);
      if (a === "finc" && f) f.standing = Math.min(3, f.standing + 1);
      if (a === "fdec" && f) f.standing = Math.max(-3, f.standing - 1);
      if (a === "fvis" && f) f.visible = !f.visible;
      if (a === "fdel") s.factions = s.factions.filter((x) => x.id !== id);
      if (a === "addfaction") {
        const name = root.querySelector('[name="factionName"]').value.trim();
        if (!name || s.factions.some((x) => x.name === name)) return;
        s.factions.push({ id: foundry.utils.randomID(), name, standing: 0, introduced: false, visible: true });
      }
      if (a === "houses") {
        const { merchants } = await load("merchants.json");
        for (const m of Object.values(merchants)) for (const h of m.houses) {
          if (!s.factions.some((x) => x.name === h.of)) s.factions.push({ id: foundry.utils.randomID(), name: h.of, standing: 0, introduced: false, visible: false });
        }
      }
      await saveTracker(s);
    } catch (err) { notifyError(err); }
  }

  async #onChange(e) {
    if (!game.user.isGM) return;
    const s = trackerState();
    if (e.target.dataset.h) { s.heist[e.target.dataset.h] = e.target.checked; return saveTracker(s); }
    if (e.target.dataset.a === "intro") {
      const f = s.factions.find((x) => x.id === e.target.dataset.id);
      if (f) { f.introduced = e.target.checked; await saveTracker(s); }
    }
  }
}

// ======================================================================================= 4. session log
async function logSession(type, text) {
  if (!isActiveGM()) return;
  const s = foundry.utils.deepClone(getS("session"));
  if (!s.start) return;
  s.events = [...(s.events ?? []), { t: new Date().toISOString(), type, text }].slice(-400);
  await setS("session", s);
}

Hooks.on("combatStart", (combat) => logSession("combat", `Combat began: ${combat.combatants.map((c) => c.name).join(", ")}`));
Hooks.on("deleteCombat", (combat) => {
  const down = combat.combatants.filter((c) => c.defeated || (c.actor?.system?.attributes?.hp?.value ?? 1) <= 0).map((c) => c.name);
  logSession("combat", `Combat ended after ${combat.round} rounds${down.length ? `; down: ${down.join(", ")}` : ""}`);
});

async function startSession() {
  await setS("session", { start: new Date().toISOString(), events: [] });
  ui.notifications.info("Session recording started: chat, rolls, combats and trades from now on go into the draft.");
}

function plain(htmlText) {
  const d = document.createElement("div");
  d.innerHTML = htmlText ?? "";
  return d.textContent.replace(/\s+/g, " ").trim();
}

async function draftSessionLog() {
  const s = getS("session");
  if (!s.start) throw new Error("Start a session first.");
  const since = new Date(s.start).getTime();
  const lines = [];
  const highlights = [];
  for (const m of game.messages.contents) {
    if ((m.timestamp ?? 0) < since || (m.whisper?.length && !m.whisper.every((id) => game.users.get(id)?.isGM === false))) continue;
    const who = m.speaker?.alias || m.author?.name || "Someone";
    const time = new Date(m.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    if (m.rolls?.length) {
      const r = m.rolls[0];
      const flavor = plain(m.flavor) || "a roll";
      const d20 = r.dice?.find((d) => d.faces === 20)?.results?.find((x) => x.active !== false)?.result;
      lines.push(`${time} · ${who}: ${flavor}, ${r.total}`);
      if (d20 === 20) highlights.push(`${who} rolled a natural 20 (${flavor}).`);
      if (d20 === 1) highlights.push(`${who} rolled a natural 1 (${flavor}).`);
    } else {
      const text = plain(m.content);
      if (text) lines.push(`${time} · ${who}: ${text.slice(0, 280)}`);
    }
  }
  const events = s.events ?? [];
  const list = (arr) => (arr.length ? `<ul>${arr.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : "<p>None.</p>");
  const cal = getS("calendar");
  const worldDate = cal?.calendar ? formatDate(cal.calendar.config, cal.calendar.current) : "";
  const name = `Session of ${new Date(s.start).toLocaleDateString()}${worldDate ? ` (${worldDate})` : ""}`;
  const content = `<h2>Summary</h2><p><em>Write the summary here, then push it with Asetheria Codex Sync.</em></p>
    <h2>Combats</h2>${list(events.filter((e) => e.type === "combat").map((e) => e.text))}
    <h2>Loot and purchases</h2>${list(events.filter((e) => e.type === "trade").map((e) => e.text))}
    <h2>Heat and clocks</h2>${list(events.filter((e) => e.type === "heat").map((e) => e.text))}
    <h2>Highlights</h2>${list(highlights)}
    <h2>Timeline</h2>${list(lines.slice(-300))}`;
  let folder = game.folders.find((f) => f.type === "JournalEntry" && f.name === SESSION_FOLDER && !f.folder);
  if (!folder) folder = await Folder.create({ type: "JournalEntry", name: SESSION_FOLDER });
  const j = await JournalEntry.create({ name, folder: folder.id, ownership: { default: CONST.DOCUMENT_OWNERSHIP_LEVELS.NONE }, pages: [{ name: "Log", type: "text", text: { content } }] });
  j.sheet.render(true);
  ui.notifications.info(`Drafted "${name}" from ${lines.length} chat lines and ${events.length} events. Edit it, give players access if you want it public, then push with the codex sync.`);
  return j;
}

// ======================================================================================= 5. bestiary
const TYPE_LABELS = { aberration: "Aberrations", beast: "Beasts", celestial: "Celestials", construct: "Constructs", dragon: "Dragons", elemental: "Elementals", fey: "Fey", fiend: "Fiends", giant: "Giants", humanoid: "Humanoids", monstrosity: "Monstrosities", ooze: "Oozes", plant: "Plants", undead: "Undead", custom: "Other" };

async function importBestiary() {
  const index = await load("bestiary/index.json");
  const CC = foundry.documents?.collections?.CompendiumCollection ?? globalThis.CompendiumCollection;
  let pack = game.packs.get("world.asetheria-bestiary");
  if (!pack) pack = await CC.createCompendium({ label: "Asetheria Bestiary", name: "asetheria-bestiary", type: "Actor", packageType: "world" });
  // Creature notes carry DM hooks: the compendium is for the GM only (drag a creature onto a scene to use it).
  try { await pack.configure({ ownership: { PLAYER: "NONE", TRUSTED: "NONE", ASSISTANT: "OWNER" } }); } catch (err) { console.warn(MOD, "bestiary ownership", err); }
  const have = new Set((await pack.getIndex()).map((e) => e._id));
  const folders = new Map(pack.folders.map((f) => [f.name, f.id]));
  const folderFor = async (type) => {
    const name = TYPE_LABELS[type] ?? "Other";
    if (!folders.has(name)) folders.set(name, (await Folder.create({ name, type: "Actor" }, { pack: pack.collection })).id);
    return folders.get(name);
  };
  let made = 0;
  const note = ui.notifications.info(`Importing ${index.count} creatures into the Asetheria Bestiary compendium…`, { progress: true });
  for (let f = 0; f < index.files.length; f++) {
    const chunk = await load(`bestiary/${index.files[f]}`);
    const fresh = chunk.filter((a) => !have.has(a._id));
    for (const a of fresh) a.folder = await folderFor(a.system?.details?.type?.value);
    for (let i = 0; i < fresh.length; i += 50) {
      await Actor.createDocuments(fresh.slice(i, i + 50), { pack: pack.collection, keepId: true });
      made += Math.min(50, fresh.length - i);
    }
    note?.update?.({ pct: (f + 1) / index.files.length, message: `Imported ${made} creatures` });
    cache.delete(`bestiary/${index.files[f]}`);
  }
  ui.notifications.info(`Asetheria Bestiary: ${made} creatures imported (${have.size} were already there). Open it from the Compendium tab and drag creatures onto a scene.`);
  return made;
}

// ======================================================================================= 6. calendar and travel
function yearLength(cfg) { return cfg.months.reduce((n, m) => n + m.days, 0); }
function toDay(cfg, d) { let before = 0; for (let i = 0; i < d.month - 1; i++) before += cfg.months[i].days; return (d.year - 1) * yearLength(cfg) + before + d.day - 1; }
function formatDate(cfg, d) {
  if (!cfg || !d) return "";
  const n = toDay(cfg, d);
  const wd = cfg.weekdays?.length ? cfg.weekdays[(((cfg.firstWeekday ?? 0) + n) % cfg.weekdays.length + cfg.weekdays.length) % cfg.weekdays.length] : "";
  return `${wd ? `${wd}, ` : ""}${d.day} ${cfg.months[d.month - 1]?.name ?? d.month}, ${d.year}${cfg.yearLabel ? ` ${cfg.yearLabel}` : ""}`;
}

async function syncRequest(path, opts) {
  const api = game.modules.get(SYNC)?.api;
  if (!api?.request) throw new Error("Enable Asetheria Codex Sync and set its token to use the calendar.");
  return api.request(path, opts);
}

async function refreshCalendar() {
  const data = await syncRequest("/api/foundry/calendar?scope=dm");
  if (!data.calendar) throw new Error("The codex website has no calendar set up yet (Calendar page on the site).");
  await setS("calendar", { calendar: data.calendar, events: data.events ?? [], fetchedAt: new Date().toISOString() });
  return data;
}

async function advanceDays(days, reason = "") {
  const res = await syncRequest("/api/foundry/calendar/advance", { method: "POST", body: { days } });
  const cal = foundry.utils.deepClone(getS("calendar") ?? {});
  cal.calendar = res.calendar;
  await setS("calendar", cal);
  if (days > 0) await resetMerchantCaps(false);
  const when = formatDate(res.calendar.config, res.calendar.current);
  ChatMessage.create({ content: `<p><i class="fa-solid fa-calendar-days"></i> ${days} day${days === 1 ? "" : "s"} pass${days === 1 ? "es" : ""}${reason ? ` (${esc(reason)})` : ""}. It is now <strong>${esc(when)}</strong>.</p>` });
  for (const e of eventsOn(res.calendar, cal.events ?? [], 0)) {
    ChatMessage.create({ content: `<p><strong>Today:</strong> ${esc(e.name)}${e.summary ? `. ${esc(e.summary)}` : ""}</p>`, whisper: e.visibility === "secret" ? ChatMessage.getWhisperRecipients("GM") : [] });
  }
  return res.calendar;
}

function eventsOn(calendar, events, within) {
  const cfg = calendar.config;
  const today = toDay(cfg, calendar.current);
  const len = yearLength(cfg);
  return events.filter((e) => {
    // Festivals recur every year on their month and day; dated history does not.
    const sameYear = { ...e.start, year: calendar.current.year };
    let n = toDay(cfg, sameYear);
    if (n < today) n += len;
    return n - today >= 0 && n - today <= within;
  });
}

function shortestPath(routes, from, to, mode, allowSea) {
  const graph = new Map();
  for (const r of routes) {
    if (!allowSea && (r.kind === "sea")) continue;
    const days = r.kind === "sea" || r.kind === "river" ? r.foot : mode === "mounted" ? r.mounted : r.foot;
    for (const [a, b] of [[r.a, r.b], [r.b, r.a]]) {
      if (!graph.has(a)) graph.set(a, []);
      graph.get(a).push({ to: b, days, r });
    }
  }
  const dist = new Map([[from, 0]]);
  const prev = new Map();
  const todo = new Set([from]);
  while (todo.size) {
    const u = [...todo].reduce((x, y) => (dist.get(x) <= dist.get(y) ? x : y));
    todo.delete(u);
    if (u === to) break;
    for (const e of graph.get(u) ?? []) {
      const nd = dist.get(u) + e.days;
      if (nd < (dist.get(e.to) ?? Infinity)) { dist.set(e.to, nd); prev.set(e.to, { from: u, e }); todo.add(e.to); }
    }
  }
  if (!dist.has(to)) return null;
  const legs = [];
  for (let at = to; at !== from; at = prev.get(at).from) legs.unshift({ from: prev.get(at).from, to: at, ...prev.get(at).e });
  return { days: dist.get(to), legs };
}

async function travel({ from, to, mode = "foot", allowSea = true, roll = true }) {
  const { routes } = await load("routes.json");
  const path = shortestPath(routes, from, to, mode, allowSea);
  if (!path) throw new Error(`No known road from ${from} to ${to}.`);
  const days = Math.max(1, Math.ceil(path.days));
  const chance = Math.max(1, getS("encounterChance") || 6);
  const found = [];
  if (roll) {
    let day = 0;
    for (const leg of path.legs) {
      const legDays = Math.max(1, Math.ceil(leg.days));
      for (let i = 0; i < legDays; i++) {
        day++;
        if (rand(1, chance) !== 1) continue;
        const tableName = leg.r.tables.find((t) => game.tables.getName(t));
        if (!tableName) { found.push(`Day ${day} on ${leg.r.route}: an encounter (no "${leg.r.tables[0]}" table imported yet).`); continue; }
        const draw = await game.tables.getName(tableName).draw({ displayChat: false });
        found.push(`Day ${day} on ${leg.r.route}: ${draw.results.map((r) => r.description || r.name || r.text).join(" ")}`);
      }
    }
  }
  const legsText = path.legs.map((l) => `<li>${esc(l.from)} to ${esc(l.to)}: ${l.days} day${l.days === 1 ? "" : "s"} by ${esc(l.r.route)}${l.r.kind === "sea" ? " (sea)" : ""}</li>`).join("");
  ChatMessage.create({ content: `<p><strong>Travel:</strong> ${esc(from)} to ${esc(to)}, ${mode === "mounted" ? "mounted" : "on foot"}, about ${days} days.</p><ul>${legsText}</ul>` });
  if (found.length) ChatMessage.create({ content: `<p><strong>Encounters on the road</strong></p><ul>${found.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>`, whisper: ChatMessage.getWhisperRecipients("GM") });
  await advanceDays(days, `travel from ${from} to ${to}`);
  return { days, legs: path.legs.length, encounters: found.length };
}

class CalendarApp extends foundry.applications.api.ApplicationV2 {
  static DEFAULT_OPTIONS = { id: "asetheria-calendar", window: { title: "Asetheria Calendar", icon: "fa-solid fa-calendar-days", resizable: true }, position: { width: 520, height: "auto" } };
  static open() { (CalendarApp.instance ??= new CalendarApp()).render({ force: true }); }
  static refresh() { if (CalendarApp.instance?.rendered) CalendarApp.instance.render(); }

  async _renderHTML() {
    const gm = game.user.isGM;
    const cal = getS("calendar");
    const div = document.createElement("div");
    div.className = "ase-tools";
    if (!cal?.calendar) {
      div.innerHTML = `<p>No calendar yet.</p>${gm ? '<button type="button" data-a="refresh"><i class="fa-solid fa-download"></i> Load it from the codex</button>' : ""}`;
      return div;
    }
    const c = cal.calendar;
    const upcoming = eventsOn(c, (cal.events ?? []).filter((e) => gm || e.visibility !== "secret"), 30).slice(0, 10)
      .map((e) => `<li>${esc(formatDate(c.config, { ...e.start, year: c.current.year }))}: ${esc(e.name)}</li>`).join("");
    let travelHtml = "";
    if (gm) {
      const { routes } = await load("routes.json");
      const places = [...new Set(routes.flatMap((r) => [r.a, r.b]))].sort();
      const opts = places.map((p) => `<option>${esc(p)}</option>`).join("");
      travelHtml = `<fieldset><legend>Travel</legend>
        <div class="row"><label>From <select name="from">${opts}</select></label><label>To <select name="to">${opts}</select></label></div>
        <div class="row"><label>Going <select name="mode"><option value="foot">On foot or with wagons</option><option value="mounted">Mounted</option></select></label>
        <label class="inline"><input type="checkbox" name="sea" checked> Ships allowed</label><label class="inline"><input type="checkbox" name="roll" checked> Roll encounters</label></div>
        <div class="btns"><button type="button" data-a="plan"><i class="fa-solid fa-route"></i> Plan</button><button type="button" data-a="go"><i class="fa-solid fa-person-walking"></i> Travel</button></div>
        <div class="plan hint"></div></fieldset>`;
    }
    div.innerHTML = `<p class="ase-date">${esc(formatDate(c.config, c.current))}</p>
      ${gm ? `<div class="btns"><button type="button" data-a="adv" data-d="1">+1 day</button><button type="button" data-a="adv" data-d="7">+1 week</button><input type="number" name="days" value="1" style="max-width:70px"><button type="button" data-a="advn">Move days</button><button type="button" data-a="refresh" title="Reload from the codex"><i class="fa-solid fa-rotate"></i></button></div>` : ""}
      <fieldset><legend>The next 30 days</legend>${upcoming ? `<ul>${upcoming}</ul>` : '<p class="hint">Nothing on the calendar.</p>'}</fieldset>${travelHtml}`;
    return div;
  }

  _replaceHTML(result, content) {
    content.replaceChildren(result);
    content.onclick = (e) => this.#onClick(e);
  }

  async #onClick(e) {
    const b = e.target.closest("[data-a]");
    if (!b || !game.user.isGM) return;
    const root = this.element;
    try {
      const a = b.dataset.a;
      if (a === "refresh") { await refreshCalendar(); return; }
      if (a === "adv") return advanceDays(Number(b.dataset.d));
      if (a === "advn") return advanceDays(Number(root.querySelector('[name="days"]').value) || 0);
      const from = root.querySelector('[name="from"]')?.value;
      const to = root.querySelector('[name="to"]')?.value;
      const mode = root.querySelector('[name="mode"]')?.value;
      const allowSea = root.querySelector('[name="sea"]')?.checked;
      if (a === "plan") {
        const { routes } = await load("routes.json");
        const p = shortestPath(routes, from, to, mode, allowSea);
        root.querySelector(".plan").innerHTML = p ? `About ${Math.ceil(p.days)} days: ${p.legs.map((l) => `${esc(l.from)} to ${esc(l.to)} (${l.days} d, ${esc(l.r.route)})`).join("; ")}` : "No known road between those two.";
      }
      if (a === "go") await travel({ from, to, mode, allowSea, roll: root.querySelector('[name="roll"]')?.checked });
    } catch (err) { notifyError(err); }
  }
}
