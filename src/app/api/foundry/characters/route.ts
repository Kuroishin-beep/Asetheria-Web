import { charactersBody, readJsonBody, syncGuard, syncJson, syncPreflight, upsertCharacters } from "@/lib/foundry-sync";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

/** Player characters from Foundry update their owners' imported sheets (never creates accounts). */
export async function POST(request: Request) {
  const denied = syncGuard(request);
  if (denied) return denied;
  const parsed = charactersBody.safeParse(await readJsonBody(request));
  if (!parsed.success) return syncJson(request, { error: parsed.error.issues[0]?.message ?? "Invalid character list." }, 400);
  try {
    return syncJson(request, await upsertCharacters(parsed.data));
  } catch (err) {
    console.error("foundry character push failed", err);
    return syncJson(request, { error: "The characters could not be saved." }, 500);
  }
}

export function OPTIONS(request: Request) {
  return syncPreflight(request);
}
