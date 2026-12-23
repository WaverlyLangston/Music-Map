import { describe, expect, it } from 'vitest';
import * as THREE from 'three';
import { tone } from './tubes';

const sum = (c: THREE.Color) => c.r + c.g + c.b;
describe('tube tones', () => {
  it('leaves the reference blue as it is', () => {
    const t = tone('#5F79AF'), c = new THREE.Color('#5F79AF');
    expect(t.glow).toBeCloseTo(1); expect(sum(t.core)).toBeCloseTo(sum(c)); expect(sum(t.edge)).toBeCloseTo(sum(c));
  });
  it('gives brighter colours darker edges and less glow, and nearly keeps their middle', () => {
    for (const hex of ['#D67773', '#DF8E69', '#DDC361', '#BC76B3', '#B3B1B2']) {
      const t = tone(hex), c = new THREE.Color(hex);
      expect(sum(t.edge)).toBeLessThan(sum(c) * 0.75); expect(t.glow).toBeLessThan(0.85); expect(sum(t.core)).toBeGreaterThan(sum(c) * 0.9);
    }
  });
});
