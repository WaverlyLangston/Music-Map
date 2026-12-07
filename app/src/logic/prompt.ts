/**
 * "Did you go?" — which saved events to ask about when the app opens.
 *
 * An event is due when:
 * - it is starred and attended is still null, and its prompt_state is not 'asked';
 * - its night is over: 06:00 New York time on the calendar day after the event's night (time.ts `isNightOver`;
 *   the night is the listing date, or the previous date for a show starting between midnight and 06:00 after it —
 *   the same 6 am rule that defines "today");
 * - it has not been shown already during this app open (session `promptsShown`);
 * - if it was put off with "Ask me later", that happened on an earlier calendar day than today.
 *
 * Due events come oldest night first, so the popups run in the order the shows happened.
 */
import { compareByStart, isNightOver, nyParts } from './time';
import type { SaveRows, SaveRow } from '../state/saves';

export interface PromptContext {
  at: Date;
  /** Event ids already shown during this app open. */
  shown: readonly string[];
  /** Event id -> 'YYYY-MM-DD' on which "Ask me later" was chosen. */
  laterOn: Readonly<Record<string, string>>;
}

export function isPromptDue(row: SaveRow, ctx: PromptContext): boolean {
  if (!row.starred_at || row.attended !== null || row.prompt_state === 'asked') return false;
  if (ctx.shown.includes(row.event_id)) return false;
  const snap = { date: row.snapshot.date, startAt: row.snapshot.startAt };
  if (!isNightOver(snap, ctx.at)) return false;
  if (row.prompt_state === 'later') {
    const day = ctx.laterOn[row.event_id];
    if (day && day >= nyParts(ctx.at).date) return false;
  }
  return true;
}

export function duePrompts(rows: SaveRows, ctx: PromptContext): SaveRow[] {
  return Object.values(rows)
    .filter((r) => isPromptDue(r, ctx))
    .sort((a, b) => compareByStart(a.snapshot, b.snapshot));
}

/** "Did you go to [event] at [venue]?" — event = its name, else the first performers. */
export function promptEventLabel(row: SaveRow): string {
  const s = row.snapshot;
  if (s.event_name) return s.event_name;
  const p = s.performers;
  if (!p.length) return 'the show';
  if (p.length === 1) return p[0];
  if (p.length === 2) return `${p[0]} & ${p[1]}`;
  return `${p[0]} & ${p.length - 1} more`;
}

export function promptQuestion(row: SaveRow): string {
  return `Did you go to ${promptEventLabel(row)} at ${row.snapshot.venue}?`;
}
