/**
 * Time helpers. Every time in the app is America/New_York wall time, whatever the device's time zone.
 *
 * Wall-clock values are kept as strings: dates 'YYYY-MM-DD', times 'HH:MM', and local date-times
 * 'YYYY-MM-DDTHH:MM' (the contract's `startAt`). Strings in that shape sort chronologically, so most rules
 * are plain string comparisons and never touch the device clock or zone.
 */

export const TZ = 'America/New_York';
/** Events before this local time on the next calendar date still belong to tonight (the pipeline's 6 am rule). */
export const NIGHT_ENDS = '06:00';

/** The fields of an event the time rules need (a subset of the contract's event). */
export interface Timed {
  date: string; // listing date 'YYYY-MM-DD'
  startAt: string | null; // 'YYYY-MM-DDTHH:MM' local, or null when no start/doors time is listed
}

// ---------------------------------------------------------------------------------------------------------------
// "Now", with the test-only ?now= override

let override: Date | null | undefined; // undefined = not read yet

/** Parse a `?now=2026-12-12T19:00` value (New York wall time). Returns null when absent or malformed. */
export function parseNowOverride(search: string): Date | null {
  const raw = new URLSearchParams(search).get('now');
  if (!raw) return null;
  const m = /^(\d{4}-\d{2}-\d{2})(?:[T ](\d{2}:\d{2})(?::\d{2})?)?$/.exec(raw.trim());
  if (!m) return null;
  return nyWallToInstant(m[1], m[2] ?? '12:00');
}

/** Force "now" (tests) or clear it (null). */
export function setNowOverride(d: Date | null): void {
  override = d;
}

/** The current instant. Honours `?now=` in the page URL (fixed; the clock does not advance). */
export function now(): Date {
  if (override === undefined) {
    override = typeof location !== 'undefined' ? parseNowOverride(location.search) : null;
  }
  return override ? new Date(override.getTime()) : new Date();
}

// ---------------------------------------------------------------------------------------------------------------
// New York wall time <-> instants

const partsFmt = new Intl.DateTimeFormat('en-US', {
  timeZone: TZ,
  hourCycle: 'h23',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
});

export interface NyParts {
  date: string; // 'YYYY-MM-DD'
  time: string; // 'HH:MM'
  wall: string; // 'YYYY-MM-DDTHH:MM'
}

/** The New York calendar date and wall time of an instant. */
export function nyParts(d: Date): NyParts {
  const p: Record<string, string> = {};
  for (const { type, value } of partsFmt.formatToParts(d)) p[type] = value;
  const hour = p.hour === '24' ? '00' : p.hour;
  const date = `${p.year}-${p.month}-${p.day}`;
  const time = `${hour}:${p.minute}`;
  return { date, time, wall: `${date}T${time}` };
}

/** Minutes New York is ahead of UTC at an instant (e.g. -300 in winter, -240 in summer). */
function nyOffsetMinutes(ms: number): number {
  const p: Record<string, string> = {};
  for (const { type, value } of partsFmt.formatToParts(new Date(ms))) p[type] = value;
  const asUtc = Date.UTC(+p.year, +p.month - 1, +p.day, +(p.hour === '24' ? '0' : p.hour), +p.minute, +p.second);
  return Math.round((asUtc - Math.floor(ms / 1000) * 1000) / 60000);
}

/** The instant of a New York wall time. Non-existent spring-forward times resolve one hour later. */
export function nyWallToInstant(date: string, time = '00:00'): Date {
  const [y, mo, d] = date.split('-').map(Number);
  const [h, mi] = time.split(':').map(Number);
  const guess = Date.UTC(y, mo - 1, d, h, mi);
  let ms = guess - nyOffsetMinutes(guess) * 60000;
  const second = guess - nyOffsetMinutes(ms) * 60000;
  if (second !== ms) ms = second;
  return new Date(ms);
}

// ---------------------------------------------------------------------------------------------------------------
// Calendar arithmetic on 'YYYY-MM-DD' strings (zone-free)

