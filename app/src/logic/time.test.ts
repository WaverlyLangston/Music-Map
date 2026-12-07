import { afterEach, describe, expect, it } from 'vitest';
import {
  addDays,
  compareByStart,
  formatDate,
  formatStart,
  formatTime,
  hasStarted,
  isFuture,
  isNightOver,
  isToday,
  nightOf,
  now,
  nyParts,
  nyWallToInstant,
  parseNowOverride,
  setNowOverride,
  todayDate,
  type Timed,
} from './time';

const at = (wall: string) => nyWallToInstant(wall.slice(0, 10), wall.slice(11, 16));
const ev = (date: string, startAt: string | null): Timed => ({ date, startAt });

afterEach(() => setNowOverride(null));

describe('New York wall time', () => {
  it('converts winter wall time to UTC (EST, -5)', () => {
    expect(nyWallToInstant('2026-12-12', '19:00').toISOString()).toBe('2026-12-13T00:00:00.000Z');
  });
  it('converts summer wall time to UTC (EDT, -4)', () => {
    expect(nyWallToInstant('2026-07-04', '21:30').toISOString()).toBe('2026-07-05T01:30:00.000Z');
  });
  it('round-trips through nyParts', () => {
    for (const w of ['2026-12-12T19:00', '2026-12-13T00:30', '2026-03-08T01:59', '2026-11-01T03:00']) {
      expect(nyParts(at(w)).wall).toBe(w);
    }
  });
  it('reads the New York date of an instant regardless of the device zone', () => {
    // 03:30 UTC on Dec 13 is still the evening of Dec 12 in New York.
    expect(nyParts(new Date('2026-12-13T03:30:00Z'))).toEqual({
      date: '2026-12-12',
      time: '22:30',
      wall: '2026-12-12T22:30',
    });
  });
});

describe('now() and the ?now= override', () => {
  it('parses ?now= as New York wall time', () => {
    expect(parseNowOverride('?now=2026-12-12T19:00')?.toISOString()).toBe('2026-12-13T00:00:00.000Z');
    expect(parseNowOverride('?p=search&now=2026-12-12T19:00')?.toISOString()).toBe('2026-12-13T00:00:00.000Z');
  });
  it('ignores missing or malformed values', () => {
    expect(parseNowOverride('')).toBeNull();
    expect(parseNowOverride('?now=tonight')).toBeNull();
  });
  it('defaults a date-only override to noon', () => {
    expect(nyParts(parseNowOverride('?now=2026-12-12')!).wall).toBe('2026-12-12T12:00');
  });
  it('returns the override when set', () => {
    setNowOverride(at('2026-12-12T19:00'));
    expect(nyParts(now()).wall).toBe('2026-12-12T19:00');
    expect(todayDate()).toBe('2026-12-12');
  });
});

describe('today rule', () => {
  const t = at('2026-12-12T19:00');
  it('keeps events later today', () => {
    expect(isToday(ev('2026-12-12', '2026-12-12T20:00'), t)).toBe(true);
  });
  it('drops an event starting this minute (it has started, as hasStarted says) and earlier ones', () => {
    expect(isToday(ev('2026-12-12', '2026-12-12T19:01'), t)).toBe(true);
    expect(isToday(ev('2026-12-12', '2026-12-12T19:00'), t)).toBe(false);
    expect(hasStarted(ev('2026-12-12', '2026-12-12T19:00'), t)).toBe(true);
    expect(isToday(ev('2026-12-12', '2026-12-12T18:59'), t)).toBe(false);
  });
  it('keeps events before 06:00 on the next calendar date', () => {
    expect(isToday(ev('2026-12-12', '2026-12-13T00:30'), t)).toBe(true);
    expect(isToday(ev('2026-12-13', '2026-12-13T05:59'), t)).toBe(true);
  });
  it('drops events from 06:00 on the next date', () => {
    expect(isToday(ev('2026-12-13', '2026-12-13T06:00'), t)).toBe(false);
    expect(isToday(ev('2026-12-13', '2026-12-13T20:00'), t)).toBe(false);
  });
  it('counts untimed events as today for their whole listing date', () => {
    expect(isToday(ev('2026-12-12', null), t)).toBe(true);
    expect(isToday(ev('2026-12-12', null), at('2026-12-12T23:59'))).toBe(true);
    expect(isToday(ev('2026-12-13', null), t)).toBe(false);
    expect(isToday(ev('2026-12-11', null), t)).toBe(false);
  });
  it('after midnight, today is the new calendar date', () => {
    const late = at('2026-12-13T01:00');
    expect(isToday(ev('2026-12-12', '2026-12-13T00:30'), late)).toBe(false); // started
    expect(isToday(ev('2026-12-12', '2026-12-13T01:30'), late)).toBe(true);
    expect(isToday(ev('2026-12-13', '2026-12-13T20:00'), late)).toBe(true);
    expect(isToday(ev('2026-12-12', null), late)).toBe(false);
    expect(isToday(ev('2026-12-13', null), late)).toBe(true);
  });
  it('crosses month ends', () => {
    expect(isToday(ev('2026-12-31', '2027-01-01T01:00'), at('2026-12-31T22:00'))).toBe(true);
  });
});

