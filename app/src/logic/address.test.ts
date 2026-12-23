import { describe, expect, it } from 'vitest';
import { addressMatches, venuesAt } from './address';
import type { Venue } from '../data/load';

const v = (id: string, address: string, lon: number, lat: number) => ({ id, name: id, address, lon, lat, aliases: [] }) as unknown as Venue;
const V = [v('webster', '125 E 11th St, New York, NY 10003', -73.98915, 40.73175), v('mazie', '345 Grand St, Brooklyn, NY 11211', -73.9555, 40.7126), v('queens', '16-47 Weirfield St, Ridgewood, NY 11385', -73.9035, 40.699), v('vanguard', '178 7th Ave S, New York, NY 10014', -74.0017, 40.736)];
const ids = (x: Venue[]) => x.map((y) => y.id);

describe('addresses in search', () => {
  it('matches the geocoder\'s spelling of a venue address', () => {
    expect(ids(venuesAt(V, '125 EAST 11 STREET, New York, NY', [-73.9893, 40.7318]))).toEqual(['webster']);
    expect(ids(venuesAt(V, '178 7 AVENUE SOUTH, New York, NY', [-74.0016, 40.7361]))).toEqual(['vanguard']);
    expect(ids(venuesAt(V, '16-47 WEIRFIELD STREET, Queens, NY', [-73.9036, 40.699]))).toEqual(['queens']);
  });
  it('does not take the same address in another borough, or a neighbour', () => {
    expect(venuesAt(V, '345 GRAND STREET, New York, NY', [-73.991, 40.7174])).toEqual([]);
    expect(venuesAt(V, '127 EAST 11 STREET, New York, NY', [-73.9892, 40.7317])).toEqual([]);
    expect(venuesAt(V, 'Union Square, New York, NY', [-73.9892, 40.7317])).toEqual([]);
  });
  it('suggests venues while an address is typed', () => {
    expect(ids(addressMatches(V, '125 e 11'))).toEqual(['webster']);
    expect(ids(addressMatches(V, '125 East 11th Street New York'))).toEqual(['webster']);
    expect(addressMatches(V, '125 W 11')).toEqual([]);
    expect(addressMatches(V, 'webster')).toEqual([]);
  });
});