export function addDays(date: string, n: number): string {
  const [y, m, d] = date.split('-').map(Number);
  const t = new Date(Date.UTC(y, m - 1, d + n));
  return t.toISOString().slice(0, 10);
}

/** 0 = Sunday … 6 = Saturday, for a calendar date. */
export function weekday(date: string): number {
  const [y, m, d] = date.split('-').map(Number);
  return new Date(Date.UTC(y, m - 1, d)).getUTCDay();
}

// ---------------------------------------------------------------------------------------------------------------
// The spec's rules

/** Today's New York calendar date. */
export function todayDate(at: Date = now()): string {
  return nyParts(at).date;
}

/**
 * Today: events on the current calendar date that have not started yet, plus events that start before 06:00 on the
 * next calendar date. Events with no start time count as today for their whole listing date.
 * An event starting this very minute has started (consistent with `hasStarted`), so it drops off.
 */
export function isToday(e: Timed, at: Date = now()): boolean {
  const { date: today, wall } = nyParts(at);
  if (!e.startAt) return e.date === today;
  if (e.startAt <= wall) return false;
  const day = e.startAt.slice(0, 10);
  if (day === today) return true;
  return day === addDays(today, 1) && e.startAt.slice(11, 16) < NIGHT_ENDS;
}

/** Future events: today (as defined) and every later date. */
export function isFuture(e: Timed, at: Date = now()): boolean {
  const { date: today, wall } = nyParts(at);
  if (!e.startAt) return e.date >= today;
  return e.startAt > wall;
}

/** Has the event started (untimed events: once their listing date has begun)? */
export function hasStarted(e: Timed, at: Date = now()): boolean {
  const { date: today, wall } = nyParts(at);
  if (!e.startAt) return e.date <= today;
  return e.startAt <= wall;
}

/**
 * The night an event belongs to: its start date, or the previous date when it starts before 06:00 after midnight
 * of its listing date. Untimed events belong to their listing date.
 */
export function nightOf(e: Timed): string {
  if (!e.startAt) return e.date;
  const day = e.startAt.slice(0, 10);
  if (day > e.date && e.startAt.slice(11, 16) < NIGHT_ENDS) return addDays(day, -1);
  return day;
}

/** True once the event's night is over (06:00 on the day after its night) — when "Did you go?" may ask. */
export function isNightOver(e: Timed, at: Date = now()): boolean {
  return nyParts(at).wall >= `${addDays(nightOf(e), 1)}T${NIGHT_ENDS}`;
}

/**
 * Sort key: the start for timed events; for untimed events the very end of their night (after every timed event
 * of that night, including after-midnight ones, and before anything at 06:00 the next day).
 */
export function startSortKey(e: Timed): string {
  return e.startAt ?? `${addDays(e.date, 1)}T05:99`;
}

/** Sort order: soonest first; untimed events after the timed events of their night. */
export function compareByStart(a: Timed, b: Timed): number {
  const ka = startSortKey(a);
  const kb = startSortKey(b);
  return ka < kb ? -1 : ka > kb ? 1 : 0;
}

// ---------------------------------------------------------------------------------------------------------------
// Formatting

const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

/** '20:00' → '8:00 PM'; '00:30' → '12:30 AM'. */
export function formatTime(hhmm: string): string {
  const [h, m] = hhmm.split(':').map(Number);
  const suffix = h < 12 ? 'AM' : 'PM';
  const h12 = h % 12 === 0 ? 12 : h % 12;
  return `${h12}:${String(m).padStart(2, '0')} ${suffix}`;
}

/** '2026-12-12' → 'Sat Dec 12'. */
export function formatDate(date: string): string {
  const [, m, d] = date.split('-').map(Number);
  return `${DAYS[weekday(date)]} ${MONTHS[m - 1]} ${d}`;
}

/** An event's start for display: 'Sat Dec 12 · 8:00 PM', or '… · time not listed'. */
export function formatStart(e: Timed): string {
  if (!e.startAt) return `${formatDate(e.date)} · time not listed`;
  return `${formatDate(e.startAt.slice(0, 10))} · ${formatTime(e.startAt.slice(11, 16))}`;
}
