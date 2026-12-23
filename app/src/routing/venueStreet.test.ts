import { existsSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { WalkGraph, haversine } from './graph';
import { splitAddress, streetKey } from '../logic/address';
import { venueStreet } from './venueStreet';

describe('venue street names', () => {
  it('matches address and map spellings', () => {
    for (const [a, b] of [['E 11th St', 'East 11th Street'], ['3rd Ave', '3rd Avenue'], ['Ave B', 'Avenue B'], ['Ft Washington Ave', 'Fort Washington Avenue'], ['6th Ave', 'Avenue of the Americas'], ['Adam Clayton Powell Jr Blvd', 'Adam Clayton Powell Jr. Boulevard'], ['N 6th St', 'North 6th Street'], ['Gramercy Park S', 'Gramercy Park South']])
      expect(streetKey(a)).toBe(streetKey(b));
    expect(streetKey('E 11th St')).not.toBe(streetKey('W 11th St'));
  });
  it('splits addresses', () => {
    expect(splitAddress('16-47 Weirfield St, Ridgewood, NY')).toEqual({ number: '16-47', street: 'Weirfield St' });
    expect(splitAddress('Broadway, New York')).toBeNull();
  });
});

const dir = new URL('../../public/data/', import.meta.url);
describe.skipIf(!existsSync(new URL('graph/walk.bin', dir)))('on the real map', () => {
  it('finds the street of nearly every venue', () => {
    const bin = readFileSync(new URL('graph/walk.bin', dir));
    const g = WalkGraph.decode(JSON.parse(readFileSync(new URL('graph/walk.json', dir), 'utf8')), bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.byteLength) as ArrayBuffer);
    const app = JSON.parse(readFileSync(new URL('app/app.json', dir), 'utf8')) as { venues: { name: string; address: string; lon: number; lat: number }[] };
    const missed: string[] = [];
    for (const v of app.venues) {
      const s = venueStreet(g, [v.lon, v.lat], v.address);
      expect(s, v.name).not.toBeNull();
      if (!s!.sign) { missed.push(`${v.name}: ${v.address}`); continue; }
      expect(Math.min(...s!.coords.map((p) => haversine(p[0], p[1], v.lon, v.lat))), v.name).toBeLessThan(200);
    }
    if (missed.length) console.log('level labels:', missed);
    expect(missed.length / app.venues.length).toBeLessThan(0.06);
  });
});