describe('future rule and night', () => {
  const t = at('2026-12-12T19:00');
  it('future = today plus every later date', () => {
    expect(isFuture(ev('2026-12-12', '2026-12-12T20:00'), t)).toBe(true);
    expect(isFuture(ev('2026-12-20', '2026-12-20T20:00'), t)).toBe(true);
    expect(isFuture(ev('2026-12-20', null), t)).toBe(true);
    expect(isFuture(ev('2026-12-12', null), t)).toBe(true);
    expect(isFuture(ev('2026-12-12', '2026-12-12T18:00'), t)).toBe(false);
    expect(isFuture(ev('2026-12-11', null), t)).toBe(false);
  });
  it('hasStarted', () => {
    expect(hasStarted(ev('2026-12-12', '2026-12-12T18:00'), t)).toBe(true);
    expect(hasStarted(ev('2026-12-12', '2026-12-12T20:00'), t)).toBe(false);
    expect(hasStarted(ev('2026-12-12', null), t)).toBe(true);
  });
  it('nightOf maps after-midnight starts to the evening before', () => {
    expect(nightOf(ev('2026-12-12', '2026-12-13T00:30'))).toBe('2026-12-12');
    expect(nightOf(ev('2026-12-12', '2026-12-12T20:00'))).toBe('2026-12-12');
    expect(nightOf(ev('2026-12-12', null))).toBe('2026-12-12');
  });
  it('the night is over at 06:00 the next day', () => {
    const e = ev('2026-12-12', '2026-12-12T20:00');
    expect(isNightOver(e, at('2026-12-13T05:59'))).toBe(false);
    expect(isNightOver(e, at('2026-12-13T06:00'))).toBe(true);
  });
});

describe('sorting', () => {
  it('sorts by start with untimed events after the timed events of their night', () => {
    const list = [
      ev('2026-12-13', '2026-12-13T19:00'),
      ev('2026-12-12', null),
      ev('2026-12-12', '2026-12-13T00:30'),
      ev('2026-12-12', '2026-12-12T20:00'),
    ];
    expect(list.sort(compareByStart).map((e) => e.startAt ?? `${e.date} untimed`)).toEqual([
      '2026-12-12T20:00',
      '2026-12-13T00:30',
      '2026-12-12 untimed',
      '2026-12-13T19:00',
    ]);
  });
});

describe('formatting', () => {
  it('formats times', () => {
    expect(formatTime('20:00')).toBe('8:00 PM');
    expect(formatTime('00:30')).toBe('12:30 AM');
    expect(formatTime('12:05')).toBe('12:05 PM');
    expect(formatTime('09:15')).toBe('9:15 AM');
  });
  it('formats dates', () => {
    expect(formatDate('2026-12-12')).toBe('Sat Dec 12');
    expect(formatDate('2027-01-01')).toBe('Fri Jan 1');
  });
  it('formats starts', () => {
    expect(formatStart(ev('2026-12-12', '2026-12-12T20:00'))).toBe('Sat Dec 12 · 8:00 PM');
    expect(formatStart(ev('2026-12-12', null))).toBe('Sat Dec 12 · time not listed');
  });
  it('addDays', () => {
    expect(addDays('2026-12-31', 1)).toBe('2027-01-01');
    expect(addDays('2026-03-01', -1)).toBe('2026-02-28');
  });
});
