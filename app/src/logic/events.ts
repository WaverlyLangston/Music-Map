/**
 * One shape for showing an event, whether it comes from the dataset (app.json) or only from a saved row's snapshot
 * (the event has since left the dataset). Dataset events carry their display text (`show`, made by the export —
 * the app does no choosing); a snapshot gets the same slots from what was saved.
 */
import type { AppEvent, EventShow, Venue } from '../data/load';
import { formatDate, formatTime } from './time';
import type { SaveRow, Snapshot } from '../state/saves';

export interface EventView {
  id: string;
  venueId: string;
  venueName: string;
  venueAddress: string | null;
  performers: string[];
  pids: (string | null)[];
  date: string;
  startAt: string | null;
  soldOut: boolean;
  show: EventShow;
  /** True when the event is no longer in the dataset (only the snapshot is known). */
  fromSnapshot: boolean;
}

export function viewOf(e: AppEvent, venue: Venue | undefined): EventView {
  return {
    id: e.id,
    venueId: e.v,
    venueName: venue?.name ?? 'Venue',
    venueAddress: venue?.address ?? null,
    performers: e.performers,
    pids: e.pids,
    date: e.date,
    startAt: e.startAt,
    soldOut: e.soldOut,
    show: e.show,
    fromSnapshot: false,
  };
}

/** Display slots for a saved event that has left the dataset (only its snapshot is known). */
function showOfSnapshot(s: Snapshot): EventShow {
  const day = formatDate(s.startAt ? s.startAt.slice(0, 10) : s.date);
  const time = s.startAt ? formatTime(s.startAt.slice(11, 16)) : 'time not listed';
  const perf = performersLine(s.performers) || null;
  return {
    name: s.event_name, performers: perf, card: s.performers.slice(0, 2).join(', ') || null, cardTime: time, day,
    time, when: `${day} · ${time}`, price: '', link: null,
    label: `${s.event_name ?? (performersLine(s.performers, 2) || s.venue)} at ${s.venue}`, search: '',
  };
}

export function viewOfSnapshot(row: SaveRow): EventView {
  const s = row.snapshot;
  return {
    id: row.event_id,
    venueId: s.venue_id,
    venueName: s.venue,
    venueAddress: null,
    performers: s.performers,
    pids: s.pids ?? s.performers.map(() => null),
    date: s.date,
    startAt: s.startAt,
    soldOut: false,
    show: showOfSnapshot(s),
    fromSnapshot: true,
  };
}

export function snapshotOf(v: EventView): Snapshot {
  return {
    venue: v.venueName,
    venue_id: v.venueId,
    event_name: v.show.name,
    performers: v.performers,
    pids: v.pids,
    startAt: v.startAt,
    date: v.date,
  };
}

/** Up to three performers, then "+ N more" (snapshots only; dataset events carry show.performers). */
export function performersLine(performers: string[], max = 3): string {
  const shown = performers.slice(0, max).join(', ');
  const rest = performers.length - max;
  return rest > 0 ? `${shown} + ${rest} more` : shown;
}
