import { exportCalendar, syncGuard, syncJson, syncPreflight } from "@/lib/foundry-sync";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

/** The world calendar, today's date and the dated events, for Foundry's calendar and travel tools. ?scope=player|dm */
export async function GET(request: Request) {
  const denied = syncGuard(request);
  if (denied) return denied;
  const scope = new URL(request.url).searchParams.get("scope") === "dm" ? "dm" : "player";
  try {
    return syncJson(request, await exportCalendar(scope));
  } catch (err) {
    console.error("foundry calendar export failed", err);
    return syncJson(request, { error: "The calendar could not be read just now." }, 500);
  }
}

export function OPTIONS(request: Request) {
  return syncPreflight(request);
}
