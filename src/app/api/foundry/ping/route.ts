import { countsByKind, syncGuard, syncJson, syncPreflight, SYNC_VERSION } from "@/lib/foundry-sync";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

/** Foundry's "test connection": proves the token and returns what a sync would bring across. */
export async function GET(request: Request) {
  const denied = syncGuard(request);
  if (denied) return denied;
  try {
    const [player, dm] = await Promise.all([countsByKind("player"), countsByKind("dm")]);
    return syncJson(request, { ok: true, version: SYNC_VERSION, counts: { player, dm } });
  } catch (err) {
    console.error("foundry ping failed", err);
    return syncJson(request, { error: "The codex could not be read just now." }, 500);
  }
}

export function OPTIONS(request: Request) {
  return syncPreflight(request);
}
