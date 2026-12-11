import { describe, expect, it } from 'vitest';
import { haversine, type LonLat } from './graph';
import { WALK_M_PER_MIN } from './astar';
import { PER_STOP_MIN, planTrain, type SubwayData, TRANSFER_MIN, tubeSlice, WAIT_MIN } from './train';

// A north–south line with a station every ~800 m along lon -73.99 (lat step 0.0072).
const lat0 = 40.70;
const step = 0.0072;
const stations = Array.from({ length: 8 }, (_, i) => ({
  id: `s_${i}`, name: `${i + 1} St`, lat: lat0 + i * step, lon: -73.99, lines: ['6'],
  entrances: i === 2 ? [[-73.9895, lat0 + i * step] as LonLat] : [],
}));
const coords: LonLat[] = [];
const stopIdx: number[] = [];
for (let i = 0; i < 8; i++) {
  stopIdx.push(coords.length);
  coords.push([-73.99, lat0 + i * step]);
  if (i < 7) coords.push([-73.9902, lat0 + (i + 0.5) * step]);
}
const data: SubwayData = {
  lines: { '6': { colour: '#00933C', muted: '#5FA67A' } },
  stations,
  routes: [{ ref: '6', stops: stations.map((s) => s.id), coords, stopIdx }],
};
// walking = straight line x 1.2
const walk = (o: LonLat, pts: LonLat[]) => pts.map((p) => haversine(o[0], o[1], p[0], p[1]) * 1.2);
const walkMin = (a: LonLat, b: LonLat) => (haversine(a[0], a[1], b[0], b[1]) * 1.2) / WALK_M_PER_MIN;

describe('planTrain', () => {
  it('offers the line for a long trip and applies the 3 min + 1.8 min/stop rule', () => {
    const from: LonLat = [-73.991, lat0 + 0.0005];
    const to: LonLat = [-73.991, lat0 + 6 * step + 0.0005];
    const t = planTrain(data, from, to, walkMin(from, to), walk)!;
    expect(t).not.toBeNull();
    expect(t.ref).toBe('6');
    expect(t.muted).toBe('#5FA67A');
    expect(t.from.id).toBe('s_0');
    expect(t.to.id).toBe('s_6');
    expect(t.stops).toBe(6);
    expect(t.rideMinutes).toBeCloseTo(WAIT_MIN + 6 * PER_STOP_MIN, 6);
    expect(t.minutes).toBeCloseTo(t.walkInMinutes + t.rideMinutes + t.walkOutMinutes, 6);
    expect(t.tube[0]).toEqual(coords[stopIdx[0]]);
    expect(t.tube[t.tube.length - 1]).toEqual(coords[stopIdx[6]]);
  });

  it('uses the entrance when the station has one', () => {
    const from: LonLat = [-73.989, lat0 + 2 * step];
    const to: LonLat = [-73.991, lat0 + 7 * step];
    const t = planTrain(data, from, to, walkMin(from, to), walk)!;
    expect(t.from.id).toBe('s_2');
    expect(t.from.entrance).toEqual([-73.9895, lat0 + 2 * step]);
  });

  it('is not offered when walking is faster', () => {
    const from: LonLat = [-73.991, lat0 + 0.0005];
    const to: LonLat = [-73.991, lat0 + 0.004];
    expect(planTrain(data, from, to, walkMin(from, to), walk)).toBeNull();
  });

  it('works in the reverse direction with a reversed tube', () => {
    const from: LonLat = [-73.991, lat0 + 6 * step];
    const to: LonLat = [-73.991, lat0];
    const t = planTrain(data, from, to, walkMin(from, to), walk)!;
    expect(t.tube[0]).toEqual(coords[stopIdx[6]]);
    expect(tubeSlice(data.routes[0], 6, 0)[0]).toEqual(coords[stopIdx[6]]);
  });

  it('returns null without nearby stations', () => {
    expect(planTrain(data, [-73.8, 40.6], [-73.8, 40.7], 100, walk)).toBeNull();
  });

  it('with always, returns a slower trip marked slower', () => {
    const from: LonLat = [-73.991, lat0 + 0.0005];
    const to: LonLat = [-73.991, lat0 + 0.004];
    const t = planTrain(data, from, to, walkMin(from, to), walk, { always: true })!;
    expect(t).not.toBeNull();
    expect(t.slower).toBe(true);
    expect(t.legs).toHaveLength(1);
  });

  it('changes lines at a shared station', () => {
    // an east–west line crossing the 6 at s_4
    const ew = Array.from({ length: 6 }, (_, i) => ({
      id: i === 0 ? 's_4' : `e_${i}`, name: `E${i}`, lat: lat0 + 4 * step, lon: -73.99 + i * 0.0095, lines: ['L'], entrances: [] as LonLat[],
    }));
    const eCoords: LonLat[] = ew.map((x) => [x.lon, x.lat]);
    const d2: SubwayData = {
      lines: { ...data.lines, L: { colour: '#A7A9AC', muted: '#9C9AA0' } },
      stations: [...stations, ...ew.slice(1)],
      routes: [...data.routes, { ref: 'L', stops: ew.map((x) => x.id), coords: eCoords, stopIdx: eCoords.map((_, i) => i) }],
    };
    const from: LonLat = [-73.991, lat0 + 0.0005];
    const to: LonLat = [-73.99 + 5 * 0.0095, lat0 + 4 * step + 0.0004];
    const t = planTrain(d2, from, to, 999, walk)!;
    expect(t.legs.map((l) => l.ref)).toEqual(['6', 'L']);
    expect(t.legs[0].to.id).toBe('s_4');
    expect(t.legs[1].from.id).toBe('s_4');
    expect(t.stops).toBe(4 + 5);
    expect(t.rideMinutes).toBeCloseTo(WAIT_MIN + 9 * PER_STOP_MIN + TRANSFER_MIN, 6);
  });
});
