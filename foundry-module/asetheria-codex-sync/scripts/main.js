// Asetheria Codex Sync — Foundry VTT v13/v14.
// Pull: codex entries -> journals (folder "Asetheria Codex/<kind>"), links between them as @UUID.
// Push: journals in the session-log folder -> codex "session" entries; player characters -> their web sheets.
// The site URL and token are CLIENT settings (this browser only), so players never receive the token.

const MOD = "asetheria-codex-sync";
const ROOT_FOLDER = "Asetheria Codex";
const PAGE_SIZE = 200;
const DEFAULT_KINDS = ["empire", "location", "npc", "family", "organization", "faction", "deity", "pantheon", "item", "quest", "lore", "system", "event", "note", "ore", "flora", "fauna", "table", "session"];
const ALL_KINDS = [...DEFAULT_KINDS, "creature", "rule"];
const KIND_LABEL = {
  empire: "Empires", location: "Locations", npc: "People", family: "Families & Houses", organization: "Organizations",
  faction: "Factions", deity: "Deities", pantheon: "Pantheons", item: "Items", quest: "Quests", lore: "Lore",
  system: "Systems", event: "Events", note: "Notes", ore: "Ores & Materials", flora: "Flora", fauna: "Fauna",
  table: "Tables", session: "Session Logs (codex)", creature: "Bestiary", rule: "Rules & Spells",
};

// ----------------------------------------------------------------------------------- settings
Hooks.once("init", () => {
  const client = (key, data) => game.settings.register(MOD, key, { scope: "client", config: false, ...data });
  client("siteUrl", { type: String, default: "https://asetheria-web.netlify.app" });
  client("token", { type: String, default: "" });
  client("scope", { type: String, default: "dm" });
  client("kinds", { type: Array, default: DEFAULT_KINDS });
  client("playersRead", { type: Boolean, default: true });
  client("sessionFolder", { type: String, default: "Session Logs" });
  client("autoPushCharacters", { type: Boolean, default: false });
  client("lastPull", { type: Object, default: {} });
  game.settings.registerMenu(MOD, "panel", {
    name: "Asetheria Codex Sync", label: "Open the sync panel", icon: "fa-solid fa-book-atlas",
    hint: "Connect to the codex website, pull the codex into journals, and push session logs and characters back.",
    type: SyncPanelLauncher, restricted: true,
  });
});

Hooks.once("ready", () => {
  game.modules.get(MOD).api = { openPanel, pull, pushSessions, pushCharacters, testConnection, importRollTables, request: (path, opts) => api(path, opts) };
});

/** A settings-menu entry has to be an Application class; this one just opens the dialog. */
class SyncPanelLauncher extends foundry.applications.api.ApplicationV2 {
  async render() { openPanel(); return this; }
}

// Journal sidebar button (GM only).
Hooks.on("renderJournalDirectory", (app, html) => {
  if (!game.user.isGM) return;
  const root = html instanceof HTMLElement ? html : html[0];
  if (!root || root.querySelector(".asetheria-sync-button")) return;
  const actions = root.querySelector(".header-actions") ?? root.querySelector(".directory-header");
  if (!actions) return;
  const button = document.createElement("button");
  button.type = "button";
  button.className = "asetheria-sync-button";
  button.innerHTML = '<i class="fa-solid fa-book-atlas"></i> Asetheria Codex';
  button.addEventListener("click", () => openPanel());
  actions.append(button);
});

const get = (k) => game.settings.get(MOD, k);
const set = (k, v) => game.settings.set(MOD, k, v);
const esc = (s) => foundry.utils.escapeHTML(String(s ?? ""));

