/**
 * Removes dashes used as punctuation from codex text: em dashes (—), en dashes (–) and
 * hyphens standing alone between spaces (" - "). Pure: no database, no I/O.
 *
 * Kept on purpose: hyphens inside words (Wind-Tower, forward-curved), Markdown list bullets and
 * horizontal rules, table separator rows, minus signs between numbers (1d4 - 1), and slugs.
 *
 * What a dash becomes:
 *  - in a name or a heading: a colon ("The Truth — Notable" -> "The Truth: Notable");
 *  - between two numbers (ranges): "to" ("01–25" -> "01 to 25", "1st–5th" -> "1st to 5th");
 *  - after a bold label at the start of a line: a colon ("**Telestes** — never raises" -> "**Telestes**: never raises");
 *  - next to other punctuation, or at the start or end of a line: nothing;
 *  - anywhere else in prose: a comma;
 *  - alone in a table cell or a field ("—" meaning nothing): "none";
 *  - a run of list items squashed onto one line ("include: - **A** - **B**"): a real list.
 */

const DASH = /[—–]/;
const ANY_DASH_TOKEN = /(\s*)(—|–|(?<=\s)-(?=\s))(\s*)/g;
const PUNCT_BEFORE = /[.,;:!?(\[{“‘/]$/;
const PUNCT_AFTER = /^[.,;:!?)\]}”’/]/;
/** A straight quote right after the dash that closes a quotation ("I never —"). */
const CLOSING_QUOTE_AFTER = /^["']\s*(?:$|[,.;:!?)\]])/;
/** Words that make the text after a dash a clause of its own (it takes a semicolon, not a comma). */
const CLAUSE = /\b(?:is|are|was|were|has|have|had|will|would|can|could|must|should|does|do|did|cannot|isn't|aren't|wasn't|won't|don't|doesn't|didn't|grew|went|came|took|made|said|left|fell|rose|knew|saw|gave|held|kept|built|broke|ran|won|lost|sold|bought|paid|found|brought|became|began|stands|holds|keeps|knows|wants|needs|says|owns|lives|runs)\b|\b(?:it|he|she|they|we|you|I|nobody|everyone|someone)\s+[a-z]+/i;

function sentenceAfter(s: string): string {
  const m = s.match(/^[\s\S]*?(?:[.!?](?=\s|$)|$)/);
  return m ? m[0] : s;
}

export function rangeToWords(s: string): string {
  // 01–25, 1st–5th, 3–4 days, 1,000–2,000 gp. Only en/em dashes: a hyphen between numbers may be maths.
  return s.replace(/(\d(?:st|nd|rd|th)?)(?:[–—]|\s–\s)(?=\d)/g, "$1 to ");
}

export function replaceDashes(s: string, style: "prose" | "name"): string {
  let out = "";
  let last = 0;
  ANY_DASH_TOKEN.lastIndex = 0;
  let m: RegExpExecArray | null;
  let openPair = false; // the previous dash opened an aside that this one closes
  while ((m = ANY_DASH_TOKEN.exec(s))) {
    const start = m.index;
    const end = start + m[0].length;
    const before = s.slice(0, start);
    const after = s.slice(end);
    const prev = before.trimEnd();
    const next = after.trimStart();
    out += s.slice(last, start);
    last = end;

    const isHyphen = m[2] === "-";
    if (isHyphen && /\d\)?$/.test(prev) && /^[(\d]/.test(next)) {
      out += m[0]; // arithmetic: 1d4 - 1, (2 + 3) - 1
      continue;
    }
    if (!prev.length || !next.length) continue; // leading or trailing dash: drop it
    if (CLOSING_QUOTE_AFTER.test(next)) {
      out = out.trimEnd();
      continue;
    }
    if (PUNCT_BEFORE.test(prev) || PUNCT_AFTER.test(next) || next.startsWith("(")) {
      out = out.trimEnd() + (PUNCT_AFTER.test(next) ? "" : " ");
      continue;
    }
    if (style === "name") {
      out = out.trimEnd() + ": ";
      continue;
    }
    // "**Label** — text" at the start of a line reads as a label.
    if (/^\s*(?:[-*+]\s+|\d+\.\s+)?(\*\*|__)[^*_]+\1\s*$/.test(before)) {
      out = out.trimEnd() + ": ";
      continue;
    }
    if (/^["“'‘]/.test(next)) {
      out = out.trimEnd() + ": "; // a dash that introduces a quotation
      continue;
    }
    if (openPair) {
      openPair = false;
      out = out.trimEnd() + ", ";
      continue;
    }
    const rest = sentenceAfter(after);
    if (/(?:—|–|\s-\s)/.test(rest.replace(/^\s+/, ""))) {
      openPair = true; // an aside between two dashes: commas on both sides
      out = out.trimEnd() + ", ";
      continue;
    }
    out = out.trimEnd() + (style === "prose" && CLAUSE.test(rest) && rest.trim().split(/\s+/).length >= 4 ? "; " : ", ");
  }
  out += s.slice(last);
  return out
    .replace(/,\s*,/g, ",")
    .replace(/,\s*([.;:!?)\]])/g, "$1")
    .replace(/:\s*,/g, ":")
    .replace(/ {2,}/g, (sp, i, str) => (i > 0 && str[i - 1] === "\n" ? sp : " "));
}

/** A name, heading or alias: the joining dash becomes a colon. */
export function fixName(s: string): string {
  if (!DASH.test(s) && !/\s-\s/.test(s)) return s;
  return replaceDashes(rangeToWords(s), "name").trim();
}

/** A field value or other short text. A value that is only a dash means "none". */
export function fixValue(s: string): string {
  if (/^\s*[—–-]\s*$/.test(s)) return "none";
  if (!DASH.test(s) && !/\s-\s/.test(s)) return s;
  return replaceDashes(rangeToWords(s), "prose").trim();
}

function fixTableRow(line: string): string {
  if (/^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$/.test(line)) return line; // separator row
  return line
    .split("|")
    .map((cell) => {
      const t = cell.trim();
      if (/^[—–-]$/.test(t)) return cell.replace(t, "none");
      if (!t) return cell;
      const lead = cell.match(/^\s*/)![0];
      const trail = cell.match(/\s*$/)![0];
      return lead + replaceDashes(rangeToWords(t), "prose") + trail;
    })
    .join("|");
}

/** "Stakes may include: - **Land** - **Favours**" -> a proper Markdown list. */
function expandSquashedList(body: string): string {
  const first = body.match(/([:.])\s+-\s+(?=\S)/);
  if (!first || first.index === undefined) return body;
  const head = body.slice(0, first.index + 1);
  const rest = body.slice(first.index + first[0].length);
  const items = rest.split(/\s+-\s+(?=\S)/);
  if (items.length < 2 && !/^\*\*/.test(items[0])) return body;
  return `${head}\n${items.map((i) => `- ${i.trim()}`).join("\n")}`;
}

function fixLine(line: string): string {
  if (!DASH.test(line) && !/\s-\s/.test(line)) return line;
  if (/^\s*\|/.test(line)) return fixTableRow(line);
  const heading = line.match(/^(#{1,6}\s+)(.*)$/);
  if (heading) return heading[1] + fixName(heading[2]);
  if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(line)) return line; // horizontal rule
  const bullet = line.match(/^(\s*(?:[-*+]|\d+\.)\s+)(.*)$/);
  const prefix = bullet ? bullet[1] : "";
  let rest = bullet ? bullet[2] : line;
  rest = rest.replace(/(\*\*Languages\*\*)\s+[—–-](?=\s*(?:·|$))/g, "$1 none");
  if (!bullet) {
    const expanded = expandSquashedList(rest);
    if (expanded !== rest) return expanded.split("\n").map((l, i) => (i === 0 ? fixLine(l) : `- ${replaceDashes(rangeToWords(l.slice(2)), "prose")}`)).join("\n");
  }
  return prefix + replaceDashes(rangeToWords(rest), "prose");
}

/** A Markdown body (entry text, DM notes, a secret block). Wiki-link targets follow the name rule. */
export function fixText(text: string): string {
  if (!text || (!DASH.test(text) && !/\s-\s/.test(text))) return text;
  const withLinks = text.replace(/\[\[([^\]]+)\]\]/g, (_, inner: string) => {
    const [target, ...label] = inner.split("|");
    return `[[${fixName(target)}${label.length ? `|${label.map((l) => replaceDashes(l, "prose").trim()).join("|")}` : ""}]]`;
  });
  return withLinks.split("\n").map(fixLine).join("\n");
}

export function fixFields(fields: Record<string, string>): Record<string, string> {
  const out: Record<string, string> = {};
  for (const [k, v] of Object.entries(fields ?? {})) {
    if (typeof v !== "string") { out[k] = v; continue; }
    if (k === "aliases") out[k] = v.split(",").map((a) => fixName(a.trim())).join(", ");
    else if (k === "statblock") out[k] = v; // parsed by the stat-block renderer; left exactly as written
    else out[k] = /\n/.test(v) ? fixText(v) : fixValue(v);
  }
  return out;
}

/** True when the text still holds a dash this module would change. */
export function hasDash(s: string): boolean {
  return DASH.test(s ?? "");
}
