/**
 * One shape for showing an event, whether it comes from the dataset (events.json + venues.json) or only from a
 * saved row's snapshot (the event has since left the dataset). Plus the small display rules the spec fixes.
 */
import type { AppEvent, Venue } from '../data/load';
import type { SaveRow, Snapshot } from '../state/saves';

export interface EventView {
  id: string;
  venueId: string;
  venueName: string;
  venueAddress: string | null;
  name: string | null; // null when the title is just the performers
  performers: string[];
  pids: (string | null)[];
  date: string;
  startAt: string | null;
  price: string | null;
  ticket: string | null;
  info: string | null;
  soldOut: boolean;
  /** True when the event is no longer in the dataset (only the snapshot is known). */
  fromSnapshot: boolean;
}

export function viewOf(e: AppEvent, venue: Venue | undefined): EventView {
  return {
    id: e.id,
    venueId: e.v,
    venueName: venue?.name ?? 'Venue',
    venueAddress: venue?.address ?? null,
    name: e.name,
    performers: e.performers,
    pids: e.pids,
    date: e.date,
    startAt: e.startAt,
    price: e.price,
    ticket: e.ticket,
    info: e.info,
    soldOut: e.soldOut,
    fromSnapshot: false,
  };
}

export function viewOfSnapshot(row: SaveRow): EventView {
  const s = row.snapshot;
  return {
    id: row.event_id,
    venueId: s.venue_id,
    venueName: s.venue,
    venueAddress: null,
    name: s.event_name,
    performers: s.performers,
    pids: s.pids ?? s.performers.map(() => null),
    date: s.date,
    startAt: s.startAt,
    price: null,
    ticket: null,
    info: null,
    soldOut: false,
    fromSnapshot: true,
  };
}

export function snapshotOf(v: EventView): Snapshot {
  return {
    venue: v.venueName,
    venue_id: v.venueId,
    event_name: v.name,
    performers: v.performers,
    pids: v.pids,
    startAt: v.startAt,
    date: v.date,
  };
}

/** Up to three performers, then "+ N more". */
export function performersLine(performers: string[], max = 3): string {
  const shown = performers.slice(0, max).join(', ');
  const rest = performers.length - max;
  return rest > 0 ? `${shown} + ${rest} more` : shown;
}

/** "free" when free, the listed price, or "price not listed". */
export function priceText(price: string | null): string {
  if (!price) return 'price not listed';
  return /^free\b/i.test(price.trim()) ? 'free' : price;
}

/** The ticket link if there is one, otherwise the event page. */
export function eventLink(v: Pick<EventView, 'ticket' | 'info'>): { href: string; label: string } | null {
  if (v.ticket) return { href: v.ticket, label: 'tickets' };
  if (v.info) return { href: v.info, label: 'event page' };
  return null;
}

/** Short label for the event: its name, else its performers. */
export function eventTitle(v: Pick<EventView, 'name' | 'performers'>): string {
  return v.name ?? (performersLine(v.performers, 2) || 'Show');
}