// ----------------------------------------------------------------------------------- the panel
async function openPanel() {
  if (!game.user.isGM) return ui.notifications.warn("Only the Gamemaster can sync the codex.");
  const kinds = new Set(get("kinds"));
  const kindBoxes = ALL_KINDS.map((k) => `<label style="display:inline-flex;gap:4px;align-items:center;width:32%"><input type="checkbox" name="kind" value="${k}" ${kinds.has(k) ? "checked" : ""}> ${KIND_LABEL[k]}</label>`).join("");
  const content = `
    <div style="display:grid;gap:8px">
      <label>Codex website <input type="url" name="siteUrl" value="${esc(get("siteUrl"))}" required></label>
      <label>Sync token <input type="password" name="token" value="${esc(get("token"))}" autocomplete="off" placeholder="FOUNDRY_SYNC_TOKEN from the site"></label>
      <p style="margin:0;font-size:12px;opacity:.8">Stored in this browser only. Players never receive it.</p>
      <fieldset><legend>Pull the codex into journals</legend>
        <label><input type="radio" name="scope" value="dm" ${get("scope") === "dm" ? "checked" : ""}> DM view (secret entries hidden from players, DM notes and secret blocks included)</label><br>
        <label><input type="radio" name="scope" value="player" ${get("scope") === "player" ? "checked" : ""}> Players' view only (nothing secret is downloaded)</label><br>
        <label><input type="checkbox" name="playersRead" ${get("playersRead") ? "checked" : ""}> Players can read the public entries</label>
        <div style="margin-top:6px">${kindBoxes}</div>
        <p style="margin:4px 0 0;font-size:12px;opacity:.8">The Bestiary (2,400+) and Rules & Spells (1,600+) are large; leave them off unless you need them in Foundry.</p>
      </fieldset>
      <fieldset><legend>Push to the codex</legend>
        <label>Session-log folder <input type="text" name="sessionFolder" value="${esc(get("sessionFolder"))}"></label>
        <label><input type="checkbox" name="autoPushCharacters" ${get("autoPushCharacters") ? "checked" : ""}> Push player characters automatically when they change</label>
      </fieldset>
    </div>`;
  const save = async (form, dialog) => {
    // Read the inputs directly: works whatever form wrapper this Foundry version gives the dialog.
    const root = form ?? dialog?.element ?? document;
    const value = (name) => root.querySelector(`[name="${name}"]`)?.value ?? "";
    const clean = (v) => String(v).trim().replace(/^["']+|["']+$/g, "").trim();
    const fd = {
      siteUrl: value("siteUrl"), token: value("token"), sessionFolder: value("sessionFolder"),
      scope: root.querySelector('input[name="scope"]:checked')?.value ?? "dm",
      playersRead: root.querySelector('input[name="playersRead"]')?.checked ?? true,
      autoPushCharacters: root.querySelector('input[name="autoPushCharacters"]')?.checked ?? false,
    };
    await set("siteUrl", clean(fd.siteUrl).replace(/\/+$/, ""));
    await set("token", clean(fd.token));
    await set("scope", fd.scope === "player" ? "player" : "dm");
    await set("playersRead", Boolean(fd.playersRead));
    await set("sessionFolder", String(fd.sessionFolder ?? "Session Logs").trim() || "Session Logs");
    await set("autoPushCharacters", Boolean(fd.autoPushCharacters));
    const chosen = [...root.querySelectorAll('input[name="kind"]:checked')].map((i) => i.value);
    await set("kinds", chosen.length ? chosen : DEFAULT_KINDS);
  };
  const action = await foundry.applications.api.DialogV2.wait({
    window: { title: "Asetheria Codex Sync", icon: "fa-solid fa-book-atlas" },
    position: { width: 640 },
    content,
    rejectClose: false,
    buttons: [
      { action: "test", label: "Test connection", icon: "fa-solid fa-plug", callback: async (e, b, d) => (await save(b.form, d), "test") },
      { action: "pull", label: "Pull changes", icon: "fa-solid fa-download", default: true, callback: async (e, b, d) => (await save(b.form, d), "pull") },
      { action: "full", label: "Full re-pull", icon: "fa-solid fa-arrows-rotate", callback: async (e, b, d) => (await save(b.form, d), "full") },
      { action: "sessions", label: "Push session logs", icon: "fa-solid fa-upload", callback: async (e, b, d) => (await save(b.form, d), "sessions") },
      { action: "characters", label: "Push characters", icon: "fa-solid fa-user-shield", callback: async (e, b, d) => (await save(b.form, d), "characters") },
    ],
  });
  try {
    if (action === "test") await testConnection();
    else if (action === "pull") await pull({ full: false });
    else if (action === "full") await pull({ full: true });
    else if (action === "sessions") await pushSessions();
    else if (action === "characters") await pushCharacters();
  } catch (err) {
    console.error(MOD, err);
    ui.notifications.error(`Asetheria Codex Sync: ${err.message}`);
  }
}

// ----------------------------------------------------------------------------------- HTTP
async function api(path, { method = "GET", body } = {}) {
  const site = String(get("siteUrl") ?? "").replace(/\/+$/, "");
  const token = get("token");
  if (!site) throw new Error("The codex website address is empty. Open the panel and enter it (https://asetheria-web.netlify.app).");
  if (!token) throw new Error("The sync token is empty. Paste the same FOUNDRY_SYNC_TOKEN you saved in Netlify into the panel's Sync token box, then press Test connection.");
  let res;
  try {
    res = await fetch(`${site}${path}`, {
      method,
      headers: { Authorization: `Bearer ${token}`, ...(body ? { "Content-Type": "application/json" } : {}) },
      body: body ? JSON.stringify(body) : undefined,
      cache: "no-store",
    });
  } catch {
    throw new Error(`Could not reach ${site}. Check the address, and that ${window.location.origin} is in the site's FOUNDRY_ORIGINS.`);
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error ?? `The site answered ${res.status}.`);
  return data;
}

function progress(label) {
  try {
    const n = ui.notifications.info(label, { progress: true });
    return { update: (pct, message) => n.update({ pct, message }), done: () => n.update({ pct: 1 }) };
  } catch {
    return { update: () => {}, done: () => {} };
  }
}

async function testConnection() {
  const data = await api("/api/foundry/ping");
  const scope = get("scope");
  const counts = data.counts?.[scope] ?? {};
  const chosen = get("kinds").reduce((n, k) => n + (counts[k] ?? 0), 0);
  ui.notifications.info(`Connected to the codex. A ${scope === "dm" ? "DM" : "players'"} pull of the chosen sections brings ${chosen.toLocaleString()} entries.`);
  return data;
}

// ----------------------------------------------------------------------------------- pull
async function folderFor(name, parent = null) {
  return game.folders.find((f) => f.type === "JournalEntry" && f.name === name && (f.folder?.id ?? null) === parent)
    ?? (await Folder.create({ type: "JournalEntry", name, folder: parent }));
}

/** Rewrites the codex's wiki links: synced pages become @UUID links, the rest open on the website. */
function relink(html, uuidBySlug, site) {
  return html.replace(/<a class="wikilink" href="\/codex\/entry\/([^"]+)"[^>]*>([\s\S]*?)<\/a>/g, (_, rawSlug, label) => {
    const slug = decodeURIComponent(rawSlug);
    const uuid = uuidBySlug.get(slug);
    const text = label.replace(/<[^>]+>/g, "").replace(/[\]{}]/g, "");
    return uuid ? `@UUID[${uuid}]{${text}}` : `<a href="${site}/codex/entry/${rawSlug}" target="_blank" rel="noopener">${label}</a>`;
  });
}

