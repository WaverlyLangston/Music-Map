import { describe, expect, it } from 'vitest';
import { buildEntry, calendarTitle, detectPlatform, googleUrl, icsFileName, outlookUrl, toICS, type CalendarInput } from './calendar';

const base: CalendarInput = {
  eventName: 'Holiday Swing',
  venueName: 'Village Vanguard',
  venueAddress: '178 7th Ave S, New York, NY 10014',
  venueWebsite: 'https://villagevanguard.com',
  performers: ['Bill Charlap Trio', 'Renee Rosnes'],
  date: '2026-12-12',
  startAt: '2026-12-12T20:00',
  dayText: 'Sat Dec 12',
  timeText: '8:00 & 10:00 PM',
  price: '$45',
  link: { href: 'https://tickets.example/123', label: 'tickets' },
  soldOut: false,
};

describe('calendar title', () => {
  it('uses "event @ venue" when there is an event name', () => {
    expect(calendarTitle(base)).toBe('Holiday Swing @ Village Vanguard');
  });
  it('uses "venue: performers" without one', () => {
    expect(calendarTitle({ ...base, eventName: null })).toBe('Village Vanguard: Bill Charlap Trio, Renee Rosnes');
    expect(calendarTitle({ ...base, eventName: '  ' })).toBe('Village Vanguard: Bill Charlap Trio, Renee Rosnes');
  });
  it('falls back to the venue alone', () => {
    expect(calendarTitle({ ...base, eventName: null, performers: [] })).toBe('Village Vanguard');
  });
});

describe('calendar entry', () => {
  it('converts the New York start to UTC (winter, EST) and adds two hours', () => {
    const e = buildEntry(base);
    expect(e.timed!.start.toISOString()).toBe('2026-12-13T01:00:00.000Z');
    expect(e.timed!.end.toISOString()).toBe('2026-12-13T03:00:00.000Z');
    expect(e.allDay).toBeNull();
  });
  it('handles summer time (EDT)', () => {
    const e = buildEntry({ ...base, date: '2027-07-04', startAt: '2027-07-04T19:30' });
    expect(e.timed!.start.toISOString()).toBe('2027-07-04T23:30:00.000Z');
  });
  it('makes untimed shows all-day on the listing date', () => {
    const e = buildEntry({ ...base, startAt: null, timeText: 'time not listed' });
    expect(e.timed).toBeNull();
    expect(e.allDay).toEqual({ start: '2026-12-12', endExclusive: '2026-12-13' });
  });
  it('repeats everything in the description, with links', () => {
    const d = buildEntry(base).description;
    for (const s of ['Holiday Swing', 'Village Vanguard, 178 7th Ave S', 'Bill Charlap Trio, Renee Rosnes', 'Sat Dec 12', '8:00 & 10:00 PM', '$45', 'Tickets: https://tickets.example/123', 'Venue website: https://villagevanguard.com']) {
      expect(d).toContain(s);
    }
  });
  it('labels an event page link and notes sold out', () => {
    const d = buildEntry({ ...base, link: { href: 'https://x.example/e', label: 'event page' }, soldOut: true }).description;
    expect(d).toContain('Event page: https://x.example/e');
    expect(d).toContain('(sold out)');
  });
});

describe('formats', () => {
  it('writes a valid .ics with escaped text and folded lines', () => {
    const ics = toICS(buildEntry({ ...base, eventName: 'A, B; and C' }), 'e_1', new Date('2026-12-11T05:00:00Z'));
    expect(ics).toContain('DTSTART:20261213T010000Z');
    expect(ics).toContain('DTEND:20261213T030000Z');
    expect(ics).toContain('SUMMARY:A\\, B\\; and C @ Village Vanguard');
    expect(ics).toContain('UID:e_1@tuned-in');
    expect(ics.endsWith('END:VCALENDAR\r\n')).toBe(true);
    for (const line of ics.split('\r\n')) expect(new TextEncoder().encode(line).length).toBeLessThanOrEqual(75);
  });
  it('writes all-day dates', () => {
    const ics = toICS(buildEntry({ ...base, startAt: null }), 'e_2');
    expect(ics).toContain('DTSTART;VALUE=DATE:20261212');
    expect(ics).toContain('DTEND;VALUE=DATE:20261213');
  });
  it('builds Google and Outlook links', () => {
    const g = new URL(googleUrl(buildEntry(base)));
    expect(g.searchParams.get('action')).toBe('TEMPLATE');
    expect(g.searchParams.get('text')).toBe('Holiday Swing @ Village Vanguard');
    expect(g.searchParams.get('dates')).toBe('20261213T010000Z/20261213T030000Z');
    const o = new URL(outlookUrl(buildEntry({ ...base, startAt: null })));
    expect(o.searchParams.get('allday')).toBe('true');
    expect(o.searchParams.get('startdt')).toBe('2026-12-12');
  });
  it('names the file safely', () => {
    expect(icsFileName({ venueName: "Joe's Pub & Co.", dayText: 'Sat Dec 12' })).toBe('Dec 12 Joes Pub Co.ics');
  });
});

describe('platform', () => {
  it('detects iPhone, iPad (desktop mode), Android and computers', () => {
    expect(detectPlatform('Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X)')).toBe('ios');
    expect(detectPlatform('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)', 5)).toBe('ios');
    expect(detectPlatform('Mozilla/5.0 (Linux; Android 15; Pixel 9)')).toBe('android');
    expect(detectPlatform('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)', 0)).toBe('desktop');
    expect(detectPlatform('Mozilla/5.0 (Windows NT 10.0; Win64; x64)')).toBe('desktop');
  });
});
