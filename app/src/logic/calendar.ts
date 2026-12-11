/**
 * "Add to calendar" (pure). Builds one calendar entry for a starred show and writes it out three ways:
 *   - an .ics file (iPhone/iPad: Safari opens it in the Calendar "Add" sheet; also Apple Calendar, Outlook desktop,
 *     Samsung and other Android calendars),
 *   - a Google Calendar "create event" link (Android's default; any browser),
 *   - an Outlook.com link.
 *
 * Title: '<event name> @ <venue>'; with no event name '<venue>: <performer, performer, …>'.
 * Time: the listed start (first set) in New York time; the end is not listed anywhere, so it is set
 * DEFAULT_LENGTH_MIN after the start. Shows with no listed time become all-day entries on the listing date.
 * Description repeats everything, with the ticket / event page link and the venue's website.
 */
import { addDays, nyWallToInstant } from './time';
import type { AppEvent, Venue } from '../data/load';

export const DEFAULT_LENGTH_MIN = 120;

export interface CalendarInput {
  eventName: string | null;
  venueName: string;
  venueAddress: string | null;
  venueWebsite: string | null;
  performers: string[];
  date: string; // listing date (the night)
  startAt: string | null; // 'YYYY-MM-DDTHH:MM' New York wall time
  dayText: string; // 'Sat Dec 12'
  timeText: string; // '8:00 PM' | '7:00, 8:45 & 10:15 PM' | 'time not listed'
  price: string | null; // '$15' | 'Free' | 'price not listed' | ''
  link: { href: string; label: string } | null;
  soldOut: boolean;
}

export interface CalendarEntry {
  title: string;
  location: string;
  description: string;
  url: string | null;
  /** Timed: UTC instants. All-day: start date and the (exclusive) day after. */
  timed: { start: Date; end: Date } | null;
  allDay: { start: string; endExclusive: string } | null;
}

export function calendarTitle(c: Pick<CalendarInput, 'eventName' | 'venueName' | 'performers'>): string {
  const name = c.eventName?.trim();
  if (name) return `${name} @ ${c.venueName}`;
  const acts = c.performers.map((p) => p.trim()).filter(Boolean);
  return acts.length ? `${c.venueName}: ${acts.join(', ')}` : c.venueName;
}

export function buildEntry(c: CalendarInput): CalendarEntry {
  const title = calendarTitle(c);
  const location = [c.venueName, c.venueAddress].filter(Boolean).join(', ');
  const lines: string[] = [];
  if (c.eventName?.trim()) lines.push(`Event: ${c.eventName.trim()}`);
  lines.push(`Venue: ${location}`);
  if (c.performers.length) lines.push(`${c.performers.length === 1 ? 'Performer' : 'Performers'}: ${c.performers.join(', ')}`);
  lines.push(`Date: ${c.dayText}`);
  lines.push(`Time: ${c.timeText}`);
  if (c.price) lines.push(`Price: ${c.price}${c.soldOut ? ' (sold out)' : ''}`);
  else if (c.soldOut) lines.push('Sold out');
  if (c.link) lines.push(`${c.link.label === 'tickets' ? 'Tickets' : 'Event page'}: ${c.link.href}`);
  if (c.venueWebsite) lines.push(`Venue website: ${c.venueWebsite}`);
  if (c.startAt) lines.push('', 'The end time is an estimate; only the start is listed.');

  let timed: CalendarEntry['timed'] = null;
  let allDay: CalendarEntry['allDay'] = null;
  if (c.startAt) {
    const start = nyWallToInstant(c.startAt.slice(0, 10), c.startAt.slice(11, 16));
    timed = { start, end: new Date(start.getTime() + DEFAULT_LENGTH_MIN * 60000) };
  } else {
    allDay = { start: c.date, endExclusive: addDays(c.date, 1) };
  }
  return { title, location, description: lines.join('\n'), url: c.link?.href ?? c.venueWebsite ?? null, timed, allDay };
}

/** Calendar input for a dataset event (used by the app and by the build, which writes one .ics per event). */
export function inputFromAppEvent(e: AppEvent, venue: Venue | undefined): CalendarInput {
  return {
    eventName: e.show.name,
    venueName: venue?.name ?? 'Venue',
    venueAddress: venue?.address ?? null,
    venueWebsite: venue?.website ?? null,
    performers: e.performers,
    date: e.date,
    startAt: e.startAt,
    dayText: e.show.day,
    timeText: e.show.time,
    price: e.show.price || null,
    link: e.show.link,
    soldOut: e.soldOut,
  };
}

/** Path (under the app's base URL) of the build's .ics for an event: served as text/calendar, which iPhone
 * Safari opens straight in the Calendar "Add Event" sheet. */
export const icsPath = (eventId: string) => `data/ics/${eventId}.ics`;

// ---------------------------------------------------------------------------------------------------------------
// Formats