function pageContent(entry, uuidBySlug, site) {
  const parent = entry.parent
    ? `<p><strong>Part of:</strong> ${uuidBySlug.has(entry.parent.slug) ? `@UUID[${uuidBySlug.get(entry.parent.slug)}]{${entry.parent.name.replace(/[\]{}]/g, "")}}` : esc(entry.parent.name)}</p>`
    : "";
  const summary = entry.summary ? `<p><em>${esc(entry.summary)}</em></p>` : "";
  const facts = Object.entries(entry.fields ?? {}).filter(([k, v]) => v && !["aliases", "foundryId", "statblock"].includes(k)).slice(0, 12);
  const factList = facts.length ? `<ul>${facts.map(([k, v]) => `<li><strong>${esc(k.replace(/([A-Z])/g, " $1").replace(/^./, (c) => c.toUpperCase()))}:</strong> ${esc(v)}</li>`).join("")}</ul>` : "";
  const link = `<p style="font-size:12px"><a href="${site}/codex/entry/${encodeURIComponent(entry.slug)}" target="_blank" rel="noopener">Open in the codex</a></p>`;
  return summary + parent + factList + relink(entry.html, uuidBySlug, site) + link;
}

async function pull({ full }) {
  if (!game.user.isGM) throw new Error("Only the Gamemaster can pull the codex.");
  const scope = get("scope");
  const kinds = get("kinds");
  const site = String(get("siteUrl")).replace(/\/+$/, "");
  const lastPull = foundry.utils.deepClone(get("lastPull") ?? {});
  const since = full ? null : lastPull[scope] ?? null;
  const OBSERVER = CONST.DOCUMENT_OWNERSHIP_LEVELS.OBSERVER;
  const NONE = CONST.DOCUMENT_OWNERSHIP_LEVELS.NONE;
  const readable = get("playersRead");

  // 1. Download every changed entry.
  const bar = progress("Pulling the codex…");
  const fetched = [];
  let offset = 0;
  let total = 0;
  while (offset !== null) {
    const qs = new URLSearchParams({ scope, kinds: kinds.join(","), offset: String(offset), limit: String(PAGE_SIZE) });
    if (since) qs.set("since", since);
    const page = await api(`/api/foundry/entries?${qs}`);
    total = page.total;
    fetched.push(...page.entries);
    offset = page.nextOffset;
    bar.update(total ? (fetched.length / total) * 0.5 : 0.5, `Downloaded ${fetched.length.toLocaleString()} of ${total.toLocaleString()}`);
  }
  if (!fetched.length) {
    bar.done();
    return ui.notifications.info("The codex journals are already up to date.");
  }

  // 2. Every synced page gets a known id before anything is written, so links resolve in one pass.
  const existing = new Map(game.journal.filter((j) => j.getFlag(MOD, "slug")).map((j) => [j.getFlag(MOD, "slug"), j]));
  const uuidBySlug = new Map([...existing].map(([slug, j]) => [slug, j.uuid]));
  const newIds = new Map();
  for (const e of fetched) {
    if (!existing.has(e.slug)) {
      const id = foundry.utils.randomID();
      newIds.set(e.slug, id);
      uuidBySlug.set(e.slug, `JournalEntry.${id}`);
    }
  }

  const root = await folderFor(ROOT_FOLDER);
  const folders = new Map();
  const folderId = async (kind) => {
    if (!folders.has(kind)) folders.set(kind, (await folderFor(KIND_LABEL[kind] ?? kind, root.id)).id);
    return folders.get(kind);
  };
  const ownershipFor = (e) => ({ default: e.visibility !== "secret" && readable ? OBSERVER : NONE });

  // 3. Create the new journals in batches.
  const creates = [];
  for (const e of fetched) {
    if (!newIds.has(e.slug)) continue;
    const pages = [{ name: e.name, type: "text", text: { content: pageContent(e, uuidBySlug, site) }, flags: { [MOD]: { role: "codex" } }, sort: 100 }];
    if (e.dmHtml) pages.push({ name: "DM notes", type: "text", text: { content: relink(e.dmHtml, uuidBySlug, site) }, ownership: { default: NONE }, flags: { [MOD]: { role: "dm" } }, sort: 200 });
    creates.push({
      _id: newIds.get(e.slug), name: e.name, folder: await folderId(e.kind), ownership: ownershipFor(e), pages,
      flags: { [MOD]: { slug: e.slug, kind: e.kind, updatedAt: e.updatedAt, scope } },
    });
  }
  for (let i = 0; i < creates.length; i += 100) {
    await JournalEntry.createDocuments(creates.slice(i, i + 100), { keepId: true });
    bar.update(0.5 + (i / Math.max(creates.length, 1)) * 0.3, `Created ${Math.min(i + 100, creates.length).toLocaleString()} journals`);
  }

  // 4. Update the ones that changed on the site.
  let updated = 0;
  const toUpdate = fetched.filter((e) => existing.has(e.slug) && (full || existing.get(e.slug).getFlag(MOD, "updatedAt") !== e.updatedAt));
  for (const e of toUpdate) {
    const j = existing.get(e.slug);
    await j.update({ name: e.name, folder: await folderId(e.kind), ownership: ownershipFor(e), [`flags.${MOD}`]: { slug: e.slug, kind: e.kind, updatedAt: e.updatedAt, scope } });
    const codex = j.pages.find((p) => p.getFlag(MOD, "role") === "codex");
    const dm = j.pages.find((p) => p.getFlag(MOD, "role") === "dm");
    const content = pageContent(e, uuidBySlug, site);
    if (codex) await codex.update({ name: e.name, "text.content": content });
    else await j.createEmbeddedDocuments("JournalEntryPage", [{ name: e.name, type: "text", text: { content }, flags: { [MOD]: { role: "codex" } }, sort: 100 }]);
    if (e.dmHtml) {
      const dmContent = relink(e.dmHtml, uuidBySlug, site);
      if (dm) await dm.update({ "text.content": dmContent });
      else await j.createEmbeddedDocuments("JournalEntryPage", [{ name: "DM notes", type: "text", text: { content: dmContent }, ownership: { default: NONE }, flags: { [MOD]: { role: "dm" } }, sort: 200 }]);
    } else if (dm) await dm.delete();
    updated++;
    if (updated % 25 === 0) bar.update(0.8 + (updated / toUpdate.length) * 0.2, `Updated ${updated} journals`);
  }

  const newest = fetched.reduce((m, e) => (e.updatedAt > m ? e.updatedAt : m), since ?? "");
  lastPull[scope] = newest;
  await set("lastPull", lastPull);
  bar.done();
  ui.notifications.info(`Codex pulled: ${creates.length} new journals, ${updated} updated.`);
  return { created: creates.length, updated };
}

