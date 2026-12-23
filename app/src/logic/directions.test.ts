import { expect, it } from 'vitest';
import { directionsUrl } from './directions';

it('opens Apple Maps on iPhone, Google Maps elsewhere', () => {
  const v = { name: 'Drom', address: '85 Ave A, New York, NY 10009' };
  expect(directionsUrl(v, 'ios')).toBe('https://maps.apple.com/?daddr=Drom%2C%2085%20Ave%20A%2C%20New%20York%2C%20NY%2010009');
  expect(directionsUrl(v, 'android')).toMatch(/^https:\/\/www\.google\.com\/maps\/dir\/\?api=1&destination=Drom/);
});
