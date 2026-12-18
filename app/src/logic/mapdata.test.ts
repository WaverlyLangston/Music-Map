import { describe, expect, it } from 'vitest';
import { todayIndex, chosenNight, nightMoment, stepNight, cardActs, cardTime, venueMatches, exactVenue } from './mapdata';
import { nyWallToInstant } from './time';
import type { AppEvent, Venue } from '../data/load';
import type { EventShow } from '../data/load';
/** Test show block, built the way scripts/export_app_data.py does for these fields. */
const show = (startAt: string | null, performers: string[], name: string | null): EventShow => {
  const t = startAt ? `${Number(startAt.slice(11, 13)) % 12 || 12}:${startAt.slice(14, 16)} ${Number(startAt.slice(11, 13)) < 12 ? 'AM' : 'PM'}` : 'time not listed';
  return { name, performers: performers.join(', ') || null, card: performers.slice(0, 2).join(', ') || null, cardTime: t, day: '', time: t, when: t, price: 'price not listed', link: null, label: '', search: [name ?? '', ...performers].join(' ') };
};

const at = (wall: string) => nyWallToInstant(wall.slice(0, 10), wall.slice(11, 16));
const venue = (id: string, name: string, aliases: string[] = []): Venue => ({ id, name, address: '', borough: 'Manhattan', lat: 40.73, lon: -73.99, website: null, aliases });
const ev = (id: string, v: string, date: string, startAt: string | null, performers: string[] = ['A'], name: string | null = null): AppEvent => ({
  id, v, performers, pids: performers.map(() => null), date, startAt, soldOut: false, show: show(startAt, performers, name),
});

const V = [venue('v1', 'Webster Hall'), venue('v2', 'The Bowery Ballroom', ['Bowery Ballroom']), venue('v3', 'Blue Note')];
const byId = new Map(V.map((v) => [v.id, v]));

describe('todayIndex (the map\'s "today")', () => {
  const events = [
    ev('late', 'v1', '2026-12-12', '2026-12-12T22:00'),
    ev('early', 'v1', '2026-12-12', '2026-12-12T20:00'),
    ev('untimed', 'v1', '2026-12-12', null),
    ev('started', 'v2', '2026-12-12', '2026-12-12T18:30'),
    ev('now', 'v2', '2026-12-12', '2026-12-12T19:00'),
    ev('afterMidnight', 'v3', '2026-12-12', '2026-12-13T01:00'),
    ev('tomorrow', 'v3', '2026-12-13', '2026-12-13T20:00'),
    ev('noVenue', 'vX', '2026-12-12', '2026-12-12T21:00'),
  ];
  const idx = todayIndex(events, byId, at('2026-12-12T19:00'));

  it('keeps not-yet-started shows of tonight (incl. after midnight and untimed), drops started ones and other days', () => {
    const ids = [...idx.byVenue.values()].flat().map((e) => e.id).sort();
    expect(ids).toEqual(['afterMidnight', 'early', 'late', 'untimed']);
    expect(idx.count).toBe(4);
  });
  it('one dot per venue with shows; events per venue in start order, untimed last', () => {
    expect(idx.venues.map((v) => v.id)).toEqual(['v1', 'v3']);
    expect(idx.byVenue.get('v1')!.map((e) => e.id)).toEqual(['early', 'late', 'untimed']);
  });
  it('after midnight, the new date is today', () => {
    const late = todayIndex(events, byId, at('2026-12-13T00:30'));
    expect([...late.byVenue.values()].flat().map((e) => e.id).sort()).toEqual(['afterMidnight', 'tomorrow']);
  });
});

describe('card text', () => {
  it('shows up to two acts, else the event name', () => {
    expect(cardActs(ev('a', 'v1', '2026-12-12', null, ['One', 'Two', 'Three']))).toBe('One, Two');
    expect(cardActs(ev('a', 'v1', '2026-12-12', null, [], 'Holiday Jam'))).toBe(''); // no fallback to the event name
    expect(cardActs(undefined)).toBe('');
  });
  it('time reads 8:00 PM or "time not listed"', () => {
    expect(cardTime(ev('a', 'v1', '2026-12-12', '2026-12-12T20:00'))).toBe('8:00 PM');
    expect(cardTime(ev('a', 'v1', '2026-12-12', '2026-12-13T00:30'))).toBe('12:30 AM');
    expect(cardTime(ev('a', 'v1', '2026-12-12', null))).toBe('time not listed');
  });
});

describe('venue search on the map', () => {
  it('prefix before word start before substring; aliases count; a leading "the" is optional', () => {
    expect(venueMatches(V, 'bow').map((v) => v.id)).toEqual(['v2']);
    expect(venueMatches(V, 'hall').map((v) => v.id)).toEqual(['v1']);
    expect(venueMatches(V, 'b').length).toBe(0); // too short
    expect(exactVenue(V, 'bowery ballroom')?.id).toBe('v2');
    expect(exactVenue(V, 'The Blue Note')?.id).toBe('v3');
    expect(exactVenue(V, 'blue')).toBeNull();
  });
});

describe('choosing a night', () => {
  const at = nyWallToInstant('2026-12-18', '21:00');
  const ev = (id: string, date: string, startAt: string | null) => ({ id, v: 'v1', date, startAt, show: {} }) as unknown as AppEvent;
  const venues = new Map([['v1', { id: 'v1', name: 'A', aliases: [] } as unknown as Venue]]);
  it('shows the whole night, after-midnight sets included', () => {
    const evs = [ev('a', '2027-01-09', '2027-01-09T14:00'), ev('b', '2027-01-09', '2027-01-10T00:30'), ev('c', '2027-01-09', null),
      ev('x', '2027-01-08', '2027-01-09T01:00'), ev('y', '2027-01-10', '2027-01-10T20:00')];
    const idx = todayIndex(evs, venues, nightMoment('2027-01-09', at));
    expect(idx.byVenue.get('v1')!.map((e) => e.id)).toEqual(['a', 'b', 'c']);
  });
  it('a date that has come or gone means tonight; steps stay inside the data', () => {
    expect(chosenNight('2026-12-18', at)).toBeNull();
    expect(nightMoment('2026-12-01', at)).toBe(at);
    expect(stepNight(null, 1, '2027-02-28', at)).toBe('2026-12-19');
    expect(stepNight('2026-12-19', -1, '2027-02-28', at)).toBeNull();
    expect(stepNight('2027-02-28', 1, '2027-02-28', at)).toBe('2027-02-28');
  });
});
