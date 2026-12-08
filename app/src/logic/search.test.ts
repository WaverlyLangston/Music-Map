import { describe, expect, it } from 'vitest';
import { buildIndex, filterEvents, fold, hasActiveFilters, nightClock, type SearchInput } from './search';
import { nyWallToInstant } from './time';
import { defaultSession } from '../state/session';
import type { AppEvent, Venue } from '../data/load';
import type { EventShow } from '../data/load';
/** Test show block, built the way scripts/export_app_data.py does for these fields. */
const show = (startAt: string | null, performers: string[], name: string | null): EventShow => {
  const t = startAt ? `${Number(startAt.slice(11, 13)) % 12 || 12}:${startAt.slice(14, 16)} ${Number(startAt.slice(11, 13)) < 12 ? 'AM' : 'PM'}` : 'time not listed';
  return { name, performers: performers.join(', ') || null, card: performers.slice(0, 2).join(', ') || null, cardTime: t, day: '', time: t, when: t, price: 'price not listed', link: null, label: '', search: [name ?? '', ...performers].join(' ') };
};

const at = (wall: string) => nyWallToInstant(wall.slice(0, 10), wall.slice(11, 16));
const ev = (id: string, v: string, date: string, startAt: string | null, performers: string[], name: string | null = null): AppEvent => ({
  id,
  v,
  performers,
  pids: performers.map(() => null),
  date,
  startAt,
  soldOut: false,
  show: show(startAt, performers, name),
});
const venue = (id: string, name: string, aliases: string[] = []): Venue => ({ id, name, address: '', borough: '', lat: 0, lon: 0, website: null, aliases });

const venues = [venue('v1', 'Bowery Ballroom'), venue('v2', 'Café Erzulie', ['Erzulie']), venue('v3', "Pete's Candy Store")];
const events = [
  ev('e1', 'v1', '2026-12-12', '2026-12-12T20:00', ['Mdou Moctar', 'Opener']),
  ev('e2', 'v2', '2026-12-12', '2026-12-12T18:00', ['Señor Kino']), // already started at 19:00
  ev('e3', 'v2', '2026-12-12', null, ['Björk Tribute'], 'Holiday Jam'),
  ev('e4', 'v3', '2026-12-12', '2026-12-13T00:30', ['Late Set']),
  ev('e5', 'v1', '2026-12-14', '2026-12-14T21:00', ['Mdou Moctar']),
  ev('e6', 'v3', '2026-12-11', '2026-12-11T20:00', ['Yesterday']),
];
const venueById = new Map(venues.map((v) => [v.id, v]));
const index = buildIndex(
  events.map((e) => ({ id: e.id, t: [venueById.get(e.v)!.name, e.show.search].join(' ') })),
);
const base = (p: Partial<SearchInput> = {}): SearchInput => ({
  events,
  venueById,
  index,
  text: '',
  filters: { ...defaultSession().search.filters },
  starred: () => false,
  at: at('2026-12-12T19:00'),
  ...p,
});
const ids = (p: Partial<SearchInput> = {}) => filterEvents(base(p)).map((e) => e.id);

describe('search filtering', () => {
  it('folds accents, case and punctuation', () => {
    expect(fold("Café ERZULIE — Pete's")).toBe('cafe erzulie pete s');
  });

  it('scopes to future events, soonest first, untimed after the timed events of their night', () => {
    expect(ids()).toEqual(['e1', 'e4', 'e3', 'e5']);
  });

  it('free text: every term must match (accent-folded)', () => {
    expect(ids({ text: 'mdou' })).toEqual(['e1', 'e5']);
    expect(ids({ text: 'mdou bowery' })).toEqual(['e1', 'e5']);
    expect(ids({ text: 'mdou erzulie' })).toEqual([]);
    expect(ids({ text: 'bjork' })).toEqual(['e3']);
    expect(ids({ text: 'CAFÉ holiday' })).toEqual(['e3']);
  });

  it('venue filter matches names and aliases; performer filter any performer', () => {
    expect(ids({ filters: { ...base().filters, venue: 'erzulie' } })).toEqual(['e3']);
    expect(ids({ filters: { ...base().filters, venue: 'cafe' } })).toEqual(['e3']);
    expect(ids({ filters: { ...base().filters, performer: 'opener' } })).toEqual(['e1']);
  });

  it('date range filters by listing date and never goes before today', () => {
    expect(ids({ filters: { ...base().filters, dateFrom: '2026-12-13' } })).toEqual(['e5']);
    expect(ids({ filters: { ...base().filters, dateTo: '2026-12-12' } })).toEqual(['e1', 'e4', 'e3']);
    expect(ids({ filters: { ...base().filters, dateFrom: '2026-12-01' } })).toEqual(['e1', 'e4', 'e3', 'e5']);
  });

  it('time filters use the night clock and drop untimed events', () => {
    expect(nightClock('00:30')).toBe('24:30');
    expect(ids({ filters: { ...base().filters, after: '22:00' } })).toEqual(['e4']);
    expect(ids({ filters: { ...base().filters, before: '20:30' } })).toEqual(['e1']);
  });

  it('saved toggle keeps starred events only', () => {
    expect(ids({ filters: { ...base().filters, saved: true }, starred: (id) => id === 'e5' || id === 'e6' })).toEqual(['e5']);
  });

  it('reports active filters', () => {
    expect(hasActiveFilters('', base().filters)).toBe(false);
    expect(hasActiveFilters(' x ', base().filters)).toBe(true);
    expect(hasActiveFilters('', { ...base().filters, saved: true })).toBe(true);
  });
});
