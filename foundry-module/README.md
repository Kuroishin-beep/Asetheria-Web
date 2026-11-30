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
