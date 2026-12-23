/** A link that opens directions to a venue in the phone's own maps app (Apple Maps on iPhone, else Google Maps). */
import type { CalendarPlatform } from './calendar';
import type { Venue } from '../data/load';

export function directionsUrl(v: Pick<Venue, 'name' | 'address'>, platform: CalendarPlatform): string {
  const to = encodeURIComponent(`${v.name}, ${v.address}`);
  return platform === 'ios' ? `https://maps.apple.com/?daddr=${to}` : `https://www.google.com/maps/dir/?api=1&destination=${to}`;
}
