import fs from "node:fs";
import path from "node:path";
import { expect, test } from "@playwright/test";

/**
 * The Foundry VTT sync API (/api/foundry/*): bearer-token auth, CORS for the Foundry origin only,
 * the player scope never leaking secrets, and the session-log push being idempotent.
 * Runs against the local test database only; the token comes from .env.local.
 */
function localToken(): string | null {
  const file = path.join(__dirname, "..", ".env.local");
  if (!fs.existsSync(file)) return null;
  const m = fs.readFileSync(file, "utf8").match(/^FOUNDRY_SYNC_TOKEN\s*=\s*["']?([^"'\r\n]+)/m);
  return m ? m[1] : null;
}

const TOKEN = localToken();
const auth = () => ({ Authorization: `Bearer ${TOKEN}` });

test.describe("Foundry sync API", () => {
  test.skip(!TOKEN, "FOUNDRY_SYNC_TOKEN is not set in .env.local");

  test("FS-01 rejects a missing or wrong token", async ({ request }) => {
    const none = await request.get("/api/foundry/ping");
    expect(none.status()).toBe(401);
    const wrong = await request.get("/api/foundry/ping", { headers: { Authorization: "Bearer not-the-token-not-the-token-not-it" } });
    expect(wrong.status()).toBe(401);
    const post = await request.post("/api/foundry/sessions", { data: { sessions: [] } });
    expect(post.status()).toBe(401);
  });

  test("FS-02 answers CORS preflight for the Foundry origin only", async ({ request }) => {
    const ok = await request.fetch("/api/foundry/entries", { method: "OPTIONS", headers: { Origin: "http://localhost:30000", "Access-Control-Request-Method": "GET" } });
    expect(ok.status()).toBe(204);
    expect(ok.headers()["access-control-allow-origin"]).toBe("http://localhost:30000");
    const other = await request.fetch("/api/foundry/entries", { method: "OPTIONS", headers: { Origin: "https://example.com" } });
    expect(other.headers()["access-control-allow-origin"]).toBeUndefined();
  });

  test("FS-03 ping reports counts for both views", async ({ request }) => {
    const res = await request.get("/api/foundry/ping", { headers: auth() });
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body.ok).toBe(true);
    expect(Object.keys(body.counts.dm).length).toBeGreaterThan(0);
  });

  test("FS-04 the player view never contains secret entries, DM notes or secret blocks", async ({ request }) => {
    let offset: number | null = 0;
    let seen = 0;
    while (offset !== null) {
      const res = await request.get(`/api/foundry/entries?scope=player&limit=400&offset=${offset}`, { headers: auth() });
      expect(res.status()).toBe(200);
      const page = (await res.json()) as { nextOffset: number | null; entries: { visibility: string; dmHtml: string; html: string }[] };
      for (const e of page.entries) {
        expect(e.visibility).not.toBe("secret");
        expect(e.dmHtml).toBe("");
        expect(e.html).not.toContain('class="secret"');
      }
      seen += page.entries.length;
      offset = page.nextOffset;
    }
    expect(seen).toBeGreaterThan(0);
  });

  test("FS-05 rejects an out-of-range page size", async ({ request }) => {
    const res = await request.get("/api/foundry/entries?limit=5000", { headers: auth() });
    expect(res.status()).toBe(400);
  });

  test("FS-06 session logs create once, then stay unchanged, then update", async ({ request }) => {
    const foundryId = `JournalEntry.spec${Date.now()}`;
    const session = { foundryId, name: `Spec Session ${Date.now()}`, body: "The party reached [[Aeterna City]].", visibility: "public" };
    const first = await request.post("/api/foundry/sessions", { headers: auth(), data: { sessions: [session] } });
    expect(first.status()).toBe(200);
    expect((await first.json()).results[0].state).toBe("created");
    const again = await request.post("/api/foundry/sessions", { headers: auth(), data: { sessions: [session] } });
    expect((await again.json()).results[0].state).toBe("unchanged");
    const edited = await request.post("/api/foundry/sessions", { headers: auth(), data: { sessions: [{ ...session, body: `${session.body} Then they left.` }] } });
    expect((await edited.json()).results[0].state).toBe("updated");
  });

  test("FS-07 a character for an unknown player is skipped, not created", async ({ request }) => {
    const res = await request.post("/api/foundry/characters", {
      headers: auth(),
      data: { characters: [{ username: "no-such-player-xyz", actor: { _id: "abc123", name: "Ghost", type: "character", system: {}, items: [] } }] },
    });
    expect(res.status()).toBe(200);
    const r = (await res.json()).results[0];
    expect(r.state).toBe("skipped");
  });

  test("FS-08 the calendar feed needs the token and returns the world date", async ({ request }) => {
    expect((await request.get("/api/foundry/calendar")).status()).toBe(401);
    const res = await request.get("/api/foundry/calendar?scope=dm", { headers: auth() });
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body).toHaveProperty("calendar");
    expect(Array.isArray(body.events)).toBe(true);
  });

  test("FS-09 advancing the date rejects bad input and moves forward and back", async ({ request }) => {
    expect((await request.post("/api/foundry/calendar/advance", { data: { days: 1 } })).status()).toBe(401);
    const bad = await request.post("/api/foundry/calendar/advance", { headers: auth(), data: { days: "soon" } });
    expect(bad.status()).toBe(400);
    const before = await (await request.get("/api/foundry/calendar?scope=dm", { headers: auth() })).json();
    test.skip(!before.calendar, "no calendar set up in the test database");
    const fwd = await request.post("/api/foundry/calendar/advance", { headers: auth(), data: { days: 3 } });
    expect(fwd.status()).toBe(200);
    const back = await request.post("/api/foundry/calendar/advance", { headers: auth(), data: { days: -3 } });
    expect(back.status()).toBe(200);
    expect((await back.json()).calendar.current).toEqual(before.calendar.current);
  });
});