// ----------------------------------------------------------------------------------- push: session logs
/** Foundry journal HTML -> the codex's Markdown. @UUID links to synced codex pages become [[wiki links]]. */
function htmlToMarkdown(html) {
  const withLinks = String(html ?? "").replace(/@UUID\[([^\]]+)\](?:\{([^}]*)\})?/g, (_, uuid, label) => {
    const doc = fromUuidSync(uuid);
    const slug = doc?.getFlag?.(MOD, "slug") ?? doc?.parent?.getFlag?.(MOD, "slug");
    const name = doc?.name ?? label ?? "";
    return slug ? `[[${name}${label && label !== name ? `|${label}` : ""}]]` : label || name;
  });
  const dom = new DOMParser().parseFromString(`<div>${withLinks}</div>`, "text/html").body.firstChild;
  const inline = (n) => [...n.childNodes].map((c) => {
    if (c.nodeType === 3) return c.textContent.replace(/\s+/g, " ");
    if (c.nodeType !== 1) return "";
    const t = c.tagName.toLowerCase();
    const inner = inline(c);
    if (t === "strong" || t === "b") return inner.trim() ? `**${inner.trim()}**` : "";
    if (t === "em" || t === "i") return inner.trim() ? `*${inner.trim()}*` : "";
    if (t === "br") return "  \n";
    if (t === "a") return c.getAttribute("href")?.startsWith("http") ? `[${inner}](${c.getAttribute("href")})` : inner;
    return inner;
  }).join("");
  const block = (n) => [...n.childNodes].map((c) => {
    if (c.nodeType === 3) return c.textContent.trim();
    if (c.nodeType !== 1) return "";
    const t = c.tagName.toLowerCase();
    if (t === "section" && c.classList.contains("secret")) return ""; // GM secrets stay in Foundry
    if (/^h[1-6]$/.test(t)) return `${"#".repeat(Math.min(6, Number(t[1]) + 1))} ${inline(c).trim()}`;
    if (t === "p") return inline(c).trim();
    if (t === "ul" || t === "ol") return [...c.children].map((li, i) => `${t === "ul" ? "-" : `${i + 1}.`} ${inline(li).trim()}`).join("\n");
    if (t === "blockquote") return block(c).split("\n").map((l) => `> ${l}`).join("\n");
    if (t === "table") return [...c.querySelectorAll("tr")].map((tr, i) => {
      const cells = [...tr.children].map((td) => inline(td).trim().replace(/\|/g, "/"));
      return `| ${cells.join(" | ")} |${i === 0 ? `\n|${cells.map(() => "---|").join("")}` : ""}`;
    }).join("\n");
    if (t === "hr") return "---";
    return block(c);
  }).filter((s) => s && s.trim()).join("\n\n");
  return block(dom).trim();
}

