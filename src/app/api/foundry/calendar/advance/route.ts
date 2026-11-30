import { revalidatePath } from "next/cache";
import { advanceBody, advanceCalendar, readJsonBody, syncGuard, syncJson, syncPreflight } from "@/lib/foundry-sync";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

/** Moves the world date by a number of days (travel or downtime in Foundry). */
export async function POST(request: Request) {
  const denied = syncGuard(request);
  if (denied) return denied;
  const parsed = advanceBody.safeParse(await readJsonBody(request));
  if (!parsed.success) return syncJson(request, { error: "Send a whole number of days to move." }, 400);
  try {
    const result = await advanceCalendar(parsed.data.days);
    if (!result.ok) return syncJson(request, { error: result.error }, 400);
    revalidatePath("/calendar");
    return syncJson(request, { calendar: result.calendar });
  } catch (err) {
    console.error("foundry calendar advance failed", err);
    return syncJson(request, { error: "Could not move the date. Try again." }, 500);
  }
}

export function OPTIONS(request: Request) {
  return syncPreflight(request);
}
