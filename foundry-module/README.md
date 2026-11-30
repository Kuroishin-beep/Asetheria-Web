# Asetheria Codex Sync (Foundry VTT module)

Connects a Foundry VTT world (v13/v14) to the codex website.

| Direction | What happens |
| --- | --- |
| Codex → Foundry | Entries become journals under **Asetheria Codex/<section>**. Links between pages become `@UUID` links; secret blocks become Foundry's revealable secrets; DM notes go on a GM-only page. "Pull changes" fetches only what changed since the last pull. |
| Foundry → Codex | Journals in the **Session Logs** folder become `session` entries (matched by Foundry id; edits update them, with a revision). |
| Foundry → Codex | Player characters update their owners' imported sheets on the site (never creates accounts). Optional: push automatically when a character changes. |

## Install

1. Copy `asetheria-codex-sync/` into `<FoundryData>/modules/` and enable it in the world.
2. On the site (Netlify → Environment variables) set
   - `FOUNDRY_SYNC_TOKEN` — 32+ random characters: `node -e "console.log(require('crypto').randomBytes(32).toString('base64url'))"`
   - `FOUNDRY_ORIGINS` — the address you open Foundry at, e.g. `http://localhost:30000` (comma-separate several).
   Then redeploy.
3. In Foundry, as the GM: Journal sidebar → **Asetheria Codex** (or Game Settings → Asetheria Codex Sync), paste the site address and token, **Test connection**, then **Pull changes**.

The token is a client setting: it stays in the GM's browser and is never sent to players. It grants DM-level read of the codex plus the two pushes, so treat it like a password; change it on the site to revoke every copy.

Archived or deleted codex entries are not removed from Foundry; delete those journals by hand.

# Asetheria Tools (Foundry VTT module)

Table automation for the campaign. Needs **Item Piles** for shops and **Asetheria Codex Sync** (with its token) for the calendar, travel and roll tables. Data lives in `<FoundryData>/asetheria-shared/tools/` (built by `scripts/foundry-tools/build_tools_data.py`).

Open it from the **Asetheria Tools** button in the Journal or Actors sidebar (players get **Heist & Calendar**, read only).

| Tool | What it does |
| --- | --- |
| Open a shop | Builds an Item Piles merchant from a catalogue: profession, tier (Journeyman by locale, Master by empire with its locked gear, Grandmaster by house with its exclusives), mood (cheap / normal / expensive). Potion shops stock potions by tier; arcane shops stock real spell scrolls. Buys at half price up to the catalogue's daily cap, then stops buying until the day changes. |
| Make shop items work | Adds effects, activities and uses to 37 shop items (heals, buffs, reactions, situational damage, toggleable bonuses) on world items and copies characters own. Run it before opening shops. |
| Heist & Factions | Shared clocks and standings. The Aletheion Heist preset adds the Lantern Clock (Heat 0 to 6 with the book's rules: Dexios's free +1, the floor of 3 once the hoplites move, a Complications roll on every rise) and Prep. "Introduced" on a house unlocks its Grandmaster shop. Script hook for Monk's Active Tiles: `AsetheriaTools.clock("heat", 1)`. |
| Session log | Start a session, then draft a log from chat, rolls, combats, trades and Heat into the Session Logs folder; push it with the codex sync. |
| Import the bestiary | 2,345 creatures from the Bestiary of Asetheria as NPC actors (attacks and saves automated) in a GM-only world compendium, foldered by type. |
| Import codex roll tables | The codex's 81 tables as Foundry roll tables (Asetheria Codex Tables folder). |
| Calendar and travel | The world date from the codex website, the next 30 days of events, +day / +week, and travel on the named roads and sea lanes: shortest route by days (foot or mounted, ships optional), encounter rolls on each road's codex table, and the date moved on the site. |