async function pushSessions() {
  const name = get("sessionFolder");
  const top = game.folders.filter((f) => f.type === "JournalEntry" && f.name === name);
  if (!top.length) throw new Error(`There is no journal folder called "${name}".`);
  const ids = new Set(top.flatMap((f) => [f.id, ...f.getSubfolders(true).map((s) => s.id)]));
  const journals = game.journal.filter((j) => j.folder && ids.has(j.folder.id) && !j.getFlag(MOD, "slug"));
  if (!journals.length) throw new Error(`The "${name}" folder has no journals to push.`);
  const OBSERVER = CONST.DOCUMENT_OWNERSHIP_LEVELS.OBSERVER;
  const sessions = journals.map((j) => {
    const pages = j.pages.contents.filter((p) => p.type === "text").sort((a, b) => a.sort - b.sort);
    const body = pages.map((p) => (pages.length > 1 ? `## ${p.name}\n\n` : "") + htmlToMarkdown(p.text?.content ?? "")).join("\n\n").slice(0, 100000);
    const firstLine = body.split("\n").find((l) => l.trim() && !l.startsWith("#")) ?? "";
    return {
      foundryId: j.uuid, name: j.name.slice(0, 200), body: body || "(empty session log)",
      summary: firstLine.replace(/[*#>[\]]/g, "").slice(0, 300),
      visibility: (j.ownership?.default ?? 0) >= OBSERVER ? "public" : "secret",
    };
  });
  const tally = { created: 0, updated: 0, unchanged: 0 };
  for (let i = 0; i < sessions.length; i += 25) {
    const res = await api("/api/foundry/sessions", { method: "POST", body: { sessions: sessions.slice(i, i + 25) } });
    for (const r of res.results) tally[r.state]++;
  }
  ui.notifications.info(`Session logs pushed: ${tally.created} new, ${tally.updated} updated, ${tally.unchanged} unchanged.`);
  return tally;
}

// ----------------------------------------------------------------------------------- push: characters
function ownerName(actor) {
  const assigned = game.users.find((u) => !u.isGM && u.character?.id === actor.id);
  if (assigned) return assigned.name;
  const OWNER = CONST.DOCUMENT_OWNERSHIP_LEVELS.OWNER;
  return game.users.find((u) => !u.isGM && (actor.ownership?.[u.id] ?? 0) >= OWNER)?.name ?? null;
}

function characterPayload(actor) {
  const data = actor.toObject();
  // Item descriptions are not used by the site and can be large; drop them.
  data.items = (data.items ?? []).map((i) => {
    const system = foundry.utils.deepClone(i.system ?? {});
    if (system.description) system.description = { value: "" };
    return { _id: i._id, name: i.name, type: i.type, system, effects: i.effects ?? [] };
  });
  return { _id: data._id, name: data.name, type: data.type, system: data.system, items: data.items };
}

async function pushCharacters(actors = null) {
  const list = (actors ?? game.actors.filter((a) => a.type === "character" && a.hasPlayerOwner))
    .map((a) => ({ actor: a, username: ownerName(a) }))
    .filter((x) => x.username);
  if (!list.length) throw new Error("No player-owned characters to push.");
  const tally = { created: 0, updated: 0, skipped: 0 };
  const skipped = [];
  for (let i = 0; i < list.length; i += 5) {
    const chunk = list.slice(i, i + 5).map(({ actor, username }) => ({ username, actor: characterPayload(actor) }));
    const res = await api("/api/foundry/characters", { method: "POST", body: { characters: chunk } });
    for (const r of res.results) {
      tally[r.state]++;
      if (r.state === "skipped") skipped.push(`${r.name} (${r.username}): ${r.reason}`);
    }
  }
  if (skipped.length) console.warn(MOD, "skipped characters", skipped);
  if (!actors || skipped.length) ui.notifications.info(`Characters pushed: ${tally.updated} updated, ${tally.created} new, ${tally.skipped} skipped${skipped.length ? " (see the console)" : ""}.`);
  return tally;
}

// Automatic character push: only the active GM, debounced per actor.
const pending = new Map();
function queueCharacter(actor) {
  if (!actor || actor.type !== "character" || !actor.hasPlayerOwner) return;
  if (!get("autoPushCharacters") || !get("token") || game.user !== game.users.activeGM) return;
  clearTimeout(pending.get(actor.id));
  pending.set(actor.id, setTimeout(() => {
    pending.delete(actor.id);
    pushCharacters([actor]).catch((err) => console.warn(MOD, "auto push failed", err));
  }, 15000));
}
Hooks.on("updateActor", (actor) => queueCharacter(actor));
for (const hook of ["createItem", "updateItem", "deleteItem"]) Hooks.on(hook, (item) => queueCharacter(item.parent));


// ----------------------------------------------------------------------------------- import: roll tables
/** "3", "2 to 4", "01 to 25", "00" (as 100), "1-3": the range a table row covers. */
function parseRange(text) {
  const t = String(text ?? "").replace(/\s+/g, " ").trim().toLowerCase();
  const nums = (t.match(/\d+/g) ?? []).map((n) => (n === "00" ? 100 : Number(n)));
  if (!nums.length || !/^\d/.test(t)) return null;
  const lo = nums[0];
  const hi = /(to|-|–)/.test(t) && nums.length > 1 ? nums[1] : lo;
  return [Math.min(lo, hi), Math.max(lo, hi)];
}

/** Codex "table" entries become Foundry roll tables in "Asetheria Codex Tables", matched by slug. */
async function importRollTables() {
  if (!game.user.isGM) throw new Error("Only the Gamemaster can import tables.");
  const entries = [];
  let offset = 0;
  while (offset !== null) {
    const page = await api(`/api/foundry/entries?${new URLSearchParams({ scope: "dm", kinds: "table", offset: String(offset), limit: "200" })}`);
    entries.push(...page.entries);
    offset = page.nextOffset;
  }
  let folder = game.folders.find((f) => f.type === "RollTable" && f.name === "Asetheria Codex Tables" && !f.folder);
  if (!folder) folder = await Folder.create({ type: "RollTable", name: "Asetheria Codex Tables" });
  let made = 0, updated = 0, skipped = 0;
  for (const e of entries) {
    const dom = new DOMParser().parseFromString(`<div>${e.html}</div>`, "text/html");
    const table = dom.querySelector("table");
    if (!table) { skipped++; continue; }
    const rows = [...table.querySelectorAll("tr")].filter((tr) => tr.querySelector("td"));
    const results = [];
    for (const tr of rows) {
      const cells = [...tr.children].map((c) => c.textContent.replace(/\s+/g, " ").trim());
      const range = parseRange(cells[0]);
      if (!range) continue;
      const text = cells.slice(1).filter(Boolean).join(" · ");
      if (!text) continue;
      results.push({ type: "text", name: text.slice(0, 120), description: text, text, range, weight: range[1] - range[0] + 1 });
    }
    if (!results.length) { skipped++; continue; }
    const max = Math.max(...results.map((r) => r.range[1]));
    const dice = String(e.fields?.dice ?? "").trim();
    const formula = /^\d*d\d+$/i.test(dice) ? (dice.toLowerCase().startsWith("d") ? `1${dice}` : dice) : `1d${max}`;
    const data = { name: e.name, formula, folder: folder.id, description: e.summary ?? "", replacement: true, displayRoll: true, flags: { [MOD]: { slug: e.slug } },
      ownership: { default: e.visibility === "secret" ? CONST.DOCUMENT_OWNERSHIP_LEVELS.NONE : CONST.DOCUMENT_OWNERSHIP_LEVELS.OBSERVER } };
    const have = game.tables.find((t) => t.getFlag(MOD, "slug") === e.slug);
    if (have) {
      await have.update({ name: data.name, formula, description: data.description, ownership: data.ownership });
      await have.deleteEmbeddedDocuments("TableResult", have.results.map((r) => r.id));
      await have.createEmbeddedDocuments("TableResult", results);
      updated++;
    } else {
      await RollTable.create({ ...data, results });
      made++;
    }
  }
  ui.notifications.info(`Codex roll tables: ${made} new, ${updated} updated, ${skipped} without a dice table skipped.`);
  return { made, updated, skipped };
}