const pad = (n: number) => String(n).padStart(2, '0');
/** 20261212T230000Z */
function utcStamp(d: Date): string {
  return `${d.getUTCFullYear()}${pad(d.getUTCMonth() + 1)}${pad(d.getUTCDate())}T${pad(d.getUTCHours())}${pad(d.getUTCMinutes())}${pad(d.getUTCSeconds())}Z`;
}
const compactDate = (date: string) => date.replace(/-/g, '');

/** RFC 5545 text escaping. */
function icsText(s: string): string {
  return s.replace(/\\/g, '\\\\').replace(/;/g, '\\;').replace(/,/g, '\\,').replace(/\r?\n/g, '\\n');
}

/** Fold content lines to 75 octets (RFC 5545 §3.1), never splitting a UTF-8 character. */
function fold(line: string): string {
  const enc = new TextEncoder();
  if (enc.encode(line).length <= 75) return line;
  const out: string[] = [];
  let cur = '';
  let bytes = 0;
  for (const ch of line) {
    const b = enc.encode(ch).length;
    const limit = out.length ? 74 : 75; // continuation lines start with a space
    if (bytes + b > limit) {
      out.push(cur);
      cur = '';
      bytes = 0;
    }
    cur += ch;
    bytes += b;
  }
  out.push(cur);
  return out.join('\r\n ');
}

export function toICS(e: CalendarEntry, uid: string, stamp: Date = new Date()): string {
  const lines = [
    'BEGIN:VCALENDAR',
    'VERSION:2.0',
    'PRODID:-//Tuned In//NYC live music//EN',
    'CALSCALE:GREGORIAN',
    'METHOD:PUBLISH',
    'BEGIN:VEVENT',
    `UID:${uid}@tuned-in`,
    `DTSTAMP:${utcStamp(stamp)}`,
  ];
  if (e.timed) {
    lines.push(`DTSTART:${utcStamp(e.timed.start)}`, `DTEND:${utcStamp(e.timed.end)}`);
  } else if (e.allDay) {
    lines.push(`DTSTART;VALUE=DATE:${compactDate(e.allDay.start)}`, `DTEND;VALUE=DATE:${compactDate(e.allDay.endExclusive)}`);
  }
  lines.push(`SUMMARY:${icsText(e.title)}`);
  if (e.location) lines.push(`LOCATION:${icsText(e.location)}`);
  lines.push(`DESCRIPTION:${icsText(e.description)}`);
  if (e.url) lines.push(`URL:${e.url}`);
  lines.push('END:VEVENT', 'END:VCALENDAR');
  return lines.map(fold).join('\r\n') + '\r\n';
}

/** Google Calendar "create event" page, prefilled. */
export function googleUrl(e: CalendarEntry): string {
  const dates = e.timed
    ? `${utcStamp(e.timed.start)}/${utcStamp(e.timed.end)}`
    : `${compactDate(e.allDay!.start)}/${compactDate(e.allDay!.endExclusive)}`;
  const q = new URLSearchParams({ action: 'TEMPLATE', text: e.title, dates, details: e.description, location: e.location, ctz: 'America/New_York' });
  return `https://calendar.google.com/calendar/render?${q.toString()}`;
}

/** Outlook.com (personal) compose page, prefilled. Work accounts use the same path on outlook.office.com. */
export function outlookUrl(e: CalendarEntry, host = 'outlook.live.com'): string {
  const q = new URLSearchParams({ path: '/calendar/action/compose', rru: 'addevent', subject: e.title, body: e.description, location: e.location });
  if (e.timed) {
    q.set('startdt', e.timed.start.toISOString());
    q.set('enddt', e.timed.end.toISOString());
  } else {
    q.set('startdt', e.allDay!.start);
    q.set('enddt', e.allDay!.endExclusive);
    q.set('allday', 'true');
  }
  return `https://${host}/calendar/0/deeplink/compose?${q.toString()}`;
}

/** File name for the .ics, e.g. 'Dec 12 Village Vanguard.ics' (letters, digits, spaces, . _ - only). */
export function icsFileName(c: Pick<CalendarInput, 'venueName' | 'dayText'>): string {
  const clean = (s: string) => s.normalize('NFKD').replace(/[^\p{L}\p{N} ._-]+/gu, '').replace(/\s+/g, ' ').trim();
  const stem = clean(`${c.dayText.replace(/^\w+ /, '')} ${c.venueName}`).slice(0, 60).replace(/[ .]+$/, '');
  return `${stem || 'show'}.ics`;
}

// ---------------------------------------------------------------------------------------------------------------
// Platform

export type CalendarPlatform = 'ios' | 'android' | 'desktop';

/** iPhone/iPad (incl. iPadOS that reports a Mac with touch), Android, or anything else. */
export function detectPlatform(ua: string, maxTouchPoints = 0): CalendarPlatform {
  if (/iPhone|iPad|iPod/i.test(ua) || (/Macintosh/i.test(ua) && maxTouchPoints > 1)) return 'ios';
  if (/Android/i.test(ua)) return 'android';
  return 'desktop';
}
